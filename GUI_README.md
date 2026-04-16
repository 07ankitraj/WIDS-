# Wi-Fi Intrusion Detection System (WIDS) - GUI Documentation

## Overview

The WIDS GUI is a modern, real-time monitoring application for detecting Wi-Fi network intrusions and anomalies. It provides comprehensive visualization of network activity, detected devices, and security alerts.

## Features

### 📊 Dashboard Components

#### 1. **Detected Devices Panel** (Top Left)
- Real-time list of all detected Wi-Fi devices
- Displays MAC address, vendor information, and signal strength
- Color-coded by device status:
  - **Green**: Known/trusted devices
  - **Orange**: Unknown devices
  - **Red**: Threat/compromised devices
- Auto-refresh capability with manual refresh button

#### 2. **Security Alerts Panel** (Top Right)
- Live feed of security events and anomalies
- Severity indicators:
  - 🔴 **HIGH**: Critical threats requiring immediate attention
  - 🟠 **MEDIUM**: Suspicious activity worth investigating
  - 🟢 **LOW**: Informational events
- Timestamp and message for each alert
- Clear button to dismiss display (data retained in database)

#### 3. **Network Statistics** (Middle)
- **Normal Traffic Gauge**: Shows total number of detected devices
- **Critical Threats Gauge**: Displays count of unresolved high-severity alerts
- Real-time updates with circular progress visualization

#### 4. **Traffic Activity Chart** (Bottom Left)
- Dual-line graph showing:
  - **Cyan Line**: Normal traffic volume (device count over time)
  - **Red Line**: Threat detection rate (alerts in past hour)
- Time-based x-axis showing last 20 minutes
- Grid background for easy value reading
- Legend for line interpretation

#### 5. **System Logs** (Bottom Right)
- Timestamped log entries with severity tags
- Log levels: INFO, NOTICE, WARNING, ALERT
- Shows last 12 events from past 6 hours
- Color-coded for quick severity assessment

### 🎮 Control Buttons

- **▶ Start Monitoring**: Begin network packet capture and analysis
- **⬛ Stop Monitoring**: Halt monitoring and packet capture
- Buttons enable/disable based on monitoring state

## Installation

### Prerequisites
- Python 3.8 or higher
- Windows, macOS, or Linux
- Administrator/root privileges for packet capture
- Wireless adapter support (Npcap on Windows, libpcap on Linux/macOS)

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Install Packet Capture Driver

