#!/usr/bin/env python3
"""
Single-run test of the ScreenConnect ActivityWatch listener
"""

import datetime
import sys

try:
    import win32evtlog  # pywin32 for event log access
except ImportError as exc:
    print("pywin32 is required. Install with: pip install pywin32")
    sys.exit(1)

try:
    from aw_client import ActivityWatchClient
    from aw_core.models import Event
except ImportError as exc:
    print("aw-client is required. Install with: pip install aw-client")
    sys.exit(1)

# Configuration (same as main script)
PROVIDER_PREFIXES = ["ScreenConnect"]
EVENT_IDS = [20, 100, 101]
EVENT_MAPPING = {
    20: {"category": "screenconnect.session", "label": "network"},
    100: {"category": "screenconnect.session", "label": "connected"},
    101: {"category": "screenconnect.session", "label": "disconnected"},
}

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
    
    # Ensure timestamp has timezone info
    event_time = record.TimeGenerated
    if event_time.tzinfo is None:
        event_time = event_time.replace(tzinfo=datetime.timezone.utc)
    
    return Event(
        timestamp=event_time,
        duration=datetime.timedelta(seconds=0),
        data=data
    )

def main():
    print("ScreenConnect ActivityWatch Listener - Single Run Test")
    print("=" * 55)
    
    # Connect to ActivityWatch
    print("Connecting to ActivityWatch...")
    client = ActivityWatchClient("screenconnect-listener")
    client.connect()
    print("✓ Connected to ActivityWatch")
    
    bucket_id = "aw-screenconnect"
    # Create bucket if it doesn't exist
    try:
        client.create_bucket(bucket_id, "currentwindow")
        print(f"✓ Created bucket '{bucket_id}'")
    except Exception as e:
        if "already exists" in str(e).lower():
            print(f"✓ Using existing bucket '{bucket_id}'")
        else:
            print(f"⚠️ Bucket error: {e}")
    
    # Single scan of event log
    print("\nScanning Application event log for ScreenConnect events...")
    print(f"Looking for providers starting with: {PROVIDER_PREFIXES}")
    print(f"Looking for event IDs: {EVENT_IDS}")
    
    hand = win32evtlog.OpenEventLog(None, "Application")
    flags = win32evtlog.EVENTLOG_BACKWARDS_READ | win32evtlog.EVENTLOG_SEQUENTIAL_READ
    events = win32evtlog.ReadEventLog(hand, flags, 0)
    
    events_checked = 0
    events_processed = 0
    
    for record in events:
        events_checked += 1
        
        # Debug: Show some non-ScreenConnect events for context
        if events_checked <= 5:
            provider = getattr(record, 'SourceName', 'Unknown')
            event_id = record.EventID & 0xFFFF
            print(f"  Sample event #{events_checked}: Provider='{provider}', EventID={event_id}")
        
        if should_process_event(record):
            event_time = record.TimeGenerated
            aw_event = map_event(record)
            client.insert_event(bucket_id, aw_event)
            events_processed += 1
            print(f"  ✓ PROCESSED ScreenConnect event: {aw_event.data['label']} at {event_time}")
            print(f"    Provider: {aw_event.data['provider']}")
            print(f"    Event ID: {aw_event.data['id']}")
            print(f"    Message: {aw_event.data['message'][:100]}...")
            
        # Limit scan to recent 500 events for this test
        if events_checked >= 500:
            break
            
    print(f"\n✓ Scanned {events_checked} recent events")
    print(f"✓ Found and processed {events_processed} ScreenConnect events")
    
    if events_processed == 0:
        print("\n💡 No ScreenConnect events found in recent logs.")
        print("This is normal if you haven't used ScreenConnect recently.")
        print("Try connecting to a remote machine with ScreenConnect to generate test events.")
    
    win32evtlog.CloseEventLog(hand)
    
    print(f"\n✓ Events inserted into ActivityWatch bucket: {bucket_id}")
    print("✓ Test completed successfully!")
    print("\nNext steps:")
    print("1. Check ActivityWatch web interface for the new bucket")
    print("2. Use ScreenConnect to connect to a remote machine")
    print("3. Run this test again to see new events")
    print("4. If everything works, run the full listener script")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nTest stopped by user.")
    except Exception as e:
        print(f"\n✗ Error during test: {e}")
        import traceback
        traceback.print_exc()
