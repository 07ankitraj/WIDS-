# Wi-Fi Intrusion Detection System (Mini WIDS) - Quick Start Guide

## Overview
Your WIDS project is now fully set up and ready to use! This system monitors Wi-Fi networks for security threats including unknown devices, MAC spoofing, and traffic anomalies.

## Project Status
✅ **Complete** - All components have been created and configured

## Quick Start

### 1. Setup (First Time Only)
```bash
# Run the setup script to initialize everything  
python setup.py
```

### 2. Configure Your System
1. Open `config/config.ini`
2. Add your known devices to the `[whitelist]` section:
   ```ini
   [whitelist]
   known_devices = 
       aa:bb:cc:dd:ee:ff,My Laptop
       00:11:22:33:44:55,My Phone
   ```

### 3. Start Monitoring
```bash
# Start WIDS (requires admin/root privileges)
python wids_cli.py start
```

### 4. Check Status
```bash
# View current status
python wids_cli.py status

# View recent alerts  
python wids_cli.py alerts
```

## Key Features Implemented

🔍 **Real-time Monitoring**
- Wi-Fi packet analysis using Scapy
- Device detection and tracking
- Traffic pattern analysis

🚨 **Threat Detection**  
- Unknown device alerts
- MAC spoofing detection
- Traffic spike monitoring
- Rogue AP detection

📢 **Alerting**
- Desktop notifications
- Comprehensive logging
- Alert severity levels

💾 **Data Management**
- SQLite database
- Device fingerprinting
- Historical analysis

## VS Code Integration

Use the provided debug configurations:
- **Start WIDS**: Launch monitoring
- **WIDS Status**: Check system status  
- **WIDS Setup**: Run initial setup
- **Run Tests**: Execute test suite

## File Structure
```
Iem-labs-Project/
├── src/                    # Core modules
│   ├── wids_engine.py     # Main monitoring engine
│   ├── database.py        # Database management
│   ├── notifications.py   # Alert system
│   └── ...
├── config/                # Configuration
├── data/                  # Database files
├── logs/                  # Log files  
├── tests/                 # Test suite
└── wids_cli.py           # Command interface
```

## Important Notes

⚠️ **Administrator Privileges Required**
- WIDS needs elevated privileges for packet capture
- Run as Administrator (Windows) or with sudo (Linux/macOS)

🔧 **Network Configuration**
- The system auto-detects wireless interfaces
- Manually configure interface in config.ini if needed

🛡️ **Security**
- Only monitors networks you own/have permission for
- All data stays local - nothing sent externally
- Follow local laws and regulations

## Next Steps

1. **Customize Configuration**: Review `config/config.ini` settings
2. **Add Known Devices**: Update whitelist to prevent false alerts  
3. **Test Notifications**: Run `python wids_cli.py test-notifications`
4. **Start Monitoring**: Launch with admin privileges
5. **Monitor Alerts**: Check logs and notifications regularly

## Troubleshooting

- **Permission Errors**: Ensure running with admin/root privileges
- **Interface Issues**: Check available interfaces and update config
- **Dependencies**: Re-run `python setup.py` if modules missing

For detailed information, see the complete README.md file.

---
Your Wi-Fi Intrusion Detection System is ready for deployment! 🛡️