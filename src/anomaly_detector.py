"""
Anomaly Detection module for WIDS
Implements various algorithms to detect suspicious activities
"""

import time
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict, deque
from dataclasses import dataclass
import statistics


@dataclass
class TrafficStats:
    """Traffic statistics for a device"""
    packets_per_second: float
    bytes_per_second: float
    timestamp: datetime
    packet_types: Dict[str, int]


class AnomalyDetector:
    """Detects various network anomalies and suspicious behaviors"""
    
    def __init__(self, config):
        """Initialize anomaly detector"""
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Traffic monitoring
        self.traffic_window = config.getint('network', 'traffic_window', fallback=300)  # 5 minutes
        self.traffic_data: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        
        # MAC spoofing detection
        self.mac_fingerprints: Dict[str, Dict] = {}
        self.vendor_patterns: Dict[str, set] = defaultdict(set)
        
        # Thresholds
        self.traffic_spike_threshold = config.getint('detection', 'traffic_spike_threshold', fallback=100)
        self.mac_spoofing_min_packets = config.getint('detection', 'mac_spoofing_min_packets', fallback=50)
        
        # Baseline learning
        self.baseline_learning_period = 3600  # 1 hour to establish baseline
        self.device_baselines: Dict[str, Dict] = {}
        
        self.logger.info("Anomaly detector initialized")
    
    def detect_traffic_spike(self, device) -> bool:
        """Detect unusual traffic spikes from a device"""
        try:
            mac = device.mac_address
            current_time = datetime.now()
            
            # Add current activity to traffic data
            self.traffic_data[mac].append({
                'timestamp': current_time,
                'packet_count': device.packet_count,
                'signal_strength': device.signal_strength
            })
            
            # Need at least 2 data points
            if len(self.traffic_data[mac]) < 2:
                return False
            
            # Calculate packets per minute over last window
            window_start = current_time - timedelta(seconds=60)  # 1 minute window
            recent_data = [d for d in self.traffic_data[mac] 
                          if d['timestamp'] >= window_start]
            
            if len(recent_data) < 2:
                return False
            
            # Calculate packet rate
            packets_in_window = sum(d['packet_count'] for d in recent_data)
            packets_per_minute = packets_in_window / len(recent_data)
            
            # Check against threshold
            if packets_per_minute > self.traffic_spike_threshold:
                self.logger.warning(f"Traffic spike detected for {mac}: {packets_per_minute:.1f} pps")
                return True
            
            # Check against device baseline
            baseline = self.device_baselines.get(mac)
            if baseline and 'avg_packets_per_minute' in baseline:
                avg_baseline = baseline['avg_packets_per_minute']
                std_baseline = baseline.get('std_packets_per_minute', avg_baseline * 0.1)
                
                # Spike if current rate is > 3 standard deviations above baseline
                threshold = avg_baseline + (3 * std_baseline)
                if packets_per_minute > threshold and packets_per_minute > 10:
                    self.logger.warning(f"Baseline spike detected for {mac}: {packets_per_minute:.1f} > {threshold:.1f}")
                    return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error in traffic spike detection: {e}")
            return False
    
    def detect_mac_spoofing(self, device, packet) -> bool:
        """Detect potential MAC address spoofing"""
        try:
            mac = device.mac_address
            
            # Skip if not enough packets for analysis
            if device.packet_count < self.mac_spoofing_min_packets:
                return False
            
            # Create or update MAC fingerprint
            if mac not in self.mac_fingerprints:
                self.mac_fingerprints[mac] = {
                    'signal_strengths': [],
                    'timing_intervals': [],
                    'packet_types': defaultdict(int),
                    'first_seen': device.first_seen,
                    'vendor': None
                }
            
            fingerprint = self.mac_fingerprints[mac]
            
            # Update fingerprint with new data
            if device.signal_strength != 0:
                fingerprint['signal_strengths'].append(device.signal_strength)
                
                # Keep only recent signal strengths
                if len(fingerprint['signal_strengths']) > 50:
                    fingerprint['signal_strengths'] = fingerprint['signal_strengths'][-50:]
            
            # Analyze packet timing if available
            current_time = time.time()
            if hasattr(fingerprint, 'last_packet_time'):
                interval = current_time - fingerprint['last_packet_time']
                fingerprint['timing_intervals'].append(interval)
                
                if len(fingerprint['timing_intervals']) > 100:
                    fingerprint['timing_intervals'] = fingerprint['timing_intervals'][-100:]
            
            fingerprint['last_packet_time'] = current_time
            
            # Check for spoofing indicators
            return self._analyze_mac_fingerprint(mac, fingerprint, device)
            
        except Exception as e:
            self.logger.error(f"Error in MAC spoofing detection: {e}")
            return False
    
    def _analyze_mac_fingerprint(self, mac: str, fingerprint: Dict, device) -> bool:
        """Analyze MAC fingerprint for spoofing indicators"""
        try:
            spoofing_indicators = 0
            
            # 1. Signal strength variance analysis
            if len(fingerprint['signal_strengths']) >= 10:
                signal_std = statistics.stdev(fingerprint['signal_strengths'])
                signal_mean = statistics.mean(fingerprint['signal_strengths'])
                
                # High variance in signal strength suggests movement or spoofing
                if signal_std > 20:  # More than 20 dBm standard deviation
                    spoofing_indicators += 1
                    self.logger.debug(f"High signal variance for {mac}: {signal_std:.1f}")
                
                # Sudden signal strength changes
                recent_signals = fingerprint['signal_strengths'][-5:]
                if len(recent_signals) >= 5:
                    recent_mean = statistics.mean(recent_signals)
                    if abs(recent_mean - signal_mean) > 30:
                        spoofing_indicators += 1
                        self.logger.debug(f"Sudden signal change for {mac}: {recent_mean:.1f} vs {signal_mean:.1f}")
            
            # 2. Timing pattern analysis
            if len(fingerprint['timing_intervals']) >= 20:
                timing_std = statistics.stdev(fingerprint['timing_intervals'])
                timing_mean = statistics.mean(fingerprint['timing_intervals'])
                
                # Very regular timing might indicate spoofing tool
                if timing_std < 0.001 and timing_mean < 1.0:  # Too regular
                    spoofing_indicators += 1
                    self.logger.debug(f"Too regular timing for {mac}: {timing_std:.6f}")
                
                # Very irregular timing might also be suspicious
                elif timing_std > timing_mean * 2:
                    spoofing_indicators += 1
                    self.logger.debug(f"Irregular timing for {mac}: {timing_std:.3f}")
            
            # 3. Vendor consistency check
            from .device_tracker import DeviceTracker
            # This would normally be injected, but for simplicity we'll do a basic check
            if self._check_vendor_inconsistency(mac, device):
                spoofing_indicators += 1
            
            # 4. Multiple devices with same MAC in short time
            if self._check_concurrent_usage(mac):
                spoofing_indicators += 2  # High weight for this indicator
            
            # Threshold for spoofing detection
            spoofing_threshold = 2
            if spoofing_indicators >= spoofing_threshold:
                self.logger.warning(f"Possible MAC spoofing detected for {mac} (indicators: {spoofing_indicators})")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error analyzing MAC fingerprint: {e}")
            return False
    
    def _check_vendor_inconsistency(self, mac: str, device) -> bool:
        """Check for vendor inconsistencies that might indicate spoofing"""
        try:
            # Extract OUI from MAC
            oui = mac[:8].upper()
            
            # Check if we've seen this OUI with different behaviors
            if oui in self.vendor_patterns:
                current_behavior = {
                    'ssid': device.ssid,
                    'signal_range': self._get_signal_range(device.signal_strength)
                }
                
                # If this OUI has shown very different behaviors, it might be spoofed
                for past_behavior in self.vendor_patterns[oui]:
                    if (past_behavior['ssid'] != current_behavior['ssid'] and
                        abs(past_behavior['signal_range'] - current_behavior['signal_range']) > 2):
                        return True
            else:
                self.vendor_patterns[oui] = set()
            
            # Store current behavior
            current_behavior = {
                'ssid': device.ssid or 'None',
                'signal_range': self._get_signal_range(device.signal_strength)
            }
            self.vendor_patterns[oui].add(str(current_behavior))  # Convert to string for set storage
            
            return False
            
        except Exception as e:
            self.logger.debug(f"Error checking vendor consistency: {e}")
            return False
    
    def _get_signal_range(self, signal_strength: int) -> int:
        """Get signal strength range (bucketed)"""
        if signal_strength >= -30:
            return 0  # Very strong
        elif signal_strength >= -50:
            return 1  # Strong  
        elif signal_strength >= -70:
            return 2  # Medium
        else:
            return 3  # Weak
    
    def _check_concurrent_usage(self, mac: str) -> bool:
        """Check if MAC address is being used by multiple devices concurrently"""
        try:
            # This would typically check database for recent activities
            # For now, we'll use a simple time-based check
            fingerprint = self.mac_fingerprints.get(mac)
            if not fingerprint:
                return False
            
            # Check if we've seen dramatically different signal strengths recently
            recent_signals = fingerprint['signal_strengths'][-10:]
            if len(recent_signals) >= 5:
                signal_range = max(recent_signals) - min(recent_signals)
                if signal_range > 50:  # More than 50 dBm range suggests multiple locations
                    return True
            
            return False
            
        except Exception as e:
            self.logger.debug(f"Error checking concurrent usage: {e}")
            return False
    
    def detect_probe_flooding(self, device) -> bool:
        """Detect probe request flooding attacks"""
        try:
            mac = device.mac_address
            
            # Count probe requests in recent time window
            current_time = datetime.now()
            window_start = current_time - timedelta(seconds=60)
            
            if mac not in self.traffic_data:
                return False
            
            recent_probes = [d for d in self.traffic_data[mac] 
                           if d['timestamp'] >= window_start]
            
            # Threshold for probe flooding (e.g., > 50 probes per minute)
            if len(recent_probes) > 50:
                self.logger.warning(f"Probe flooding detected from {mac}: {len(recent_probes)} probes/min")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error detecting probe flooding: {e}")
            return False
    
    def detect_deauth_attack(self, packet_info: Dict) -> bool:
        """Detect deauthentication attacks"""
        try:
            if packet_info.get('type') != 'deauth':
                return False
            
            src_mac = packet_info.get('src_mac')
            if not src_mac:
                return False
            
            # Track deauth packets per source
            current_time = datetime.now()
            
            if not hasattr(self, 'deauth_tracker'):
                self.deauth_tracker = defaultdict(list)
            
            # Add current deauth
            self.deauth_tracker[src_mac].append(current_time)
            
            # Clean old entries (older than 1 minute)
            window_start = current_time - timedelta(seconds=60)
            self.deauth_tracker[src_mac] = [
                t for t in self.deauth_tracker[src_mac] if t >= window_start
            ]
            
            # Check for attack threshold (>10 deauth frames per minute)
            if len(self.deauth_tracker[src_mac]) > 10:
                self.logger.warning(f"Deauth attack detected from {src_mac}: {len(self.deauth_tracker[src_mac])} frames/min")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error detecting deauth attack: {e}")
            return False
    
    def update_device_baseline(self, device) -> None:
        """Update baseline behavior for a device"""
        try:
            mac = device.mac_address
            
            if mac not in self.device_baselines:
                self.device_baselines[mac] = {
                    'packet_counts': [],
                    'signal_strengths': [],
                    'first_seen': device.first_seen
                }
            
            baseline = self.device_baselines[mac]
            
            # Only update baseline during learning period
            learning_end = baseline['first_seen'] + timedelta(seconds=self.baseline_learning_period)
            if datetime.now() < learning_end:
                baseline['packet_counts'].append(device.packet_count)
                if device.signal_strength != 0:
                    baseline['signal_strengths'].append(device.signal_strength)
            
            # Calculate baseline statistics when learning period ends
            elif 'avg_packets_per_minute' not in baseline and baseline['packet_counts']:
                baseline['avg_packets_per_minute'] = statistics.mean(baseline['packet_counts'])
                if len(baseline['packet_counts']) > 1:
                    baseline['std_packets_per_minute'] = statistics.stdev(baseline['packet_counts'])
                else:
                    baseline['std_packets_per_minute'] = baseline['avg_packets_per_minute'] * 0.1
                
                if baseline['signal_strengths']:
                    baseline['avg_signal_strength'] = statistics.mean(baseline['signal_strengths'])
                    if len(baseline['signal_strengths']) > 1:
                        baseline['std_signal_strength'] = statistics.stdev(baseline['signal_strengths'])
                
                self.logger.info(f"Baseline established for {mac}")
            
        except Exception as e:
            self.logger.error(f"Error updating baseline: {e}")
    
    def detect_rogue_ap(self, ssid: str, bssid: str, security: str = None) -> bool:
        """Detect rogue access points"""
        try:
            # This would typically check against known legitimate APs
            # For demonstration, we'll use simple heuristics
            
            suspicious_names = [
                'free wifi', 'open wifi', 'guest', 'public', 
                'linksys', 'netgear', 'dlink', 'admin'
            ]
            
            # Check for suspicious SSID names
            ssid_lower = ssid.lower()
            if any(name in ssid_lower for name in suspicious_names):
                # Additional checks could include:
                # - Signal strength (very strong suggests nearby rogue AP)
                # - Security type (open networks in secured areas)
                # - BSSID patterns (known rogue AP vendors)
                
                self.logger.warning(f"Potential rogue AP detected: SSID='{ssid}', BSSID='{bssid}'")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error detecting rogue AP: {e}")
            return False
    
    def get_detection_statistics(self) -> Dict:
        """Get anomaly detection statistics"""
        try:
            stats = {
                'devices_monitored': len(self.traffic_data),
                'mac_fingerprints': len(self.mac_fingerprints),
                'baselines_established': len([b for b in self.device_baselines.values() 
                                            if 'avg_packets_per_minute' in b]),
                'vendor_patterns': len(self.vendor_patterns)
            }
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting detection statistics: {e}")
            return {}
    
    def cleanup_old_data(self, hours: int = 24) -> None:
        """Clean up old detection data"""
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            
            # Clean traffic data
            for mac in list(self.traffic_data.keys()):
                self.traffic_data[mac] = deque(
                    [d for d in self.traffic_data[mac] if d['timestamp'] >= cutoff_time],
                    maxlen=100
                )
                
                if not self.traffic_data[mac]:
                    del self.traffic_data[mac]
            
            # Clean old fingerprints
            for mac in list(self.mac_fingerprints.keys()):
                fingerprint = self.mac_fingerprints[mac]
                if fingerprint['first_seen'] < cutoff_time:
                    del self.mac_fingerprints[mac]
            
            # Clean deauth tracker if it exists
            if hasattr(self, 'deauth_tracker'):
                for mac in list(self.deauth_tracker.keys()):
                    self.deauth_tracker[mac] = [
                        t for t in self.deauth_tracker[mac] if t >= cutoff_time
                    ]
                    
                    if not self.deauth_tracker[mac]:
                        del self.deauth_tracker[mac]
            
            self.logger.info("Cleaned up old detection data")
            
        except Exception as e:
            self.logger.error(f"Error cleaning detection data: {e}")


