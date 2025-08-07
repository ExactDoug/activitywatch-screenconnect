#!/usr/bin/env python3
"""
Native Integration Test for ScreenConnect ActivityWatch Watcher
--------------------------------------------------------------

This script tests the native ActivityWatch integration to ensure:
1. The executable exists in the correct location
2. The configuration is properly updated  
3. The watcher can connect to ActivityWatch
4. All command-line arguments work correctly
"""

import subprocess
import sys
import os
from pathlib import Path

def test_executable_exists():
    """Test that the native executable exists in the ActivityWatch directory."""
    exe_path = Path("C:/Users/dmortensen/AppData/Local/Programs/ActivityWatch/aw-watcher-screenconnect.exe")
    print(f"Testing executable existence: {exe_path}")
    
    if exe_path.exists():
        print("✅ Native executable found")
        return True
    else:
        print("❌ Native executable not found")
        return False

def test_configuration():
    """Test that aw-qt.toml has been properly configured."""
    config_path = Path("C:/Users/dmortensen/AppData/Local/activitywatch/activitywatch/aw-qt/aw-qt.toml")
    print(f"Testing configuration file: {config_path}")
    
    try:
        with open(config_path, 'r') as f:
            content = f.read()
        
        if 'aw-watcher-screenconnect' in content and 'autostart_modules' in content:
            print("✅ Configuration properly updated")
            return True
        else:
            print("❌ Configuration not properly updated")
            return False
    except Exception as e:
        print(f"❌ Error reading configuration: {e}")
        return False

def test_executable_version():
    """Test that the executable runs and returns version information."""
    exe_path = "C:/Users/dmortensen/AppData/Local/Programs/ActivityWatch/aw-watcher-screenconnect.exe"
    print("Testing executable version...")
    
    try:
        result = subprocess.run([exe_path, "--version"], 
                              capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0 and "1.0.0" in result.stdout:
            print("✅ Executable version check passed")
            print(f"   Version: {result.stdout.strip()}")
            return True
        else:
            print("❌ Executable version check failed")
            print(f"   Return code: {result.returncode}")
            print(f"   Output: {result.stdout}")
            return False
    except Exception as e:
        print(f"❌ Error testing executable version: {e}")
        return False

def test_executable_help():
    """Test that the executable shows help information correctly."""
    exe_path = "C:/Users/dmortensen/AppData/Local/Programs/ActivityWatch/aw-watcher-screenconnect.exe"
    print("Testing executable help...")
    
    try:
        result = subprocess.run([exe_path, "--help"], 
                              capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0 and "ActivityWatch ScreenConnect" in result.stdout:
            print("✅ Executable help check passed")
            return True
        else:
            print("❌ Executable help check failed")
            return False
    except Exception as e:
        print(f"❌ Error testing executable help: {e}")
        return False

def test_activitywatch_connection():
    """Test connection to ActivityWatch server."""
    print("Testing ActivityWatch server connection...")
    
    try:
        import requests
        response = requests.get("http://127.0.0.1:5600/api/0/info", timeout=5)
        
        if response.status_code == 200:
            info = response.json()
            print("✅ ActivityWatch server is accessible")
            print(f"   Hostname: {info.get('hostname', 'Unknown')}")
            print(f"   Version: {info.get('version', 'Unknown')}")
            return True
        else:
            print(f"❌ ActivityWatch server returned status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error connecting to ActivityWatch server: {e}")
        print("   Make sure ActivityWatch (aw-qt.exe) is running")
        return False

def main():
    """Run all native integration tests."""
    print("=" * 70)
    print("ScreenConnect ActivityWatch Native Integration Test")
    print("=" * 70)
    print()
    
    tests = [
        ("Executable Existence", test_executable_exists),
        ("Configuration Update", test_configuration), 
        ("Executable Version", test_executable_version),
        ("Executable Help", test_executable_help),
        ("ActivityWatch Connection", test_activitywatch_connection),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"Running: {test_name}")
        print("-" * 40)
        result = test_func()
        results.append((test_name, result))
        print()
    
    # Summary
    print("=" * 70)
    print("TEST RESULTS SUMMARY")
    print("=" * 70)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
        if result:
            passed += 1
    
    print()
    print(f"Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print()
        print("🎉 ALL TESTS PASSED!")
        print("Native ActivityWatch integration is ready for use.")
        print()
        print("Next steps:")
        print("1. Restart ActivityWatch (aw-qt.exe)")
        print("2. Look for 'aw-watcher-screenconnect' in system tray menu")
        print("3. Toggle the watcher on/off via system tray")
        return 0
    else:
        print()
        print("❌ Some tests failed. Please check the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
