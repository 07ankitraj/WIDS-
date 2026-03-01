"""
Test suite for WIDS components
Run this to test all major components of the system
"""

import sys
import os
import tempfile
import unittest
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.config_manager import ConfigManager
from src.database import WIDSDatabase
from src.device_tracker import DeviceTracker
from src.anomaly_detector import AnomalyDetector
from src.notifications import NotificationManager


class MockConfig:
    """Mock configuration for testing"""
    
    def __init__(self):
        self.config_data = {
            ('network', 'interface'): 'test_interface',
            ('network', 'scan_interval'): 30,
            ('network', 'traffic_window'): 300,
            ('detection', 'detect_unknown_devices'): True,
            ('detection', 'detect_mac_spoofing'): True,
            ('detection', 'detect_traffic_spikes'): True,
            ('detection', 'traffic_spike_threshold'): 100,
            ('detection', 'mac_spoofing_min_packets'): 50,
            ('database', 'db_path'): ':memory:',
            ('database', 'log_retention_days'): 30,
            ('notifications', 'desktop_notifications'): False,  # Disable for testing
            ('notifications', 'sound_alerts'): False,
            ('notifications', 'notification_timeout'): 5,
            ('logging', 'log_level'): 'INFO',
            ('logging', 'log_file'): './logs/test_wids.log',
            ('logging', 'max_log_size'): 10,
            ('logging', 'log_backup_count'): 3,
            ('whitelist', 'known_devices'): 'aa:aa:aa:aa:aa:aa,Test Device'
        }
    
    def get(self, section, key, fallback=None):
        return str(self.config_data.get((section, key), fallback or ''))
    
    def getint(self, section, key, fallback=None):
        value = self.config_data.get((section, key), fallback)
        return int(value) if value is not None else fallback
    
    def getboolean(self, section, key, fallback=None):
        value = self.config_data.get((section, key), fallback)
        return bool(value) if value is not None else fallback


class MockDevice:
    """Mock device for testing"""
    
    def __init__(self, mac="aa:bb:cc:dd:ee:ff"):
        self.mac_address = mac
        self.first_seen = datetime.now()
        self.last_seen = datetime.now()
        self.ssid = "TestNetwork"
        self.vendor = "Test Vendor"
        self.signal_strength = -50
        self.packet_count = 100
        self.is_associated = True
        self.auth_attempts = 1


class TestConfigManager(unittest.TestCase):
    """Test configuration manager"""
    
    def setUp(self):
        self.temp_config = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.ini')
        self.temp_config.write("""
[network]
interface = test_interface
scan_interval = 30

[detection]
detect_unknown_devices = true
traffic_spike_threshold = 100

[database]
db_path = ./data/test.db
        """)
        self.temp_config.close()
    
    def tearDown(self):
        os.unlink(self.temp_config.name)
    
    def test_config_loading(self):
        """Test configuration loading"""
        config = ConfigManager(self.temp_config.name)
        
        self.assertEqual(config.get('network', 'interface'), 'test_interface')
        self.assertEqual(config.getint('network', 'scan_interval'), 30)
        self.assertTrue(config.getboolean('detection', 'detect_unknown_devices'))
    
    def test_validation(self):
        """Test configuration validation"""  
        config = ConfigManager(self.temp_config.name)
        issues = config.validate_config()
        
        # Should have some validation issues with minimal config
        self.assertIsInstance(issues, list)


class TestDatabase(unittest.TestCase):
    """Test database functionality"""
    
    def setUp(self):
        self.db = WIDSDatabase(':memory:')  # In-memory database for testing
        self.test_device = MockDevice()
    
    def tearDown(self):
        self.db.close()
    
    def test_device_operations(self):
        """Test device CRUD operations"""
        # Update device
        self.db.update_device(self.test_device)
        
        # Get device
        device_data = self.db.get_device(self.test_device.mac_address)
        self.assertIsNotNone(device_data)
        self.assertEqual(device_data['mac_address'], self.test_device.mac_address)
        
        # Get all devices
        all_devices = self.db.get_all_devices()
        self.assertEqual(len(all_devices), 1)
    
    def test_alert_operations(self):
        """Test alert logging and retrieval"""
        # Log alert
        self.db.log_alert('test_alert', 'Test alert message', self.test_device.mac_address)
        
        # Get recent alerts
        alerts = self.db.get_recent_alerts(1)
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]['alert_type'], 'test_alert')
        
        # Get alert summary
        summary = self.db.get_alert_summary(1)
        self.assertEqual(summary.get('test_alert'), 1)
    
    def test_statistics(self):
        """Test database statistics"""
        self.db.update_device(self.test_device)
        self.db.log_alert('test_alert', 'Test message')
        
        stats = self.db.get_statistics()
        
        self.assertIsInstance(stats, dict)
        self.assertIn('total_devices', stats)
        self.assertIn('total_alerts', stats)


