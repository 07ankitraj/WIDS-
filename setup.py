"""
Setup and installation script for WIDS
Helps configure the environment and check dependencies
"""

import sys
import os
import subprocess
import platform
from pathlib import Path


def check_python_version():
    """Check Python version compatibility"""
    print("🐍 Checking Python version...")
    
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        print(f"Current version: {sys.version}")
        return False
    
    print(f"✅ Python {sys.version.split()[0]} is compatible")
    return True


def check_admin_privileges():
    """Check if running with administrative privileges"""
    print("🔑 Checking administrative privileges...")
    
    try:
        if platform.system() == "Windows":
            import ctypes
            is_admin = ctypes.windll.shell32.IsUserAnAdmin()
        else:
            is_admin = os.geteuid() == 0
        
        if is_admin:
            print("✅ Running with administrative privileges")
            return True
        else:
            print("⚠️  Not running with administrative privileges")
            print("WIDS requires elevated privileges for packet capture")
            return False
    
    except Exception as e:
        print(f"❓ Could not determine privilege level: {e}")
        return False


def install_dependencies():
    """Install Python dependencies"""
    print("📦 Installing Python dependencies...")
    
    requirements_file = Path("requirements.txt")
    if not requirements_file.exists():
        print("❌ requirements.txt not found")
        return False
    
    try:
        # Install dependencies
        cmd = [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        
        print("✅ Dependencies installed successfully")
        return True
    
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        print(f"Error output: {e.stderr}")
        return False


def create_directories():
    """Create necessary directories"""
    print("📁 Creating directories...")
    
    directories = ["data", "logs", "config"]
    
    for directory in directories:
        dir_path = Path(directory)
        if not dir_path.exists():
            try:
                dir_path.mkdir(parents=True, exist_ok=True)
                print(f"✅ Created directory: {directory}")
            except Exception as e:
                print(f"❌ Failed to create {directory}: {e}")
                return False
        else:
            print(f"✅ Directory exists: {directory}")
    
    return True


def check_network_interfaces():
    """Check available network interfaces"""
    print("🌐 Checking network interfaces...")
    
    try:
        import psutil
        
        interfaces = psutil.net_if_addrs()
        wireless_interfaces = []
        
        print("Available network interfaces:")
        for iface_name, addresses in interfaces.items():
            print(f"   • {iface_name}")
            
            # Look for wireless interfaces
            if any(pattern in iface_name.lower() for pattern in ['wlan', 'wifi', 'wireless']):
                wireless_interfaces.append(iface_name)
        
        if wireless_interfaces:
            print(f"\n✅ Wireless interfaces detected: {', '.join(wireless_interfaces)}")
        else:
            print("⚠️  No wireless interfaces detected")
            print("You may need to manually configure the interface in config.ini")
        
        return True
    
    except ImportError:
        print("❌ psutil not available - install dependencies first")
        return False
    
    except Exception as e:
        print(f"❌ Error checking interfaces: {e}")
        return False


def check_scapy_capabilities():
    """Check if Scapy can capture packets"""
    print("📡 Testing packet capture capabilities...")
    
    try:
        from scapy.all import get_if_list
        
        interfaces = get_if_list()
        if interfaces:
            print("✅ Scapy can access network interfaces")
            return True
        else:
            print("❌ Scapy cannot access network interfaces")
            return False
    
    except ImportError:
        print("❌ Scapy not available - install dependencies first")
        return False
    
    except Exception as e:
        print(f"⚠️  Scapy test failed: {e}")
        print("This may be due to insufficient privileges or driver issues")
        return False


def create_sample_config():
    """Create sample configuration if it doesn't exist"""
    print("⚙️  Checking configuration...")
    
    config_file = Path("config/config.ini")
    
    if config_file.exists():
        print("✅ Configuration file exists")
        return True
    
    try:
        sample_config = """[network]
# Network interface to monitor (leave blank for auto-detection)
interface = 

# Monitor mode (requires compatible wireless adapter)
monitor_mode = false

# Scan interval in seconds
scan_interval = 30

# Traffic monitoring window in seconds
traffic_window = 300

[detection]
# Unknown device detection
detect_unknown_devices = true

# MAC spoofing detection
detect_mac_spoofing = true

# Traffic spike detection
detect_traffic_spikes = true

# Threshold for traffic spike (packets per second)
traffic_spike_threshold = 100

# Minimum packets for MAC spoofing detection
mac_spoofing_min_packets = 50

[database]
# Database file path
db_path = ./data/wids.db

# Keep logs for X days
log_retention_days = 30

[notifications]
# Enable desktop notifications
desktop_notifications = true

# Enable sound alerts
sound_alerts = false

# Notification timeout in seconds
notification_timeout = 10

[logging]
# Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
log_level = INFO

# Log file path
log_file = ./logs/wids.log

# Max log file size in MB
max_log_size = 50

# Number of backup log files
log_backup_count = 5

[whitelist]
# Known devices (MAC addresses) - one per line
# Format: aa:bb:cc:dd:ee:ff,Device Name
known_devices = 
    # Add your devices here
    # example: 00:11:22:33:44:55,My Laptop
"""
        
        with open(config_file, 'w') as f:
            f.write(sample_config)
        
        print(f"✅ Created sample configuration: {config_file}")
        return True
    
    except Exception as e:
        print(f"❌ Failed to create configuration: {e}")
        return False


def run_tests():
    """Run basic tests to verify installation"""
    print("🧪 Running basic tests...")
    
    try:
        # Import key modules to test
        from src.config_manager import ConfigManager
        from src.database import WIDSDatabase
        print("✅ Core modules imported successfully")
        
        # Test configuration
        config = ConfigManager("config/config.ini")
        print("✅ Configuration manager works")
        
        # Test database
        db_path = os.path.join("data", "test_wids.db")
        db = WIDSDatabase(db_path)
        db.close()
        # Clean up test database
        if os.path.exists(db_path):
            os.remove(db_path)
        print("✅ Database functionality works")
        
        return True
    
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False


def print_next_steps():
    """Print next steps for the user"""
    print("\n" + "="*50)
    print("🎉 WIDS Setup Complete!")
    print("="*50)
    
    print("\n📋 Next Steps:")
    print("1. Review and customize config/config.ini")
    print("2. Add your known devices to the whitelist")
    print("3. Run with administrative privileges:")
    
    if platform.system() == "Windows":
        print("   • Open Command Prompt as Administrator")
        print("   • python wids_cli.py start")
    else:
        print("   • sudo python wids_cli.py start")
    
    print("\n🔧 Basic Commands:")
    print("   python wids_cli.py start          # Start monitoring")
    print("   python wids_cli.py status         # Check status")
    print("   python wids_cli.py alerts         # View recent alerts")
    print("   python wids_cli.py test-notifications  # Test notifications")
    
    print("\n📖 For more information, see README.md")


def main():
    """Main setup function"""
    print("🛡️  Wi-Fi Intrusion Detection System (WIDS)")
    print("Setup and Installation Script")
    print("="*50)
    
    success = True
    
    # Run all checks and setup steps
    checks = [
        check_python_version,
        create_directories,
        install_dependencies,
        create_sample_config,
        check_network_interfaces,
        check_scapy_capabilities,
        run_tests
    ]
    
    for check in checks:
        if not check():
            success = False
        print()  # Add spacing
    
    # Check admin privileges (warning only)
    check_admin_privileges()
    print()
    
    if success:
        print_next_steps()
    else:
        print("\n❌ Setup completed with errors")
        print("Please resolve the issues above before running WIDS")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())