**Windows:**
- Download and install [Npcap](https://nmap.org/npcap/) (recommended)
- Or use WinPcap (legacy, less stable)

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get install libpcap-dev
```

**macOS:**
```bash
brew install libpcap
```

### 3. Run the GUI

```bash
python wids_gui.py
```

Note: You may need to run with elevated privileges:
```bash
sudo python wids_gui.py  # Linux/macOS
# Run as Administrator on Windows
```

## Architecture

### Module Structure

```
wids_gui.py                 # Main GUI application entry point
├── gui/
│   ├── __init__.py
│   ├── dashboard.py        # Statistics gauges and circular graphs
│   ├── device_list.py      # Detected devices table
│   ├── alerts_panel.py     # Security alerts feed
│   ├── traffic_chart.py    # Traffic visualization chart
│   └── system_logs.py      # Event log display
├── src/
│   ├── wids_engine.py      # Core monitoring engine
│   ├── database.py         # SQLite database layer
│   ├── device_tracker.py   # Device identification and tracking
│   ├── anomaly_detector.py # Threat detection algorithms
│   ├── notifications.py    # Alert notifications
│   └── config_manager.py   # Configuration management
└── config/
    └── config.ini          # Application settings
```

### Data Flow

```
Packet Capture (scapy)
        ↓
WIDS Engine (Processing)
        ↓
Anomaly Detection
        ↓
Database (SQLite)
        ↓
GUI Update Loop (Every 2 seconds)
        ↓
Visual Components Refresh
```

## Configuration

Edit `config/config.ini` to customize behavior:

```ini
[network]
# Network interface to monitor (leave blank for auto-detection)
interface = 

# Scan interval in seconds
scan_interval = 30

[detection]
# Enable/disable detection features
detect_unknown_devices = true
detect_mac_spoofing = true
detect_traffic_spikes = true

# Traffic spike threshold (packets per second)
traffic_spike_threshold = 100

[notifications]
# Desktop notifications
desktop_notifications = true
sound_alerts = false

[database]
# Database file location
db_path = ./data/wids.db
```

## Usage Guide

### Starting Monitoring

1. Launch the GUI: `python wids_gui.py`
2. Wait for the application window to appear
3. Click **▶ Start Monitoring** button
4. A notification will confirm monitoring has started
5. The application will begin capturing packets on the detected interface

### Understanding Alerts

When the system detects suspicious activity, you'll see alerts in the **Security Alerts** panel:

| Alert Type | Meaning | Action |
|-----------|---------|--------|
| Unknown Device Detected | New MAC address on network | Verify device identity, whitelist if trusted |
| MAC Spoofing Detected | Same MAC from different locations | Investigate potential network attack |
| Traffic Spike Detected | Unusual traffic volume from device | Check device for malware/compromise |

### Viewing Device Information

The **Detected Devices** panel shows:
- **MAC Address**: Physical device identifier
- **Vendor**: Manufacturer of device (from vendor database)
- **Signal**: RSSI signal strength in dBm (lower = weaker signal)

### Interpreting Charts

**Traffic Activity Chart:**
- Y-axis: Count (devices or alerts)
- X-axis: Time (20-minute window)
- Cyan peaks: Network activity
- Red peaks: Security events

### Stopping Monitoring

1. Click **⬛ Stop Monitoring** button
2. Confirm the stop action if prompted
3. The application will cease packet capture
4. Historical data remains in the database

## Testing

Run the integration test suite:

```bash
python test_gui_integration.py
```

This will test:
- GUI component imports
- WIDS engine integration
- Database connectivity
- GUI initialization

## Troubleshooting

### "Packet Capture Not Available" Error

**Windows:**
- Install Npcap from: https://nmap.org/npcap/
- Run GUI as Administrator
- Restart after Npcap installation

**Linux/macOS:**
```bash
# Linux
sudo apt-get install libpcap-dev
# macOS
brew install libpcap
```

### "No Wireless Interface Detected"

- Configure interface manually in `config.ini`
- Check wireless adapter is connected and enabled
- Run with administrator/root privileges

### GUI Doesn't Display

- Ensure tkinter is installed: `python -m tkinter`
- On Linux: `sudo apt-get install python3-tk`
- On macOS: tkinter comes with Python

### No Devices/Alerts Showing

- Monitoring must be started first (click Start button)
- Requires active wireless device on network
- Wait 30+ seconds for initial device scan
- Check database at `./data/wids.db`

## Performance Considerations

- **Update Interval**: GUI updates every 2 seconds (configurable)
- **Database**: SQLite handles up to ~1000 devices efficiently
- **Memory**: Typical usage ~150-200 MB
- **CPU**: <5% average on modern systems during monitoring

## Security Notes

- GUI requires **elevated privileges** for packet capture
- All data stored locally in SQLite database
- No data sent to external servers
- Configuration file contains no sensitive credentials
- Logs stored in `./logs/` directory

## API Reference for Developers

### WIDSApplication Class

```python
from wids_gui import WIDSApplication
import tkinter as tk

root = tk.Tk()
app = WIDSApplication(root)
root.mainloop()
```

### Adding Custom Panels

```python
class CustomPanel(tk.Frame):
    def __init__(self, parent, colors, wids_engine):
        super().__init__(parent, bg=colors['bg_card'])
        self.colors = colors
        self.wids_engine = wids_engine
        # Initialize your widgets
    
    def update_data(self):
        # Called every 2 seconds
        # Fetch data from wids_engine and update display
        pass
```

## Contributing

To add new features or fix bugs:

1. Create feature branch: `git checkout -b feature/new-feature`
2. Make changes and test thoroughly
3. Run: `python test_gui_integration.py`
4. Submit pull request with description

## License

This project is part of the Wi-Fi Intrusion Detection System (WIDS) project.

## Support

For issues or questions:
1. Check the Troubleshooting section above
2. Ensure all prerequisites are installed
3. Review logs in `./logs/` directory
4. Consult the WIDS documentation

---

**Last Updated:** April 2026
**Version:** 1.0.0
