"""
Wi-Fi Intrusion Detection System (Mini WIDS)
Main WIDS Engine Module

This module contains the core WIDS functionality for monitoring
Wi-Fi networks and detecting intrusions.
"""

import time
import logging
import threading
from typing import Dict, List, Set, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass

from scapy.all import *
from scapy.layers.dot11 import Dot11, Dot11Beacon, Dot11ProbeResp
import psutil

from src.database import WIDSDatabase
from src.notifications import NotificationManager
from src.config_manager import ConfigManager
from src.device_tracker import DeviceTracker
from src.anomaly_detector import AnomalyDetector
from src.logging_utils import setup_logging


@dataclass 
class WirelessDevice:
    """Represents a wireless device detected on the network"""
    mac_address: str
    first_seen: datetime
    last_seen: datetime
    ssid: Optional[str] = None
    vendor: Optional[str] = None
    signal_strength: int = 0
    packet_count: int = 0
    is_associated: bool = False
    auth_attempts: int = 0


class WIDSEngine:
    """Main WIDS Engine for monitoring Wi-Fi networks"""
    
    def __init__(self, config_path: str = "config/config.ini"):
        """Initialize the WIDS engine"""
        self.config = ConfigManager(config_path)
        self.logger = setup_logging(self.config)
        self.db = WIDSDatabase(self.config.get('database', 'db_path'))
        self.notifications = NotificationManager(self.config)
        self.device_tracker = DeviceTracker(self.config, self.db)
        self.anomaly_detector = AnomalyDetector(self.config)
        
        self.devices: Dict[str, WirelessDevice] = {}
        self.known_devices: Set[str] = set()
        self.interface: Optional[str] = None
        self.monitoring = False
        self.monitor_thread: Optional[threading.Thread] = None
        
        self._load_known_devices()
        self._setup_interface()
        
        self.logger.info("WIDS Engine initialized successfully")
    
    def _load_known_devices(self) -> None:
        """Load known devices from configuration"""
        try:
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
    
    def _setup_interface(self) -> None:
        """Setup network interface for monitoring"""
        interface_config = self.config.get('network', 'interface', fallback='')
        
        if interface_config:
            self.interface = interface_config
        else:
            # Auto-detect wireless interface
            interfaces = psutil.net_if_addrs()
            wireless_interfaces = []
            
            for iface_name in interfaces:
                # Look for common wireless interface patterns
                if any(pattern in iface_name.lower() for pattern in ['wlan', 'wifi', 'wireless']):
                    wireless_interfaces.append(iface_name)
            
            if wireless_interfaces:
                self.interface = wireless_interfaces[0]
                self.logger.info(f"Auto-detected wireless interface: {self.interface}")
            else:
                # Fallback to first available interface
                available_interfaces = list(interfaces.keys())
                if available_interfaces:
                    self.interface = available_interfaces[0]
                    self.logger.warning(f"No wireless interface detected, using: {self.interface}")
                else:
                    raise RuntimeError("No network interfaces available")
    
    def start_monitoring(self) -> None:
        """Start Wi-Fi monitoring in a separate thread"""
        if self.monitoring:
            self.logger.warning("WIDS is already monitoring")
            return
        
        self.monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        
        self.logger.info(f"Started Wi-Fi monitoring on interface: {self.interface}")
        self.notifications.send_notification(
            "WIDS Started",
            f"Monitoring interface: {self.interface}"
        )
    
    def stop_monitoring(self) -> None:
        """Stop Wi-Fi monitoring"""
        self.monitoring = False
        
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)
        
        self.logger.info("Stopped Wi-Fi monitoring")
        self.notifications.send_notification("WIDS Stopped", "Monitoring has been stopped")
    
    def _monitor_loop(self) -> None:
        """Main monitoring loop"""
        try:
            self.logger.info("Starting packet capture...")
            
            # Check if packet capture is available
            try:
                # Test packet capture capability
                from scapy.config import conf
                if not conf.use_pcap and not hasattr(conf, 'L3socket'):
                    raise RuntimeError("No packet capture backend available")
                    
            except Exception as e:
                raise RuntimeError(f"Packet capture not available: {e}")
            
            # Try to sniff with 802.11 filter first (for Wi-Fi adapters)
            try:
                self.logger.info("Attempting to sniff Wi-Fi traffic with 802.11 filter...")
                sniff(
                    iface=self.interface,
                    prn=self._process_packet,
                    filter="type mgt",  # Management frames only (802.11 specific)
                    store=0,  # Don't store packets in memory
                    stop_filter=lambda x: not self.monitoring,
                    timeout=1  # Add timeout to allow graceful shutdown
                )
            except Exception as wifi_error:
                # If 802.11 filter fails, try without filter (for Ethernet or other interfaces)
                if "802.11" in str(wifi_error) or "link-layer" in str(wifi_error):
                    self.logger.warning(f"802.11 filter not supported on {self.interface}, trying without filter...")
                    sniff(
                        iface=self.interface,
                        prn=self._process_packet,
                        store=0,  # Don't store packets in memory
                        stop_filter=lambda x: not self.monitoring,
                        timeout=1  # Add timeout to allow graceful shutdown
                    )
                else:
                    raise
            
        except RuntimeError as e:
            if "packet capture" in str(e).lower():
                self.logger.error(f"Packet capture unavailable: {e}")
                error_msg = f"""Packet capture is not available on this system.
                
On Windows, you need to install:
                • Npcap (https://nmap.org/npcap/)
                • WinPcap (legacy option)
                
Alternatively, WIDS can run in simulation mode for testing."""
                
                self.notifications.send_alert(
                    "Packet Capture Error", 
                    "WIDS requires packet capture capabilities. Please install Npcap or WinPcap.",
                    "high"
                )
                print(f"\n❌ {error_msg}")
            else:
                self.logger.error(f"Runtime error: {e}")
                self.notifications.send_alert("WIDS Error", f"Runtime error: {e}")
        
        except Exception as e:
            error_str = str(e).lower()
            if "interface" in error_str or "device" in error_str or "no such device" in error_str:
                self.logger.error(f"Interface error: {e}")
                self.notifications.send_alert(
                    "Network Interface Error", 
                    f"Could not use interface {self.interface}. Check network settings.",
                    "high"
                )
            else:
                self.logger.error(f"Error in monitoring loop: {e}")
                self.notifications.send_alert("WIDS Error", f"Monitoring error: {e}")
        finally:
            self.monitoring = False
    
    def _process_packet(self, packet) -> None:
        """Process captured Wi-Fi packets"""
        try:
            if not packet.haslayer(Dot11):
                return
            
            dot11 = packet[Dot11]
            
            # Extract MAC addresses
            src_mac = dot11.addr2
            dst_mac = dot11.addr1
            bssid = dot11.addr3
            
            if src_mac:
                device = self._update_device_info(src_mac, packet)
                self._check_for_threats(device, packet)
        
        except Exception as e:
            self.logger.debug(f"Error processing packet: {e}")
    
    def _update_device_info(self, mac_address: str, packet) -> WirelessDevice:
        """Update device information from packet"""
        mac_address = mac_address.lower()
        current_time = datetime.now()
        
        if mac_address not in self.devices:
            # New device detected
            device = WirelessDevice(
                mac_address=mac_address,
                first_seen=current_time,
                last_seen=current_time,
                packet_count=1
            )
            self.devices[mac_address] = device
            
            # Log new device
            self.logger.info(f"New device detected: {mac_address}")
            
            # Check if unknown device
            if mac_address not in self.known_devices:
                self._handle_unknown_device(device)
        
        else:
            # Update existing device
            device = self.devices[mac_address]
            device.last_seen = current_time
            device.packet_count += 1
        
        # Update device info from packet
        if packet.haslayer(Dot11Beacon) or packet.haslayer(Dot11ProbeResp):
            try:
                if hasattr(packet, 'info') and packet.info:
                    device.ssid = packet.info.decode('utf-8', errors='ignore')
            except:
                pass
        
        # Update signal strength if available
        if hasattr(packet, 'dBm_AntSignal'):
            device.signal_strength = packet.dBm_AntSignal
        
        # Save to database
        self.db.update_device(device)
        
        return device
    
    def _check_for_threats(self, device: WirelessDevice, packet) -> None:
        """Check for various threats and anomalies"""
        # MAC spoofing detection
        if self.config.getboolean('detection', 'detect_mac_spoofing'):
            if self.anomaly_detector.detect_mac_spoofing(device, packet):
                self._handle_mac_spoofing(device)
        
        # Traffic spike detection
        if self.config.getboolean('detection', 'detect_traffic_spikes'):
            if self.anomaly_detector.detect_traffic_spike(device):
                self._handle_traffic_spike(device)
    
    def _handle_unknown_device(self, device: WirelessDevice) -> None:
        """Handle detection of unknown device"""
        if not self.config.getboolean('detection', 'detect_unknown_devices'):
            return
        
        vendor = self.device_tracker.get_vendor(device.mac_address)
        device.vendor = vendor
        
        alert_msg = f"Unknown device connected: {device.mac_address}"
        if vendor:
            alert_msg += f" ({vendor})"
        
        self.logger.warning(alert_msg)
        self.notifications.send_alert("Unknown Device Detected", alert_msg)
        
        # Log to database
        self.db.log_alert("unknown_device", alert_msg, device.mac_address)
    
    def _handle_mac_spoofing(self, device: WirelessDevice) -> None:
        """Handle MAC spoofing detection"""
        alert_msg = f"Possible MAC spoofing detected: {device.mac_address}"
        
        self.logger.warning(alert_msg)
        self.notifications.send_alert("MAC Spoofing Detected", alert_msg)
        
        # Log to database
        self.db.log_alert("mac_spoofing", alert_msg, device.mac_address)
    
    def _handle_traffic_spike(self, device: WirelessDevice) -> None:
        """Handle traffic spike detection"""
        alert_msg = f"Traffic spike detected from: {device.mac_address}"
        
        self.logger.warning(alert_msg)
        self.notifications.send_alert("Traffic Spike Detected", alert_msg)
        
        # Log to database
        self.db.log_alert("traffic_spike", alert_msg, device.mac_address)
    
    def get_device_summary(self) -> Dict:
        """Get summary of detected devices"""
        total_devices = len(self.devices)
        known_devices = len([d for d in self.devices.values() 
                           if d.mac_address in self.known_devices])
        unknown_devices = total_devices - known_devices
        
        return {
            'total_devices': total_devices,
            'known_devices': known_devices,
            'unknown_devices': unknown_devices,
            'monitoring': self.monitoring,
            'interface': self.interface
        }
    
    def get_recent_alerts(self, hours: int = 24) -> List[Dict]:
        """Get recent alerts from database"""
        return self.db.get_recent_alerts(hours)
    
    def cleanup(self) -> None:
        """Cleanup resources"""
        self.stop_monitoring()
        if self.db:
            self.db.close()
        self.logger.info("WIDS Engine cleanup completed")


if __name__ == "__main__":
    # Basic test/demo
    try:
        wids = WIDSEngine()
        print("WIDS Engine initialized successfully")
        print("Starting monitoring... Press Ctrl+C to stop")
        
        wids.start_monitoring()
        
        while wids.monitoring:
            time.sleep(5)
            summary = wids.get_device_summary()
            print(f"Devices: {summary['total_devices']} "
                  f"(Known: {summary['known_devices']}, "
                  f"Unknown: {summary['unknown_devices']})")
    
    except KeyboardInterrupt:
        print("\nShutting down...")
    
    except Exception as e:
        print(f"Error: {e}")
    
    finally:
        if 'wids' in locals():
            wids.cleanup()