# Example usage and testing
if __name__ == "__main__":
    from types import SimpleNamespace
    import time
    
    # Mock config
    class MockConfig:
        def getint(self, section, key, fallback=None):
            defaults = {
                ('network', 'traffic_window'): 300,
                ('detection', 'traffic_spike_threshold'): 100,
                ('detection', 'mac_spoofing_min_packets'): 50
            }
            return defaults.get((section, key), fallback)
    
    try:
        config = MockConfig()
        detector = AnomalyDetector(config)
        
        # Create test device
        device = SimpleNamespace(
            mac_address="aa:bb:cc:dd:ee:ff",
            first_seen=datetime.now(),
            last_seen=datetime.now(),
            packet_count=150,  # High packet count
            signal_strength=-45,
            ssid="TestNetwork"
        )
        
        print("Testing anomaly detection...")
        
        # Test traffic spike detection
        spike_detected = detector.detect_traffic_spike(device)
        print(f"Traffic spike detected: {spike_detected}")
        
        # Test MAC spoofing detection
        packet_info = {'src_mac': device.mac_address, 'type': 'data'}
        spoofing_detected = detector.detect_mac_spoofing(device, packet_info)
        print(f"MAC spoofing detected: {spoofing_detected}")
        
        # Update baseline
        detector.update_device_baseline(device)
        
        # Test rogue AP detection
        rogue_detected = detector.detect_rogue_ap("Free WiFi", "00:11:22:33:44:55")
        print(f"Rogue AP detected: {rogue_detected}")
        
        # Get statistics
        stats = detector.get_detection_statistics()
        print(f"Detection statistics: {stats}")
        
        print("Anomaly detection tests completed!")
        
    except Exception as e:
        print(f"Test error: {e}")