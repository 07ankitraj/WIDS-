"""
Notification module for WIDS
Handles desktop notifications, alerts, and sound notifications
"""

import logging
import threading
import time
from typing import Optional, Dict, Any
from datetime import datetime

try:
    from plyer import notification
    PLYER_AVAILABLE = True
except ImportError:
    PLYER_AVAILABLE = False
    logging.warning("plyer not available - desktop notifications disabled")

try:
    import winsound
    WINSOUND_AVAILABLE = True
except ImportError:
    WINSOUND_AVAILABLE = False


class NotificationManager:
    """Manages desktop notifications and alerts for WIDS"""
    
    def __init__(self, config):
        """Initialize notification manager"""
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Configuration
        self.desktop_notifications = config.getboolean('notifications', 'desktop_notifications', fallback=True)
        self.sound_alerts = config.getboolean('notifications', 'sound_alerts', fallback=False)
        self.notification_timeout = config.getint('notifications', 'notification_timeout', fallback=10)
        
        # Rate limiting to prevent notification spam
        self.last_notification_time: Dict[str, datetime] = {}
        self.min_interval_seconds = 30  # Minimum time between same type of notifications
        
        # Notification queue for non-blocking delivery
        self.notification_queue = []
        self.queue_lock = threading.Lock()
        self.notification_thread = None
        self.running = True
        
        self._start_notification_worker()
        
        self.logger.info("Notification manager initialized")
        
        if not PLYER_AVAILABLE:
            self.logger.warning("Desktop notifications unavailable - install plyer package")
        if not WINSOUND_AVAILABLE:
            self.logger.warning("Sound alerts unavailable on this platform")
    
    def _start_notification_worker(self):
        """Start background worker thread for notifications"""
        self.notification_thread = threading.Thread(
            target=self._notification_worker, 
            daemon=True
        )
        self.notification_thread.start()
    
    def _notification_worker(self):
        """Background worker to process notification queue"""
        while self.running:
            try:
                with self.queue_lock:
                    if self.notification_queue:
                        notification_data = self.notification_queue.pop(0)
                    else:
                        notification_data = None
                
                if notification_data:
                    self._send_notification_now(**notification_data)
                else:
                    time.sleep(0.5)  # Short sleep when queue is empty
                    
            except Exception as e:
                self.logger.error(f"Error in notification worker: {e}")
                time.sleep(1)
    
    def send_notification(self, title: str, message: str, 
                         notification_type: str = "info", 
                         priority: str = "normal") -> None:
        """
        Send a desktop notification (queued, non-blocking)
        
        Args:
            title: Notification title
            message: Notification message
            notification_type: Type of notification (info, warning, error)
            priority: Priority level (low, normal, high)
        """
        if not self.desktop_notifications:
            return
        
        # Check rate limiting
        if self._is_rate_limited(notification_type):
            self.logger.debug(f"Rate limited notification: {notification_type}")
            return
        
        notification_data = {
            'title': title,
            'message': message,
            'notification_type': notification_type,
            'priority': priority
        }
        
        with self.queue_lock:
            # Handle priority - high priority notifications go to front
            if priority == "high":
                self.notification_queue.insert(0, notification_data)
            else:
                self.notification_queue.append(notification_data)
    
    def send_alert(self, title: str, message: str, 
                   severity: str = "medium", 
                   play_sound: bool = None) -> None:
        """
        Send a security alert notification
        
        Args:
            title: Alert title
            message: Alert message  
            severity: Alert severity (low, medium, high, critical)
            play_sound: Override sound setting for this alert
        """
        # Map severity to notification priority and type
        severity_map = {
            'low': {'priority': 'normal', 'type': 'warning'},
            'medium': {'priority': 'normal', 'type': 'warning'},
            'high': {'priority': 'high', 'type': 'error'},
            'critical': {'priority': 'high', 'type': 'error'}
        }
        
        mapping = severity_map.get(severity, severity_map['medium'])
        
        # Send notification
        self.send_notification(
            title=f"🚨 {title}",
            message=message,
            notification_type=mapping['type'],
            priority=mapping['priority']
        )
        
        # Play sound for high severity alerts or if explicitly requested
        should_play_sound = (
            play_sound or 
            (self.sound_alerts and severity in ['high', 'critical'])
        )
        
        if should_play_sound:
            self._play_alert_sound(severity)
        
        # Log alert
        self.logger.warning(f"ALERT [{severity.upper()}]: {title} - {message}")
    
    def _send_notification_now(self, title: str, message: str, 
                              notification_type: str = "info", 
                              priority: str = "normal") -> None:
        """Send notification immediately (called by worker thread)"""
        try:
            if not PLYER_AVAILABLE:
                # Fallback to console output
                self._console_notification(title, message, notification_type)
                return
            
            # Choose icon based on notification type
            app_icon = self._get_notification_icon(notification_type)
            
            # Send desktop notification
            notification.notify(
                title=title,
                message=message,
                app_name="WIDS",
                app_icon=app_icon,
                timeout=self.notification_timeout,
                ticker="WIDS Alert" if notification_type in ['warning', 'error'] else "WIDS"
            )
            
            self.logger.info(f"Notification sent: {title}")
            
        except Exception as e:
            self.logger.error(f"Failed to send notification: {e}")
            # Fallback to console
            self._console_notification(title, message, notification_type)
    
    def _console_notification(self, title: str, message: str, 
                            notification_type: str) -> None:
        """Fallback console notification when desktop notifications fail"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        type_icon = {
            'info': 'ℹ️',
            'warning': '⚠️', 
            'error': '❌'
        }.get(notification_type, 'ℹ️')
        
        print(f"\n{type_icon} [{timestamp}] {title}")
        print(f"   {message}")
        print("-" * 50)
    
    def _get_notification_icon(self, notification_type: str) -> Optional[str]:
        """Get appropriate icon path for notification type"""
        # You can add custom icon paths here
        icon_map = {
            'info': None,  # Default system icon
            'warning': None,
            'error': None
        }
        return icon_map.get(notification_type)
    
    def _play_alert_sound(self, severity: str) -> None:
        """Play alert sound based on severity"""
        if not WINSOUND_AVAILABLE:
            return
        
        try:
            # Map severity to system sounds
            sound_map = {
                'low': winsound.MB_OK,
                'medium': winsound.MB_ICONEXCLAMATION,
                'high': winsound.MB_ICONHAND,
                'critical': winsound.MB_ICONHAND
            }
            
            sound_type = sound_map.get(severity, winsound.MB_ICONEXCLAMATION)
            
            # Play sound in separate thread to avoid blocking
            threading.Thread(
                target=lambda: winsound.MessageBeep(sound_type),
                daemon=True
            ).start()
            
            self.logger.debug(f"Played alert sound for severity: {severity}")
            
        except Exception as e:
            self.logger.error(f"Failed to play alert sound: {e}")
    
    def _is_rate_limited(self, notification_type: str) -> bool:
        """Check if notification type is rate limited"""
        current_time = datetime.now()
        last_time = self.last_notification_time.get(notification_type)
        
        if last_time is None:
            self.last_notification_time[notification_type] = current_time
            return False
        
        time_diff = (current_time - last_time).total_seconds()
        
        if time_diff < self.min_interval_seconds:
            return True
        
        self.last_notification_time[notification_type] = current_time
        return False
    
    def send_startup_notification(self) -> None:
        """Send notification when WIDS starts"""
        self.send_notification(
            "WIDS Started",
            "Wi-Fi Intrusion Detection System is now monitoring your network",
            notification_type="info",
            priority="normal"
        )
    
    def send_shutdown_notification(self) -> None:
        """Send notification when WIDS stops"""
        self.send_notification(
            "WIDS Stopped", 
            "Wi-Fi monitoring has been stopped",
            notification_type="info",
            priority="normal"
        )
    
    def send_device_notification(self, device_mac: str, device_vendor: str = None,
                               is_new: bool = True) -> None:
        """Send notification for device events"""
        if is_new:
            vendor_info = f" ({device_vendor})" if device_vendor else ""
            message = f"New device detected: {device_mac}{vendor_info}"
            
            self.send_alert(
                "Unknown Device",
                message,
                severity="medium"
            )
        else:
            message = f"Known device reconnected: {device_mac}"
            self.send_notification(
                "Device Reconnected",
                message,
                notification_type="info"
            )
    
    def send_threat_notification(self, threat_type: str, details: str,
                               device_mac: str = None) -> None:
        """Send notification for security threats"""
        threat_severity_map = {
            'mac_spoofing': 'high',
            'traffic_spike': 'medium',
            'unknown_device': 'medium',
            'suspicious_activity': 'medium',
            'unauthorized_access': 'high'
        }
        
        severity = threat_severity_map.get(threat_type, 'medium')
        
        title_map = {
            'mac_spoofing': 'MAC Spoofing Detected',
            'traffic_spike': 'Traffic Spike Detected', 
            'unknown_device': 'Unknown Device Connected',
            'suspicious_activity': 'Suspicious Activity',
            'unauthorized_access': 'Unauthorized Access Attempt'
        }
        
        title = title_map.get(threat_type, 'Security Alert')
        
        if device_mac:
            details = f"Device: {device_mac}\n{details}"
        
        self.send_alert(title, details, severity)
    
    def test_notifications(self) -> None:
        """Test notification system"""
        self.logger.info("Testing notification system...")
        
        # Test basic notification
        self.send_notification(
            "WIDS Test",
            "This is a test notification to verify the system is working",
            notification_type="info"
        )
        
        # Test alert notification
        self.send_alert(
            "Test Alert",
            "This is a test security alert",
            severity="medium"
        )
        
        self.logger.info("Notification tests completed")
    
    def get_queue_status(self) -> Dict[str, Any]:
        """Get notification queue status"""
        with self.queue_lock:
            return {
                'queue_length': len(self.notification_queue),
                'worker_running': self.running and self.notification_thread.is_alive(),
                'desktop_enabled': self.desktop_notifications,
                'sound_enabled': self.sound_alerts,
                'plyer_available': PLYER_AVAILABLE
            }
    
    def clear_rate_limits(self) -> None:
        """Clear all rate limiting (for testing)"""
        self.last_notification_time.clear()
        self.logger.info("Rate limits cleared")
    
    def shutdown(self) -> None:
        """Shutdown notification manager"""
        self.running = False
        
        if self.notification_thread and self.notification_thread.is_alive():
            self.notification_thread.join(timeout=2)
        
        self.logger.info("Notification manager shutdown")


# Example usage and testing
if __name__ == "__main__":
    import tempfile
    from types import SimpleNamespace
    
    # Mock config for testing
    class MockConfig:
        def getboolean(self, section, key, fallback=None):
            return True  # Enable all notifications for testing
        
        def getint(self, section, key, fallback=None):
            return 5  # 5 second timeout
    
    config = MockConfig()
    
    try:
        print("Testing notification system...")
        
        # Create notification manager
        notifier = NotificationManager(config)
        
        # Test basic notification
        notifier.send_notification("Test", "Basic notification test")
        
        # Test alert
        notifier.send_alert("Security Alert", "Test security alert", severity="high")
        
        # Test device notification
        notifier.send_device_notification("aa:bb:cc:dd:ee:ff", "Test Vendor", is_new=True)
        
        # Test threat notification
        notifier.send_threat_notification("mac_spoofing", "Suspicious MAC behavior detected")
        
        # Wait for notifications to be processed
        time.sleep(2)
        
        # Check status
        status = notifier.get_queue_status()
        print(f"Queue status: {status}")
        
        print("Test completed - check for desktop notifications")
        
    except Exception as e:
        print(f"Test error: {e}")
    
    finally:
        if 'notifier' in locals():
            notifier.shutdown()