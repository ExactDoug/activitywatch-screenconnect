#!/usr/bin/env python3
"""
ActivityWatch ScreenConnect Native Watcher
------------------------------------------

Native ActivityWatch watcher for ConnectWise ScreenConnect events.
This version is designed to integrate directly with aw-qt system tray.

Requirements:
* Python 3.7+
* pywin32 (Windows Event Log access)
* aw-client (ActivityWatch client library)

Usage:
* Production: aw-watcher-screenconnect
* Testing: aw-watcher-screenconnect --testing
* Version: aw-watcher-screenconnect --version
"""

import argparse
import datetime
import signal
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

# Version information
__version__ = "1.0.0"

# ScreenConnect event monitoring configuration
PROVIDER_PREFIXES: List[str] = ["ScreenConnect"]
EVENT_IDS: List[int] = [20, 100, 101]

# Event mapping for ActivityWatch categorization
EVENT_MAPPING: Dict[int, Dict[str, str]] = {
    20: {"category": "screenconnect.session", "label": "network"},
    100: {"category": "screenconnect.session", "label": "connected"},
    101: {"category": "screenconnect.session", "label": "disconnected"},
}

# Global flag for graceful shutdown
shutdown_requested = False


def signal_handler(signum, frame):
    """Handle shutdown signals gracefully."""
    global shutdown_requested
    print(f"\nReceived signal {signum}, shutting down gracefully...")
    sys.stdout.flush()
    shutdown_requested = True


def should_process_event(record) -> bool:
    """Return True if the event record matches our filters."""
    try:
        provider = record.SourceName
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


def sanitize_message(message: str) -> str:
    """Sanitize message text for web interface compatibility."""
    if not message:
        return message
    # Remove CRLF and normalize to single spaces
    message = message.replace('\r\n', ' ')
    message = message.replace('\r', ' ') 
    message = message.replace('\n', ' ')
    # Clean up multiple spaces
    message = ' '.join(message.split())
    return message


def map_event(record) -> Event:
    """Map a Windows event record to an ActivityWatch Event object."""
    event_id = record.EventID & 0xFFFF
    mapping = EVENT_MAPPING.get(event_id, {"category": "screenconnect.unknown", "label": "unknown"})
    
    # Extract and sanitize event message
    raw_message = "\n".join(record.StringInserts) if record.StringInserts else record.ComputerName
    message = sanitize_message(raw_message)
    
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


def main():
    """Main entry point for the native watcher."""
    global shutdown_requested
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description="ActivityWatch ScreenConnect event watcher",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                 Run in production mode
  %(prog)s --testing       Run in testing mode (port 5666)
  %(prog)s --version       Show version information
        """
    )
    
    parser.add_argument(
        "--testing",
        action="store_true",
        help="Run in testing mode (connects to port 5666 instead of 5600)"
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}"
    )
    
    parser.add_argument(
        "--poll-interval",
        type=int,
        default=60,
        metavar="SECONDS",
        help="Event log polling interval in seconds (default: 60)"
    )
    
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        metavar="HOST",
        help="ActivityWatch server host (default: 127.0.0.1)"
    )
    
    args = parser.parse_args()
    
    # Set up signal handlers for graceful shutdown
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    
    # Initialize ActivityWatch client
    mode = "testing" if args.testing else "production"
    print(f"Starting ScreenConnect ActivityWatch Watcher ({mode} mode)...")
    print(f"Host: {args.host}, Poll interval: {args.poll_interval}s")
    sys.stdout.flush()
    
    try:
        client = ActivityWatchClient("aw-watcher-screenconnect", testing=args.testing, host=args.host)
        client.connect()
        print(f"✓ Connected to ActivityWatch server")
        sys.stdout.flush()
    except Exception as e:
        print(f"✗ Failed to connect to ActivityWatch server: {e}")
        sys.stdout.flush()
        return 1
    
    # Create bucket
    bucket_id = "aw-screenconnect"
    try:
        client.create_bucket(bucket_id, "screenconnect.session")
        print(f"✓ Created bucket '{bucket_id}'")
    except Exception as e:
        if "already exists" in str(e).lower():
            print(f"✓ Using existing bucket '{bucket_id}'")
        else:
            print(f"✗ Failed to create bucket: {e}")
            return 1
    sys.stdout.flush()
    
    # Start monitoring
    print("✓ Monitoring Windows Application event log for ScreenConnect events...")
    print(f"  Looking for providers: {PROVIDER_PREFIXES}")
    print(f"  Looking for event IDs: {EVENT_IDS}")
    print("  Press Ctrl+C to stop")
    print("")
    sys.stdout.flush()
    
    # Track the most recent record processed to avoid duplicates
    last_read_time = None
    poll_count = 0
    
    try:
        while not shutdown_requested:
            poll_count += 1
            print(f"Poll #{poll_count} - {datetime.datetime.now().strftime('%H:%M:%S')}")
            sys.stdout.flush()
            
            try:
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
                
                print(f"  Checked {events_checked} events, processed {events_processed} new events")
                sys.stdout.flush()
                win32evtlog.CloseEventLog(hand)
                
            except Exception as e:
                print(f"  ✗ Error reading event log: {e}")
                sys.stdout.flush()
            
            # Sleep with interruption checking
            print(f"  Sleeping for {args.poll_interval} seconds...")
            sys.stdout.flush()
            
            sleep_time = 0
            while sleep_time < args.poll_interval and not shutdown_requested:
                time.sleep(1)
                sleep_time += 1
    
    except KeyboardInterrupt:
        print("\n✓ Watcher stopped by user")
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        return 1
    finally:
        print("✓ Shutting down watcher...")
        sys.stdout.flush()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
