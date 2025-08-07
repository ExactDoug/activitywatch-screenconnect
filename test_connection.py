#!/usr/bin/env python3
"""
Test script to verify ActivityWatch connection and ScreenConnect listener setup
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

def test_activitywatch_connection():
    """Test connection to ActivityWatch server"""
    try:
        client = ActivityWatchClient("screenconnect-test")
        client.connect()
        print("✓ Connected to ActivityWatch server")
        
        # Test bucket creation
        bucket_id = "aw-screenconnect-test"
        try:
            client.create_bucket(bucket_id, "currentwindow")
            print(f"✓ Test bucket '{bucket_id}' created")
        except Exception as e:
            if "already exists" in str(e).lower():
                print(f"✓ Test bucket '{bucket_id}' already exists")
            else:
                raise e
        
        # Test event insertion
        test_event = Event(
            timestamp=datetime.datetime.now(),
            duration=datetime.timedelta(seconds=0),
            data={
                "category": "screenconnect.test",
                "label": "connection_test",
                "test": True,
                "timestamp": datetime.datetime.now().isoformat()
            }
        )
        
        client.insert_event(bucket_id, test_event)
        print("✓ Test event inserted successfully")
        
        return True
        
    except Exception as e:
        print(f"✗ ActivityWatch connection failed: {e}")
        return False

def test_event_log_access():
    """Test Windows Event Log access"""
    try:
        hand = win32evtlog.OpenEventLog(None, "Application")
        print("✓ Application event log opened successfully")
        
        # Read a few recent events to test
        flags = win32evtlog.EVENTLOG_BACKWARDS_READ | win32evtlog.EVENTLOG_SEQUENTIAL_READ
        events = win32evtlog.ReadEventLog(hand, flags, 0)
        
        event_count = 0
        screenconnect_events = 0
        
        for record in events:
            event_count += 1
            if hasattr(record, 'SourceName'):
                if "ScreenConnect" in record.SourceName:
                    screenconnect_events += 1
                    print(f"  Found ScreenConnect event: Provider={record.SourceName}, EventID={record.EventID & 0xFFFF}")
            
            if event_count >= 100:  # Limit search to recent 100 events
                break
        
        print(f"✓ Scanned {event_count} recent events")
        print(f"✓ Found {screenconnect_events} ScreenConnect events")
        
        win32evtlog.CloseEventLog(hand)
        return True
        
    except Exception as e:
        print(f"✗ Event log access failed: {e}")
        return False

def main():
    """Run all tests"""
    print("ScreenConnect ActivityWatch Listener - Connection Test")
    print("=" * 55)
    
    # Test ActivityWatch connection
    print("\n1. Testing ActivityWatch connection...")
    aw_success = test_activitywatch_connection()
    
    # Test Event Log access
    print("\n2. Testing Windows Event Log access...")
    event_success = test_event_log_access()
    
    # Summary
    print("\n" + "=" * 55)
    print("Test Results:")
    print(f"  ActivityWatch Connection: {'✓ PASS' if aw_success else '✗ FAIL'}")
    print(f"  Event Log Access:         {'✓ PASS' if event_success else '✗ FAIL'}")
    
    if aw_success and event_success:
        print("\n🎉 All tests passed! The ScreenConnect listener should work correctly.")
        print("\nNext steps:")
        print("1. Run the full listener script: python activitywatch_screenconnect_listener.py")
        print("2. Use ScreenConnect to connect to a remote machine to generate test events")
        print("3. Check ActivityWatch for the new 'aw-screenconnect' bucket")
    else:
        print("\n⚠️  Some tests failed. Please resolve the issues before running the listener.")

if __name__ == "__main__":
    main()
