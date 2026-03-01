"""
Device Tracking module for WIDS
Handles device fingerprinting, vendor lookup, and device management
"""

import re
import logging
import sqlite3
from typing import Dict, Optional, Set
from datetime import datetime

# MAC vendor database (first 3 octets to vendor mapping)
# In production, you might want to load this from a file or API
MAC_VENDORS = {
    "00:00:0C": "Cisco Systems",
    "00:01:42": "Cisco Systems", 
    "00:0C:29": "VMware",
    "00:15:5D": "Microsoft Corporation",
    "00:16:3E": "Xensource",
    "00:1B:21": "Intel Corporation",
    "00:50:56": "VMware", 
    "08:00:27": "PCS Systemtechnik GmbH",
    "00:03:FF": "Microsoft Corporation",
    "00:07:E9": "Intel Corporation",
    "00:0F:4B": "Realtek Semiconductor Corp.",
    "00:19:99": "Fujitsu Limited",
    "00:1C:42": "Parallels",
    "00:1E:68": "Realtek Semiconductor Corp.",
    "00:21:5A": "Hon Hai Precision Ind. Co.",
    "00:22:64": "Apple",
    "00:23:32": "Apple", 
    "00:25:00": "Apple",
    "00:26:08": "Apple",
    "28:CF:E9": "Apple",
    "3C:15:C2": "Apple",
    "A4:C3:61": "Apple",
    "DC:A6:32": "Raspberry Pi Foundation",
    "B8:27:EB": "Raspberry Pi Foundation",
    "00:0C:F1": "Intel Corporation",
    "00:12:F0": "Intel Corporation",
    "00:13:02": "Intel Corporation",
    "00:15:00": "Intel Corporation",
    "00:16:EA": "Intel Corporation",
    "00:1B:77": "Intel Corporation",
    "00:1C:23": "Intel Corporation", 
    "00:1E:67": "Intel Corporation",
    "00:21:6A": "Intel Corporation",
    "00:22:FA": "Intel Corporation",
    "00:24:D7": "Intel Corporation",
    "00:26:C7": "Intel Corporation",
    "04:0E:3C": "Intel Corporation",
    "0C:8B:FD": "Intel Corporation",
    "18:59:33": "Intel Corporation",
    "34:02:86": "Intel Corporation",
    "7C:7A:91": "Intel Corporation",
    "A0:A8:CD": "Intel Corporation",
    "AC:2B:6E": "Intel Corporation",
    "D0:57:7B": "Intel Corporation",
    "F0:D5:BF": "Intel Corporation"
}


