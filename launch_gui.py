#!/usr/bin/env python3
"""
WIDS GUI Launcher Script
Quick-start script for launching the Wi-Fi Intrusion Detection System GUI
"""

import sys
import os
import platform
import subprocess
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def check_python_version():
    """Verify Python version meets minimum requirement"""
    required_version = (3, 8)
    current_version = sys.version_info[:2]
    
    if current_version < required_version:
        logger.error(f"Python {required_version[0]}.{required_version[1]}+ required")
        logger.error(f"You are running Python {current_version[0]}.{current_version[1]}")
        return False
    
    logger.info(f"✓ Python version check passed ({sys.version.split()[0]})")
    return True


def check_tkinter():
    """Verify tkinter is available"""
    try:
        import tkinter
        logger.info("✓ Tkinter is available")
        return True
    except ImportError:
        logger.error("✗ Tkinter is not available")
        
        # Provide OS-specific installation instructions
        os_name = platform.system()
        if os_name == "Darwin":
            logger.error("  macOS: Tkinter comes with Python")
            logger.error("  Try: brew install python-tk")
        elif os_name == "Linux":
            logger.error("  Linux: Install tkinter package")
            logger.error("  Ubuntu/Debian: sudo apt-get install python3-tk")
            logger.error("  Fedora/RHEL: sudo dnf install python3-tkinter")
        elif os_name == "Windows":
            logger.error("  Windows: Tkinter is included with Python")
            logger.error("  Reinstall Python and check 'tcl/tk' option")
        
        return False


def check_required_modules():
    """Check that required modules can be imported"""
    required_modules = [
        ('scapy', 'Packet capture library'),
        ('psutil', 'System utilities'),
        ('sqlite3', 'Database'),
    ]
    
    missing_modules = []
    
    for module_name, description in required_modules:
        try:
            __import__(module_name)
            logger.info(f"✓ {module_name} available ({description})")
        except ImportError:
            missing_modules.append((module_name, description))
            logger.error(f"✗ {module_name} not found ({description})")
    
    if missing_modules:
        logger.error("\nMissing modules. Install dependencies with:")
        logger.error("  pip install -r requirements.txt")
        return False
    
    return True


def check_elevated_privileges():
    """Warn if not running with elevated privileges"""
    os_name = platform.system()
    
    try:
        if os_name == "Windows":
            import ctypes
            is_admin = ctypes.windll.shell32.IsUserAnAdmin()
            if not is_admin:
                logger.warning("⚠ Not running as Administrator")
                logger.warning("  GUI will work, but packet capture requires admin privileges")
                logger.warning("  Run as Administrator for full functionality")
        elif os_name in ["Linux", "Darwin"]:
            if os.geteuid() != 0:
                logger.warning("⚠ Not running as root")
                logger.warning("  GUI will work, but packet capture requires root privileges")
                logger.warning("  Run with sudo for full functionality")
    except Exception as e:
        logger.debug(f"Could not check privileges: {e}")


def check_packet_capture_driver():
    """Check for packet capture driver availability"""
    os_name = platform.system()
    
    try:
        if os_name == "Windows":
            # Check for Npcap or WinPcap (optional - packet capture driver)
            logger.info("ℹ Npcap/WinPcap (packet driver) - optional for GUI")
            logger.info("  Download from: https://nmap.org/npcap/")
            logger.info("  Required only for packet capture functionality")
        
        elif os_name == "Linux":
            # Check for libpcap
            result = subprocess.run(
                ["dpkg", "-l", "libpcap0.8"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                logger.info("✓ libpcap packet driver available")
            else:
                logger.warning("⚠ libpcap not detected")
                logger.warning("  Install with: sudo apt-get install libpcap-dev")
    
    except Exception as e:
        logger.debug(f"Could not check packet driver: {e}")
    
    return True


def check_data_directory():
    """Ensure data directory exists"""
    data_dir = Path("data")
    
    try:
        data_dir.mkdir(exist_ok=True)
        logger.info(f"✓ Data directory ready: {data_dir.absolute()}")
        return True
    except Exception as e:
        logger.error(f"✗ Could not create data directory: {e}")
        return False


def check_config_file():
    """Verify configuration file exists"""
    config_path = Path("config/config.ini")
    
    if config_path.exists():
        logger.info(f"✓ Configuration file found: {config_path.absolute()}")
        return True
    else:
        logger.error(f"✗ Configuration file not found: {config_path.absolute()}")
        logger.error("  Please ensure config/config.ini exists")
        return False


def run_pre_flight_checks():
    """Run all pre-flight checks"""
    logger.info("=" * 60)
    logger.info("WIDS GUI - Pre-Flight Checks")
    logger.info("=" * 60 + "\n")
    
    checks = [
        ("Python Version", check_python_version),
        ("Tkinter", check_tkinter),
        ("Required Modules", check_required_modules),
        ("Data Directory", check_data_directory),
        ("Configuration File", check_config_file),
        ("Packet Capture Driver", check_packet_capture_driver),
    ]
    
    results = []
    for check_name, check_func in checks:
        try:
            result = check_func()
            results.append((check_name, result))
        except Exception as e:
            logger.error(f"✗ {check_name} check failed: {e}")
            results.append((check_name, False))
        
        logger.info("")
    
    # Check elevated privileges (just warning, not failure)
    check_elevated_privileges()
    
    # Summary
    logger.info("=" * 60)
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    if passed == total:
        logger.info(f"✓ All checks passed ({passed}/{total})")
        logger.info("Ready to launch GUI!")
    else:
        logger.error(f"✗ {total - passed} check(s) failed")
        return False
    
    logger.info("=" * 60 + "\n")
    return True


def launch_gui():
    """Launch the WIDS GUI application"""
    try:
        logger.info("Launching WIDS GUI...")
        logger.info("(This window will close when you exit the GUI)\n")
        
        # Import and run GUI
        from wids_gui import main
        main()
        
    except KeyboardInterrupt:
        logger.info("\nGUI closed by user")
    except Exception as e:
        logger.error(f"Error launching GUI: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


def main():
    """Main entry point"""
    # Change to project directory
    project_dir = Path(__file__).parent
    os.chdir(project_dir)
    
    # Run pre-flight checks
    if not run_pre_flight_checks():
        logger.error("\nPre-flight checks failed. Please fix issues above and try again.")
        return 1
    
    # Launch GUI
    if not launch_gui():
        return 1
    
    logger.info("WIDS GUI closed normally")
    return 0


if __name__ == "__main__":
    sys.exit(main())
