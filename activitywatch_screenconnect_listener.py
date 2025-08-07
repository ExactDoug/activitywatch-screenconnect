"""
ActivityWatch ScreenConnect Event Log Listener
------------------------------------------------

This script is intended to run on a **Windows** machine with
ScreenConnect (ConnectWise Control) installed.  It uses the
`pywin32` package to read entries from the Windows event log and
writes structured events into an ActivityWatch bucket via the
`aw_client` API.

Requirements:

* Python 3.7+
* `pywin32` package for access to the Windows Event Log API
* `aw-client` (part of ActivityWatch) to communicate with the
  ActivityWatch server.  See https://github.com/ActivityWatch/aw-client

Before running the script, ensure that the ActivityWatch daemon is
running on the same machine, and that you have installed the
required Python packages:

```sh
pip install pywin32 aw-client
```

Usage:

```sh
python activitywatch_screenconnect_listener.py
```

The listener will create (or reuse) a bucket named
`aw-screenconnect` and poll the Application event log every 60 seconds
for new entries.  It filters events whose `Provider` matches the
ScreenConnect client (e.g., "ScreenConnect Client (<random>)" or
"Screenconnect") and whose `Event ID` is one of the known values
(100, 101, 200, 201, and optionally 1 for older versions).  Each
matching event is mapped to a descriptive ActivityWatch event with a
category, label and data payload.
"""

import datetime
import sys
import time
from typing import Dict, List

try:
    import win32evtlog  # pywin32 for event log access
except ImportError as exc:
    raise ImportError(
        "pywin32 is required on Windows to access the Event Log. "
        "Install it with `pip install pywin32`."
    ) from exc

try:
    from aw_client import ActivityWatchClient
    from aw_core.models import Event
except ImportError as exc:
    raise ImportError(
        "aw-client is required to talk to ActivityWatch. "
        "Install it with `pip install aw-client`."
    ) from exc


# Provider names used by ScreenConnect in the Windows Event Log.  The
# provider string includes a random identifier in parentheses, so
# matching is done by prefix.
# Provider names to listen for.  We only want to track events on the
# administrator's workstation, so we restrict matching to the
# `ScreenConnect` provider seen in host-side logs.  Client-side logs
# ("ScreenConnect Client" and "Screenconnect") are intentionally
# ignored.
PROVIDER_PREFIXES: List[str] = [
    "ScreenConnect",
]

# Event IDs to capture.  On the administrator's workstation the
# following events have been observed:
#   20  – network connection to host created successfully
#   100 – connected
#   101 – disconnected
EVENT_IDS: List[int] = [20, 100, 101]

# Mapping of event IDs to descriptive categories and labels for
# ActivityWatch.  Unknown IDs will be stored as `unknown`.
EVENT_MAPPING: Dict[int, Dict[str, str]] = {
    # Host-side: network connection to a remote machine established
    20: {"category": "screenconnect.session", "label": "network"},
    # Connection opened
    100: {"category": "screenconnect.session", "label": "connected"},
    # Connection closed
    101: {"category": "screenconnect.session", "label": "disconnected"},
}


def should_process_event(record) -> bool:
    """Return True if the event record matches our filters."""
    try:
        provider = record.SourceName
        # Event ID in pywin32 includes the severity bits; mask off the
        # higher bits using & 0xFFFF to get the numerical ID.
        event_id = record.EventID & 0xFFFF
    except Exception:
        return False
    # Check provider prefix match
    if not any(provider.startswith(prefix) for prefix in PROVIDER_PREFIXES):
        return False
    # Check event ID match
    if event_id not in EVENT_IDS:
        return False
    return True


def map_event(record) -> Event:
    """Map a Windows event record to an ActivityWatch Event object."""
    event_id = record.EventID & 0xFFFF
    mapping = EVENT_MAPPING.get(event_id, {"category": "screenconnect.unknown", "label": "unknown"})
    # Extract event message; pywin32 stores Strings as a list
    message = "\n".join(record.StringInserts) if record.StringInserts else record.ComputerName
    data = {
        "category": mapping["category"],
        "label": mapping["label"],
        "id": event_id,
        "provider": record.SourceName,
        "message": message,
    }
    
    # Ensure timestamp has timezone info (ActivityWatch expects UTC)
    event_time = record.TimeGenerated
    if event_time.tzinfo is None:
        # Assume local time and convert to UTC
        event_time = event_time.replace(tzinfo=datetime.timezone.utc)
    
    return Event(
        timestamp=event_time,
        duration=datetime.timedelta(seconds=0),
        data=data
    )


def main() -> None:
    """Main loop that polls the Application event log and writes events to ActivityWatch."""
    print("Starting ScreenConnect ActivityWatch Listener...")
    sys.stdout.flush()
    
    # Connect to ActivityWatch
    print("Connecting to ActivityWatch...")
    sys.stdout.flush()
    client = ActivityWatchClient("screenconnect-listener")
    client.connect()
    print("✓ Connected to ActivityWatch")
    sys.stdout.flush()
    
    bucket_id = "aw-screenconnect"
    # Create bucket if it doesn't exist
    try:
        client.create_bucket(bucket_id, "currentwindow")
        print(f"✓ Created bucket '{bucket_id}'")
    except Exception as e:
        if "already exists" in str(e).lower():
            print(f"✓ Using existing bucket '{bucket_id}'")
        else:
            raise e
    sys.stdout.flush()
    
    # Track the most recent record processed to avoid duplicates
    last_read_time = None
    print("✓ Monitoring Windows Application event log for ScreenConnect events…")
    print("  Looking for providers starting with:", PROVIDER_PREFIXES)
    print("  Looking for event IDs:", EVENT_IDS)
    print("  Press Ctrl+C to stop")
    print("")
    sys.stdout.flush()
    
    poll_count = 0
    while True:
        poll_count += 1
        print(f"Poll #{poll_count} - {datetime.datetime.now().strftime('%H:%M:%S')}")
        sys.stdout.flush()
        
        # Open Application event log
        hand = win32evtlog.OpenEventLog(None, "Application")
        # Read events backwards (most recent first)
        flags = win32evtlog.EVENTLOG_BACKWARDS_READ | win32evtlog.EVENTLOG_SEQUENTIAL_READ
        events = win32evtlog.ReadEventLog(hand, flags, 0)
        
        events_checked = 0
        events_processed = 0
        
        for record in events:
            events_checked += 1
            if not should_process_event(record):
                continue
            event_time = record.TimeGenerated
            # Skip events we've already processed
            if last_read_time and event_time <= last_read_time:
                continue
                
            events_processed += 1
            aw_event = map_event(record)
            client.insert_event(bucket_id, aw_event)
            print(f"  ✓ Logged ScreenConnect event: {aw_event.data['label']} at {event_time}")
            sys.stdout.flush()
            # Update last_read_time to the latest processed event
            if not last_read_time or event_time > last_read_time:
                last_read_time = event_time
                
        print(f"  Checked {events_checked} events, processed {events_processed} new ScreenConnect events")
        sys.stdout.flush()
        win32evtlog.CloseEventLog(hand)
        
        # Sleep before polling again
        print(f"  Sleeping for 60 seconds...")
        sys.stdout.flush()
        try:
            time.sleep(60)
        except KeyboardInterrupt:
            print("\n✓ Listener stopped by user")
            break


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nListener stopped by user.")