class TestDeviceTracker(unittest.TestCase):
    """Test device tracking functionality"""
    
    def setUp(self):
        self.config = MockConfig()
        self.db = WIDSDatabase(':memory:')
        self.tracker = DeviceTracker(self.config, self.db)
    
    def tearDown(self):
        self.db.close()
    
    def test_vendor_lookup(self):
        """Test MAC vendor lookup"""
        # Test known vendor
        apple_mac = "00:22:64:12:34:56"
        vendor = self.tracker.get_vendor(apple_mac)
        self.assertEqual(vendor, "Apple")
        
        # Test randomized MAC (locally administered bit set) 
        randomized_mac = "ff:ff:ff:ff:ff:ff"
        vendor = self.tracker.get_vendor(randomized_mac)
        self.assertEqual(vendor, "Randomized/Private")
    
    def test_known_devices(self):
        """Test known device management"""
        test_mac = "bb:bb:bb:bb:bb:bb"
        
        # Initially should not be known
        self.assertFalse(self.tracker.is_known_device(test_mac))
        
        # Add to known devices
        self.tracker.add_known_device(test_mac, "Test Device")
        self.assertTrue(self.tracker.is_known_device(test_mac))
        
        # Remove from known devices  
        self.tracker.remove_known_device(test_mac)
        self.assertFalse(self.tracker.is_known_device(test_mac))
    
    def test_device_fingerprinting(self):
        """Test device fingerprint creation"""
        device = MockDevice()
        fingerprint = self.tracker.create_device_fingerprint(device)
        
        self.assertIsInstance(fingerprint, dict)
        self.assertIn('mac_address', fingerprint)
        self.assertIn('vendor', fingerprint)
        self.assertIn('behavior_score', fingerprint)


class TestAnomalyDetector(unittest.TestCase):
    """Test anomaly detection algorithms"""
    
    def setUp(self):
        self.config = MockConfig()
        self.detector = AnomalyDetector(self.config)
    
    def test_traffic_spike_detection(self):
        """Test traffic spike detection"""
        device = MockDevice()
        device.packet_count = 200  # High packet count
        
        # First call should not detect spike (need baseline)
        result = self.detector.detect_traffic_spike(device)
        self.assertIsInstance(result, bool)
    
    def test_mac_spoofing_detection(self):
        """Test MAC spoofing detection"""
        device = MockDevice()
        device.packet_count = 60  # Above minimum threshold
        
        packet_info = {'src_mac': device.mac_address, 'type': 'data'}
        result = self.detector.detect_mac_spoofing(device, packet_info)
        self.assertIsInstance(result, bool)
    
    def test_rogue_ap_detection(self):
        """Test rogue access point detection"""
        # Test suspicious SSID
        result = self.detector.detect_rogue_ap("Free WiFi", "00:11:22:33:44:55")
        self.assertTrue(result)
        
        # Test normal SSID
        result = self.detector.detect_rogue_ap("MyHomeNetwork", "aa:bb:cc:dd:ee:ff")
        self.assertFalse(result)
    
    def test_statistics(self):
        """Test detection statistics"""
        stats = self.detector.get_detection_statistics()
        
        self.assertIsInstance(stats, dict)
        self.assertIn('devices_monitored', stats)
        self.assertIn('mac_fingerprints', stats)


class TestNotifications(unittest.TestCase):
    """Test notification system"""
    
    def setUp(self):
        self.config = MockConfig()
        self.notifier = NotificationManager(self.config)
    
    def tearDown(self):
        self.notifier.shutdown()
    
    def test_notification_sending(self):
        """Test notification sending"""
        # Test basic notification
        self.notifier.send_notification("Test", "Test message")
        
        # Test alert notification
        self.notifier.send_alert("Test Alert", "Test alert message", severity="medium")
        
        # Should not raise exceptions
        self.assertTrue(True)
    
    def test_queue_management(self):
        """Test notification queue"""
        status = self.notifier.get_queue_status()
        
        self.assertIsInstance(status, dict)
        self.assertIn('queue_length', status)
        self.assertIn('worker_running', status)
    
    def test_rate_limiting(self):
        """Test rate limiting"""
        # Send multiple notifications of same type
        for i in range(5):
            self.notifier.send_notification("Rate Test", f"Message {i}", "test_type")
        
        # Should handle rate limiting gracefully
        self.assertTrue(True)


def run_all_tests():
    """Run all test suites"""
    print("🧪 Running WIDS Test Suite")
    print("=" * 40)
    
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test cases
    test_classes = [
        TestConfigManager,
        TestDatabase,
        TestDeviceTracker, 
        TestAnomalyDetector,
        TestNotifications
    ]
    
    for test_class in test_classes:
        tests = loader.loadTestsFromTestCase(test_class)
        suite.addTests(tests)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "=" * 40)
    if result.wasSuccessful():
        print("✅ All tests passed!")
    else:
        print(f"❌ {len(result.failures)} test(s) failed")
        print(f"❌ {len(result.errors)} error(s) occurred")
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)