# ActivityWatch ScreenConnect Integration

Native ActivityWatch watcher for ConnectWise ScreenConnect events.

## Overview

This project provides a native integration between ActivityWatch and ConnectWise ScreenConnect, automatically capturing session events (connections, disconnections, network events) and storing them in ActivityWatch for activity tracking and analysis.

## Features

- **Native Integration**: Direct integration with ActivityWatch ecosystem
- **Real-time Monitoring**: Captures ScreenConnect events as they occur
- **Event Classification**: Categorizes events as connected, disconnected, or network events
- **System Tray Integration**: Runs seamlessly with ActivityWatch aw-qt
- **Auto-start Support**: Automatically starts with ActivityWatch
- **Clean Event Data**: Sanitizes Windows event log messages for web interface compatibility

## Event Types Captured

- **Connection Events** (ID: 100): When ScreenConnect client connects to host
- **Disconnection Events** (ID: 101): When ScreenConnect client disconnects from host  
- **Network Events** (ID: 20): Network connection establishment events

## Installation

### Prerequisites

- Python 3.7+
- ActivityWatch installed and running
- Windows (uses Windows Event Log)
- Required Python packages:
  - `pywin32` (Windows Event Log access)
  - `aw-client` (ActivityWatch client library)

### Setup

1. Clone this repository to your ActivityWatch directory
2. Install dependencies: `pip install pywin32 aw-client`
3. Build executable: `pyinstaller aw-watcher-screenconnect.spec`
4. Copy executable to ActivityWatch installation directory
5. Configure ActivityWatch to auto-start the watcher

## Usage

### Production Mode
```bash
aw-watcher-screenconnect
```

### Testing Mode (connects to port 5666)
```bash
aw-watcher-screenconnect --testing
```

### Custom Configuration
```bash
aw-watcher-screenconnect --poll-interval 30 --host localhost
```

## Development

### Project Structure

```
activitywatch-screenconnect/
├── aw-watcher-screenconnect.py    # Main watcher script
├── aw-watcher-screenconnect.spec  # PyInstaller spec file
├── test_connection.py             # Connection testing script
├── single_run_test.py            # Single run event processing test
├── minimal_test.py               # Minimal functionality test
└── NATIVE_INTEGRATION.md         # Integration documentation
```

### Key Components

- **Event Monitoring**: Uses Windows Event Log API to capture ScreenConnect events
- **Event Processing**: Maps Windows events to ActivityWatch Event objects
- **Message Sanitization**: Cleans Windows CRLF characters for web compatibility
- **Bucket Management**: Uses custom `screenconnect.session` bucket type

### Running Tests

```bash
python test_connection.py         # Test ActivityWatch connection
python single_run_test.py         # Process historical events once
python minimal_test.py            # Minimal connection test
```

## Technical Details

### Bucket Configuration
- **Bucket ID**: `aw-screenconnect`
- **Bucket Type**: `screenconnect.session`
- **Client Name**: `aw-watcher-screenconnect`

### Event Data Structure
```json
{
  "timestamp": "2025-08-07T07:01:48Z",
  "duration": 0.0,
  "data": {
    "category": "screenconnect.session",
    "label": "connected",
    "id": 100,
    "provider": "ScreenConnect",
    "message": "Connected Version: 25.4.25.9314 Executable Path: C:\\Program Files..."
  }
}
```

## Troubleshooting

### Common Issues

1. **Permission Errors**: Ensure script runs with appropriate permissions to read Windows Event Log
2. **ActivityWatch Connection**: Verify ActivityWatch server is running on correct port
3. **Missing Dependencies**: Install `pywin32` and `aw-client` packages
4. **No Events Captured**: Check Windows Event Log for ScreenConnect entries

### Debug Mode
Enable verbose logging by modifying the script or check ActivityWatch logs for connection issues.

## Version History

- **v1.0.0**: Initial release with core functionality
  - Event capture and processing
  - ActivityWatch integration
  - Message sanitization
  - Web interface compatibility fixes

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is developed for internal use with ConnectWise ScreenConnect and ActivityWatch integration.

## Support

For issues and questions, refer to the NATIVE_INTEGRATION.md file for detailed technical documentation.
