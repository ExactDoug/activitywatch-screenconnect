#!/usr/bin/env python3
"""
Minimal test for ScreenConnect ActivityWatch integration
"""

import datetime
import sys

try:
    import win32evtlog
    print("✓ win32evtlog imported successfully")
except ImportError as e:
    print(f"✗ win32evtlog import failed: {e}")
    sys.exit(1)

try:
    from aw_client import ActivityWatchClient
    from aw_core.models import Event
    print("✓ aw_client imported successfully")
except ImportError as e:
    print(f"✗ aw_client import failed: {e}")
    sys.exit(1)

def main():
    print("Testing minimal listener startup...")
    
    # Test ActivityWatch connection
    try:
        client = ActivityWatchClient("screenconnect-listener-test")
        client.connect()
        print("✓ Connected to ActivityWatch")
        
        bucket_id = "aw-screenconnect"
        try:
            client.create_bucket(bucket_id, "currentwindow")
            print(f"✓ Created bucket '{bucket_id}'")
        except Exception as e:
            if "already exists" in str(e).lower():
                print(f"✓ Using existing bucket '{bucket_id}'")
            else:
                print(f"Bucket error: {e}")
                
        print("✓ Basic setup successful")
        
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Test event log access
    try:
        print("Testing event log access...")
        hand = win32evtlog.OpenEventLog(None, "Application")
        flags = win32evtlog.EVENTLOG_BACKWARDS_READ | win32evtlog.EVENTLOG_SEQUENTIAL_READ
        events = win32evtlog.ReadEventLog(hand, flags, 0)
        
        count = 0
        for record in events:
            count += 1
            if count >= 5:  # Just check first 5 events
                break
                
        print(f"✓ Successfully read {count} events from Application log")
        win32evtlog.CloseEventLog(hand)
        
    except Exception as e:
        print(f"✗ Event log error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
    print("Test completed.")
