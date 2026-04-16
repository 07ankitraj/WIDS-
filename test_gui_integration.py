"""
GUI Integration Test and Demo Script
Tests WIDS GUI components and their integration with the core engine
"""

import sys
import os
import time
import logging
from datetime import datetime, timedelta

# Ensure project is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_imports():
    """Test that all GUI components can be imported successfully"""
    logger.info("Testing GUI component imports...")
    
    try:
        from gui.dashboard import DashboardFrame, CircularGauge
        logger.info("✓ Dashboard imports successful")
    except ImportError as e:
        logger.error(f"✗ Dashboard import failed: {e}")
        return False
    
    try:
        from gui.device_list import DeviceListFrame
        logger.info("✓ Device list imports successful")
    except ImportError as e:
        logger.error(f"✗ Device list import failed: {e}")
        return False
    
    try:
        from gui.alerts_panel import AlertsPanel
        logger.info("✓ Alerts panel imports successful")
    except ImportError as e:
        logger.error(f"✗ Alerts panel import failed: {e}")
        return False
    
    try:
        from gui.traffic_chart import TrafficChartFrame
        logger.info("✓ Traffic chart imports successful")
    except ImportError as e:
        logger.error(f"✗ Traffic chart import failed: {e}")
        return False
    
    try:
        from gui.system_logs import SystemLogsFrame
        logger.info("✓ System logs imports successful")
    except ImportError as e:
        logger.error(f"✗ System logs import failed: {e}")
        return False
    
    return True


def test_wids_engine_integration():
    """Test WIDS engine integration"""
    logger.info("Testing WIDS engine integration...")
    
    try:
        from src.wids_engine import WIDSEngine
        logger.info("✓ WIDS engine import successful")
        
        # Initialize engine
        wids = WIDSEngine()
        logger.info("✓ WIDS engine initialization successful")
        
        # Test core methods
        summary = wids.get_device_summary()
        logger.info(f"✓ Device summary: {summary}")
        
        alerts = wids.get_recent_alerts(hours=1)
        logger.info(f"✓ Recent alerts: {len(alerts)} alerts found")
        
        return True, wids
        
    except Exception as e:
        logger.error(f"✗ WIDS engine test failed: {e}")
        return False, None


def test_database_integration():
    """Test database integration"""
    logger.info("Testing database integration...")
    
    try:
        from src.database import WIDSDatabase
        from src.config_manager import ConfigManager
        
        config = ConfigManager("config/config.ini")
        db_path = config.get('database', 'db_path', fallback='./data/wids.db')
        
        db = WIDSDatabase(db_path)
        logger.info("✓ Database connection successful")
        
        # Test database methods
        devices = db.get_all_devices()
        logger.info(f"✓ Retrieved {len(devices)} devices from database")
        
        alerts = db.get_recent_alerts(hours=24)
        logger.info(f"✓ Retrieved {len(alerts)} recent alerts")
        
        stats = db.get_statistics()
        logger.info(f"✓ Database stats: {stats}")
        
        db.close()
        return True
        
    except Exception as e:
        logger.error(f"✗ Database test failed: {e}")
        return False


def test_gui_initialization():
    """Test that GUI can be initialized (without displaying)"""
    logger.info("Testing GUI initialization...")
    
    try:
        import tkinter as tk
        from wids_gui import WIDSApplication
        
        logger.info("✓ GUI imports successful")
        
        # Create root window
        root = tk.Tk()
        root.withdraw()  # Hide window
        
        # Initialize app
        app = WIDSApplication(root)
        logger.info("✓ WIDS Application initialized successfully")
        
        # Verify app state
        assert app.colors is not None, "Colors not initialized"
        assert app.wids_engine is not None, "WIDS engine not initialized"
        logger.info("✓ App state verified")
        
        # Cleanup
        root.destroy()
        return True
        
    except Exception as e:
        logger.error(f"✗ GUI initialization test failed: {e}")
        return False


def print_summary(results):
    """Print test summary"""
    print("\n" + "=" * 60)
    print("WIDS GUI INTEGRATION TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{test_name:.<50} {status}")
    
    print("-" * 60)
    print(f"Total: {passed}/{total} tests passed")
    print("=" * 60)
    
    if passed == total:
        print("\n✓ All tests passed! GUI is ready to use.")
        return True
    else:
        print(f"\n✗ {total - passed} test(s) failed. Please review errors above.")
        return False


def main():
    """Run all integration tests"""
    logger.info("Starting WIDS GUI Integration Tests...\n")
    
    results = {}
    
    # Test 1: Imports
    results["GUI Component Imports"] = test_imports()
    
    # Test 2: Database
    results["Database Integration"] = test_database_integration()
    
    # Test 3: WIDS Engine
    engine_ok, wids_engine = test_wids_engine_integration()
    results["WIDS Engine Integration"] = engine_ok
    
    # Test 4: GUI Initialization
    results["GUI Initialization"] = test_gui_initialization()
    
    # Print summary
    success = print_summary(results)
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
