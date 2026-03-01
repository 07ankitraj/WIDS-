# Wi-Fi Intrusion Detection System (Mini WIDS)

A comprehensive Wi-Fi Intrusion Detection System that monitors your local network for security threats and suspicious activities.

## Features

🔍 **Real-time Monitoring**
- Continuous Wi-Fi network packet analysis
- Device detection and tracking
- Traffic pattern analysis

🚨 **Threat Detection**
- Unknown device detection
- MAC address spoofing detection  
- Traffic spike monitoring
- Rogue access point detection
- Deauthentication attack detection

📢 **Alerting System**
- Desktop notifications
- Sound alerts (optional)
- Comprehensive logging
- Alert severity levels

💾 **Data Management**
- SQLite database for device tracking
- Historical analysis
- Known device whitelist
- Alert management

## Requirements

- Python 3.8 or higher
- Administrative/root privileges (for packet capture)
- Compatible wireless network adapter
- Windows, Linux, or macOS

## Installation

1. **Clone or download the project:**
   ```bash
   git clone <repository-url>
   cd Iem-labs-Project
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Create necessary directories:**
   ```bash
   mkdir data logs
   ```

4. **Configure the system:**
   - Edit `config/config.ini` to customize settings
   - Add your known devices to the whitelist

## Configuration

Edit `config/config.ini` to customize WIDS behavior:

### Network Settings
- `interface`: Network interface to monitor (auto-detect if blank)
- `scan_interval`: How often to scan for devices (seconds)
- `traffic_window`: Traffic analysis window (seconds)

### Detection Settings
- `detect_unknown_devices`: Enable unknown device alerts
- `detect_mac_spoofing`: Enable MAC spoofing detection  
- `detect_traffic_spikes`: Enable traffic spike detection
- `traffic_spike_threshold`: Packets per second threshold

### Notification Settings
- `desktop_notifications`: Enable desktop notifications
- `sound_alerts`: Enable sound alerts
- `notification_timeout`: Notification display time

### Known Devices
Add your trusted devices to prevent false alerts:
```ini
[whitelist]
known_devices = 
    00:11:22:33:44:55,My Laptop
    aa:bb:cc:dd:ee:ff,My Phone
    # Add more devices as needed
```

## Usage

### Starting WIDS
```bash
# Start with default configuration
python wids_cli.py start

# Start with custom config file
python wids_cli.py start -c path/to/config.ini
```

### Checking Status
```bash
# Show current status and statistics
python wids_cli.py status

# List recent alerts (last 24 hours)
python wids_cli.py alerts

# List alerts from last 6 hours
python wids_cli.py alerts -H 6
```

### Managing Known Devices
```bash
# Add a device to known devices list
python wids_cli.py add-device aa:bb:cc:dd:ee:ff "Device Name"

# Add device without name
python wids_cli.py add-device aa:bb:cc:dd:ee:ff
```

### Testing
```bash
# Test notification system
python wids_cli.py test-notifications
```

## Project Structure

```
Iem-labs-Project/
├── config/
│   └── config.ini              # Configuration file
├── src/
│   ├── wids_engine.py          # Main WIDS engine
│   ├── database.py             # Database management
│   ├── notifications.py        # Notification system
│   ├── config_manager.py       # Configuration management
│   ├── device_tracker.py       # Device tracking and fingerprinting
│   ├── anomaly_detector.py     # Anomaly detection algorithms
│   └── logging_utils.py        # Logging utilities
├── data/                       # Database files
├── logs/                       # Log files
├── wids_cli.py                 # Command-line interface
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## Security Features

### Unknown Device Detection
- Monitors for new devices connecting to the network
- Cross-references against known device whitelist
- Vendor identification using MAC OUI lookup

### MAC Spoofing Detection
- Analyzes device behavior patterns
- Signal strength variance analysis
- Timing pattern analysis
- Vendor consistency checking

### Traffic Spike Detection  
- Monitors packet rates per device
- Establishes baseline behavior patterns
- Detects deviations from normal traffic

### Rogue Access Point Detection
- Identifies suspicious network names
- Monitors for fake access points
- Security type analysis

## Logging

WIDS creates detailed logs in the `logs/` directory:

- `wids.log`: General application logs
- `wids_security.log`: Security-specific events
- Log rotation to prevent disk space issues

## Troubleshooting

### Permission Issues
WIDS requires elevated privileges for packet capture:

**Windows:**
```bash
# Run as Administrator
python wids_cli.py start
```

**Linux/macOS:**
```bash
sudo python wids_cli.py start
```

### Interface Detection Issues
If automatic interface detection fails:

1. List available interfaces:
   ```bash
   # Windows
   ipconfig
   
   # Linux
   ip link show
   
   # macOS  
   ifconfig
   ```

2. Specify interface in `config/config.ini`:
   ```ini
   [network]
   interface = wlan0
   ```

### Notification Issues
If desktop notifications don't work:

1. Install plyer dependency:
   ```bash
   pip install plyer
   ```

2. Check notification settings in config
3. Test notifications:
   ```bash
   python wids_cli.py test-notifications
   ```

## Development

### Running Tests
Each module includes test functions:
```bash
# Test individual modules
python src/database.py
python src/notifications.py
python src/device_tracker.py
```

### Adding New Detection Algorithms
1. Implement detection logic in `src/anomaly_detector.py`
2. Add configuration options to `config/config.ini`  
3. Update `src/wids_engine.py` to use new detection
4. Add CLI options if needed

### Database Schema
WIDS uses SQLite with the following main tables:
- `devices`: Device information and tracking
- `alerts`: Security alerts and events  
- `traffic_stats`: Traffic statistics
- `known_networks`: Trusted networks

## Security Considerations

- **Data Privacy**: All monitoring is local - no data is sent externally
- **Privilege Requirements**: Administrative access needed for packet capture
- **Network Impact**: Passive monitoring with minimal network overhead
- **False Positives**: Configure known devices to reduce false alerts

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

## License

This project is for educational and security research purposes.

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review log files for error details
3. Test individual components
4. Open an issue with detailed information

---

**⚠️ Important**: This tool is designed for monitoring networks you own or have explicit permission to monitor. Ensure compliance with local laws and regulations.