class DeviceTracker:
    """Manages device tracking and fingerprinting"""
    
    def __init__(self, config, database):
        """Initialize device tracker"""
        self.config = config
        self.db = database
        self.logger = logging.getLogger(__name__)
        
        # Known device cache
        self.known_devices: Set[str] = set()
        self.device_fingerprints: Dict[str, Dict] = {}
        
        self._load_known_devices()
        self.logger.info("Device tracker initialized")
    
    def _load_known_devices(self) -> None:
        """Load known devices from database and config"""
        try:
            # Load from database
            devices = self.db.get_all_devices()
            for device in devices:
                if device.get('is_known'):
                    self.known_devices.add(device['mac_address'].lower())
            
            # Load from config whitelist
            known_devices_config = self.config.get('whitelist', 'known_devices', fallback='')
            for line in known_devices_config.strip().split('\n'):
                line = line.strip()
                if line and not line.startswith('#'):
                    mac = line.split(',')[0].strip()
                    if mac:
                        self.known_devices.add(mac.lower())
            
            self.logger.info(f"Loaded {len(self.known_devices)} known devices")
            
        except Exception as e:
            self.logger.error(f"Error loading known devices: {e}")
    
    def is_known_device(self, mac_address: str) -> bool:
        """Check if device is in known devices list"""
        return mac_address.lower() in self.known_devices
    
    def add_known_device(self, mac_address: str, device_name: str = None) -> None:
        """Add device to known devices list"""
        mac_address = mac_address.lower()
        self.known_devices.add(mac_address)
        
        # Update database
        try:
            device_data = self.db.get_device(mac_address)
            if device_data:
                # Update existing device
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        "UPDATE devices SET is_known = 1 WHERE mac_address = ?",
                        (mac_address,)
                    )
                    conn.commit()
            
            self.logger.info(f"Added known device: {mac_address}")
            
        except Exception as e:
            self.logger.error(f"Error adding known device: {e}")
    
    def remove_known_device(self, mac_address: str) -> None:
        """Remove device from known devices list"""
        mac_address = mac_address.lower()
        self.known_devices.discard(mac_address)
        
        # Update database
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE devices SET is_known = 0 WHERE mac_address = ?",
                    (mac_address,)
                )
                conn.commit()
            
            self.logger.info(f"Removed known device: {mac_address}")
            
        except Exception as e:
            self.logger.error(f"Error removing known device: {e}")
    
    def get_vendor(self, mac_address: str) -> Optional[str]:
        """Get device vendor from MAC address"""
        try:
            # Extract OUI (first 3 octets)
            mac_clean = mac_address.upper().replace(':', '').replace('-', '')
            if len(mac_clean) < 6:
                return None
            
            oui = f"{mac_clean[0:2]}:{mac_clean[2:4]}:{mac_clean[4:6]}"
            
            # Check local vendor database
            vendor = MAC_VENDORS.get(oui)
            if vendor:
                return vendor
            
            # Try to identify common patterns
            if self._is_randomized_mac(mac_address):
                return "Randomized/Private"
            
            if self._is_virtual_mac(mac_address):
                return "Virtual Machine"
            
            return "Unknown Vendor"
            
        except Exception as e:
            self.logger.debug(f"Error getting vendor for {mac_address}: {e}")
            return None
    
    def _is_randomized_mac(self, mac_address: str) -> bool:
        """Check if MAC address appears to be randomized"""
        try:
            # Check for locally administered bit (bit 1 of first octet)
            first_octet = int(mac_address.split(':')[0], 16)
            return bool(first_octet & 0x02)
        except:
            return False
    
    def _is_virtual_mac(self, mac_address: str) -> bool:
        """Check if MAC address belongs to virtual machine"""
        vm_patterns = [
            "00:0C:29",  # VMware
            "00:50:56",  # VMware
            "00:1C:14",  # VMware
            "00:15:5D",  # Microsoft Hyper-V
            "00:16:3E",  # Xen
            "08:00:27",  # VirtualBox
            "00:1C:42",  # Parallels
        ]
        
        oui = mac_address[:8].upper()
        return oui in vm_patterns
    
    def create_device_fingerprint(self, device, packets_info: Dict = None) -> Dict:
        """Create device fingerprint for tracking"""
        try:
            fingerprint = {
                'mac_address': device.mac_address,
                'vendor': self.get_vendor(device.mac_address),
                'first_seen': device.first_seen.isoformat(),
                'ssid_history': [],
                'signal_patterns': [],
                'packet_patterns': {},
                'behavior_score': 0.0,
                'is_randomized': self._is_randomized_mac(device.mac_address)
            }
            
            # Add SSID if available
            if device.ssid:
                fingerprint['ssid_history'].append(device.ssid)
            
            # Add packet information if provided
            if packets_info:
                fingerprint['packet_patterns'] = packets_info
            
            # Calculate behavior score (0.0 = normal, 1.0 = suspicious)
            fingerprint['behavior_score'] = self._calculate_behavior_score(device, fingerprint)
            
            # Cache fingerprint
            self.device_fingerprints[device.mac_address] = fingerprint
            
            return fingerprint
            
        except Exception as e:
            self.logger.error(f"Error creating fingerprint for {device.mac_address}: {e}")
            return {}
    
    def _calculate_behavior_score(self, device, fingerprint: Dict) -> float:
        """Calculate suspicious behavior score"""
        score = 0.0
        
        try:
            # High packet count in short time
            if device.packet_count > 1000:
                time_diff = (device.last_seen - device.first_seen).total_seconds()
                if time_diff < 300:  # 5 minutes
                    score += 0.3
            
            # Multiple failed authentication attempts
            if device.auth_attempts > 5:
                score += 0.2
            
            # Randomized MAC (can be suspicious in some contexts)
            if fingerprint.get('is_randomized'):
                score += 0.1
            
            # Unknown vendor
            if fingerprint.get('vendor') == "Unknown Vendor":
                score += 0.1
            
            # Very strong signal (possibly nearby attacker)
            if device.signal_strength > -20:
                score += 0.2
            
            # No SSID probing (unusual for normal devices)
            if not device.ssid and device.packet_count > 10:
                score += 0.1
            
            return min(score, 1.0)  # Cap at 1.0
            
        except Exception as e:
            self.logger.debug(f"Error calculating behavior score: {e}")
            return 0.0
    
    def detect_mac_cloning(self, mac_address: str) -> bool:
        """Detect potential MAC address cloning"""
        try:
            # Get all devices with this MAC from database
            devices_with_mac = []
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT * FROM devices WHERE mac_address = ? ORDER BY last_seen DESC",
                    (mac_address,)
                )
                devices_with_mac = cursor.fetchall()
            
            if len(devices_with_mac) <= 1:
                return False
            
            # Check for suspicious patterns
            recent_devices = [d for d in devices_with_mac 
                            if (datetime.now() - datetime.fromisoformat(d['last_seen'])).total_seconds() < 3600]
            
            # Multiple instances of same MAC seen recently
            if len(recent_devices) > 1:
                return True
            
            # Check for different vendors with same MAC
            vendors = set()
            for device in devices_with_mac:
                vendor = self.get_vendor(device['mac_address'])
                if vendor:
                    vendors.add(vendor)
            
            if len(vendors) > 1:
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error detecting MAC cloning for {mac_address}: {e}")
            return False
    
    def get_device_history(self, mac_address: str, days: int = 7) -> Dict:
        """Get historical information about a device"""
        try:
            history = {
                'mac_address': mac_address,
                'vendor': self.get_vendor(mac_address),
                'is_known': self.is_known_device(mac_address),
                'connection_history': [],
                'alert_history': [],
                'fingerprint': self.device_fingerprints.get(mac_address, {})
            }
            
            # Get device connections
            device_data = self.db.get_device(mac_address)
            if device_data:
                history['connection_history'].append(device_data)
            
            # Get related alerts
            cutoff_date = (datetime.now() - datetime.timedelta(days=days)).isoformat()
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT * FROM alerts 
                    WHERE mac_address = ? AND timestamp > ?
                    ORDER BY timestamp DESC
                """, (mac_address, cutoff_date))
                
                history['alert_history'] = [dict(row) for row in cursor.fetchall()]
            
            return history
            
        except Exception as e:
            self.logger.error(f"Error getting device history for {mac_address}: {e}")
            return {}
    
    def cleanup_old_fingerprints(self, hours: int = 24) -> None:
        """Clean up old device fingerprints from memory"""
        try:
            cutoff_time = datetime.now() - datetime.timedelta(hours=hours)
            
            old_devices = []
            for mac, fingerprint in self.device_fingerprints.items():
                try:
                    first_seen = datetime.fromisoformat(fingerprint['first_seen'])
                    if first_seen < cutoff_time:
                        old_devices.append(mac)
                except:
                    old_devices.append(mac)  # Remove malformed entries
            
            for mac in old_devices:
                del self.device_fingerprints[mac]
            
            if old_devices:
                self.logger.info(f"Cleaned up {len(old_devices)} old fingerprints")
                
        except Exception as e:
            self.logger.error(f"Error cleaning fingerprints: {e}")
    
    def get_statistics(self) -> Dict:
        """Get device tracking statistics"""
        try:
            stats = {
                'known_devices': len(self.known_devices),
                'active_fingerprints': len(self.device_fingerprints),
                'total_devices_seen': 0,
                'devices_today': 0
            }
            
            # Get device counts from database
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("SELECT COUNT(*) as count FROM devices")
                stats['total_devices_seen'] = cursor.fetchone()['count']
                
                today = datetime.now().date().isoformat()
                cursor.execute(
                    "SELECT COUNT(*) as count FROM devices WHERE DATE(last_seen) = ?",
                    (today,)
                )
                stats['devices_today'] = cursor.fetchone()['count']
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting statistics: {e}")
            return {}


# Example usage and testing
if __name__ == "__main__":
    # Mock classes for testing
    class MockConfig:
        def get(self, section, key, fallback=None):
            return fallback
    
    class MockDB:
        def get_all_devices(self):
            return []
        
        def get_device(self, mac):
            return None
        
        def get_connection(self):
            import sqlite3
            return sqlite3.connect(':memory:')
    
    try:
        config = MockConfig()
        db = MockDB()
        tracker = DeviceTracker(config, db)
        
        # Test vendor lookup
        test_mac = "00:22:64:12:34:56"
        vendor = tracker.get_vendor(test_mac)
        print(f"Vendor for {test_mac}: {vendor}")
        
        # Test known device
        tracker.add_known_device(test_mac, "Test Device")
        print(f"Is known: {tracker.is_known_device(test_mac)}")
        
        # Test fingerprint
        from types import SimpleNamespace
        device = SimpleNamespace(
            mac_address=test_mac,
            first_seen=datetime.now(),
            last_seen=datetime.now(),
            ssid="TestNetwork",
            signal_strength=-50,
            packet_count=10,
            auth_attempts=0
        )
        
        fingerprint = tracker.create_device_fingerprint(device)
        print(f"Fingerprint: {fingerprint}")
        
        print("Device tracker tests completed successfully!")
        
    except Exception as e:
        print(f"Test error: {e}")