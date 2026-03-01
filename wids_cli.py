"""
Main WIDS CLI Interface
Command-line interface for managing and controlling the WIDS system
"""

import argparse
import sys
import os
import signal
import time
from datetime import datetime, timedelta
from pathlib import Path

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.wids_engine import WIDSEngine
from src.config_manager import ConfigManager
from src.database import WIDSDatabase
from src.logging_utils import WIDSLogger


class WIDSCLI:
    """Command-line interface for WIDS"""
    
    def __init__(self):
        """Initialize CLI"""
        self.wids = None
        self.config = None
        self.logger = None
        self.running = False
    
    def setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(signum, frame):
            print(f"\n\nReceived signal {signum}, shutting down gracefully...")
            self.stop()
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    def start(self, config_path: str = "config/config.ini", simulate: bool = False):
        """Start WIDS monitoring"""
        try:
            print("🛡️  Wi-Fi Intrusion Detection System (WIDS)")
            if simulate:
                print("🧪 Running in SIMULATION MODE")
            print("=" * 50)
            
            # Initialize components
            self.config = ConfigManager(config_path)
            self.logger = WIDSLogger(self.config, "wids_cli")
            self.wids = WIDSEngine(config_path)
            
            # Validate configuration
            issues = self.config.validate_config()
            if issues:
                print("⚠️  Configuration issues detected:")
                for issue in issues:
                    print(f"   - {issue}")
                
                response = input("\nContinue anyway? (y/N): ")
                if response.lower() != 'y':
                    print("Exiting...")
                    return
            
            # Setup signal handlers
            self.setup_signal_handlers()
            
            # Display configuration summary
            self._display_startup_info()
            
            if simulate:
                print("🧪 Starting simulation mode...")
                self.running = True
                self._run_simulation()
            else:
                # Start monitoring
                print("🔍 Starting network monitoring...")
                self.wids.start_monitoring()
                self.running = True
                
                print("✅ WIDS is now active!")
                print("Press Ctrl+C to stop monitoring\n")
                
                # Main monitoring loop
                self._monitoring_loop()
            
        except FileNotFoundError as e:
            print(f"❌ Configuration file not found: {e}")
            print("Please create config/config.ini or specify a valid config file")
            
        except PermissionError:
            print("❌ Permission denied - WIDS requires administrator/root privileges for packet capture")
            print("Please run with sudo/administrator privileges")
            print("\nAlternatively, try simulation mode: python wids_cli.py start --simulate")
            
        except Exception as e:
            print(f"❌ Error starting WIDS: {e}")
            if "packet capture" in str(e).lower() or "winpcap" in str(e).lower():
                print("\n💡 Suggestion: Try simulation mode for testing: python wids_cli.py start --simulate")
            self.logger.error(f"Startup error: {e}")
    
    def stop(self):
        """Stop WIDS monitoring"""
        self.running = False
        if self.wids:
            print("🔄 Stopping monitoring...")
            self.wids.stop_monitoring()
            self.wids.cleanup()
            print("✅ WIDS stopped successfully")
    
    def _display_startup_info(self):
        """Display startup information"""
        print("📋 Configuration Summary:")
        
        interface = self.config.get('network', 'interface', 'auto-detect')
        print(f"   • Network Interface: {interface}")
        
        scan_interval = self.config.get('network', 'scan_interval')
        print(f"   • Scan Interval: {scan_interval}s")
        
        # Detection settings
        detections = []
        if self.config.getboolean('detection', 'detect_unknown_devices'):
            detections.append("Unknown Devices")
        if self.config.getboolean('detection', 'detect_mac_spoofing'):
            detections.append("MAC Spoofing")
        if self.config.getboolean('detection', 'detect_traffic_spikes'):
            detections.append("Traffic Spikes")
        
        print(f"   • Detection Types: {', '.join(detections)}")
        
        # Notifications
        notifications = []
        if self.config.getboolean('notifications', 'desktop_notifications'):
            notifications.append("Desktop")
        if self.config.getboolean('notifications', 'sound_alerts'):
            notifications.append("Sound")
        
        print(f"   • Notifications: {', '.join(notifications) if notifications else 'None'}")
        print()
    
    def _monitoring_loop(self):
        """Main monitoring display loop"""
        last_status_time = 0
        status_interval = 30  # Show status every 30 seconds
        
        while self.running and self.wids.monitoring:
            try:
                current_time = time.time()
                
                # Show status periodically
                if current_time - last_status_time >= status_interval:
                    self._show_status()
                    last_status_time = current_time
                
                time.sleep(1)
                
            except KeyboardInterrupt:
                break
            
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                time.sleep(5)
    
    def _show_status(self):
        """Show current monitoring status"""
        try:
            summary = self.wids.get_device_summary()
            alerts = self.wids.get_recent_alerts(1)  # Last hour
            
            timestamp = datetime.now().strftime("%H:%M:%S")
            print(f"\n📊 Status Update ({timestamp}):")
            print(f"   • Total Devices: {summary['total_devices']}")
            print(f"   • Known Devices: {summary['known_devices']}")
            print(f"   • Unknown Devices: {summary['unknown_devices']}")
            print(f"   • Recent Alerts: {len(alerts)}")
            
            # Show recent alerts
            if alerts:
                print("   📢 Recent Alerts:")
                for alert in alerts[-3:]:  # Show last 3 alerts
                    alert_time = alert['timestamp'][:19]  # Remove microseconds
                    alert_type = alert['alert_type'].replace('_', ' ').title()
                    print(f"      - {alert_time}: {alert_type}")
        
        except Exception as e:
            self.logger.debug(f"Error showing status: {e}")
    
    def _run_simulation(self):
        """Run WIDS in simulation mode for testing"""
        print("\n🧪 Simulation Mode Active")
        print("This mode demonstrates WIDS functionality without packet capture.\n")
        
        import time
        import random
        from datetime import datetime
        
        # Simulate some device detections
        fake_devices = [
            ("aa:bb:cc:dd:ee:ff", "Unknown Device 1", "Acme Corp"),
            ("11:22:33:44:55:66", "Test Phone", "Samsung"),
            ("ff:ee:dd:cc:bb:aa", "Suspicious Device", "Unknown")
        ]
        
        try:
            for i in range(10):  # Run for 10 iterations
                if not self.running:
                    break
                    
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Simulation step {i+1}/10")
                
                # Simulate device detection
                if random.random() < 0.3:  # 30% chance
                    device = random.choice(fake_devices)
                    print(f"  ℹ️  Simulated device detected: {device[0]} ({device[2]})")
                    
                    # Simulate alert
                    if "unknown" in device[2].lower() or "suspicious" in device[1].lower():
                        print(f"  ⚠️  Alert: Unknown device detected - {device[0]}")
                
                time.sleep(2)
                
            print("\n✅ Simulation completed successfully!")
            print("💡 To run with real packet capture, install Npcap and run without --simulate")
            
        except KeyboardInterrupt:
            print("\n🔄 Simulation stopped by user")
    
    def status(self, config_path: str = "config/config.ini"):
        """Show WIDS status and statistics"""
        try:
            config = ConfigManager(config_path)
            db = WIDSDatabase(config.get('database', 'db_path'))
            
            print("📊 WIDS Status Report")
            print("=" * 30)
            
            # Database statistics
            stats = db.get_statistics()
            print(f"📈 Database Statistics:")
            print(f"   • Total Devices: {stats.get('total_devices', 0)}")
            print(f"   • Unresolved Alerts: {stats.get('unresolved_alerts', 0)}")
            print(f"   • Total Alerts: {stats.get('total_alerts', 0)}")
            print(f"   • Known Networks: {stats.get('known_networks', 0)}")
            print()
            
            # Recent alerts summary
            alert_summary = db.get_alert_summary(24)
            if alert_summary:
                print("🚨 Alert Summary (Last 24 Hours):")
                for alert_type, count in alert_summary.items():
                    alert_display = alert_type.replace('_', ' ').title()
                    print(f"   • {alert_display}: {count}")
                print()
            
            # Recent devices
            recent_devices = db.get_all_devices(active_only=True)
            if recent_devices:
                print("📱 Active Devices (Last Hour):")
                for device in recent_devices[:10]:  # Show top 10
                    mac = device['mac_address']
                    vendor = device['vendor'] or 'Unknown'
                    last_seen = device['last_seen'][:19]
                    print(f"   • {mac} ({vendor}) - Last seen: {last_seen}")
                
                if len(recent_devices) > 10:
                    print(f"   ... and {len(recent_devices) - 10} more devices")
            else:
                print("📱 No active devices in the last hour")
            
            db.close()
            
        except Exception as e:
            print(f"❌ Error getting status: {e}")
    
    def list_alerts(self, hours: int = 24, config_path: str = "config/config.ini"):
        """List recent alerts"""
        try:
            config = ConfigManager(config_path)
            db = WIDSDatabase(config.get('database', 'db_path'))
            
            alerts = db.get_recent_alerts(hours)
            
            if not alerts:
                print(f"No alerts found in the last {hours} hours")
                return
            
            print(f"🚨 Recent Alerts (Last {hours} Hours)")
            print("=" * 50)
            
            for alert in alerts:
                timestamp = alert['timestamp'][:19]
                alert_type = alert['alert_type'].replace('_', ' ').title()
                severity = alert['severity'].upper()
                mac = alert.get('mac_address', 'N/A')
                message = alert['message']
                resolved = "✅" if alert['resolved'] else "❌"
                
                print(f"\n[{timestamp}] {severity}: {alert_type}")
                print(f"  Device: {mac}")
                print(f"  Message: {message}")
                print(f"  Resolved: {resolved}")
            
            db.close()
            
        except Exception as e:
            print(f"❌ Error listing alerts: {e}")
    
    def add_known_device(self, mac_address: str, device_name: str = None, 
                        config_path: str = "config/config.ini"):
        """Add a device to the known devices list"""
        try:
            config = ConfigManager(config_path)
            db = WIDSDatabase(config.get('database', 'db_path'))
            
            # Validate MAC address format
            import re
            if not re.match(r'^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$', mac_address):
                print("❌ Invalid MAC address format. Use format: aa:bb:cc:dd:ee:ff")
                return
            
            # Update database
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR IGNORE INTO devices (mac_address, first_seen, last_seen, is_known)
                    VALUES (?, datetime('now'), datetime('now'), 1)
                """, (mac_address.lower(),))
                
                cursor.execute("""
                    UPDATE devices SET is_known = 1 WHERE mac_address = ?
                """, (mac_address.lower(),))
                
                conn.commit()
            
            print(f"✅ Added {mac_address} to known devices")
            if device_name:
                print(f"   Device name: {device_name}")
            
            db.close()
            
        except Exception as e:
            print(f"❌ Error adding known device: {e}")
    
    def test_notifications(self, config_path: str = "config/config.ini"):
        """Test notification system"""
        try:
            from src.notifications import NotificationManager
            
            config = ConfigManager(config_path)
            notifier = NotificationManager(config)
            
            print("🧪 Testing notification system...")
            
            # Test basic notification
            notifier.send_notification("WIDS Test", "Testing notification system")
            print("✅ Basic notification sent")
            
            # Test alert notification
            notifier.send_alert("Test Alert", "This is a test security alert", severity="medium")
            print("✅ Alert notification sent")
            
            # Check status
            status = notifier.get_queue_status()
            print(f"📊 Notification Status:")
            print(f"   • Queue Length: {status['queue_length']}")
            print(f"   • Worker Running: {status['worker_running']}")
            print(f"   • Desktop Enabled: {status['desktop_enabled']}")
            print(f"   • Plyer Available: {status['plyer_available']}")
            
            notifier.shutdown()
            
        except Exception as e:
            print(f"❌ Error testing notifications: {e}")


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description="Wi-Fi Intrusion Detection System (WIDS)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python wids_cli.py start                         # Start monitoring with default config
  python wids_cli.py start --simulate              # Run in simulation mode (no packet capture)
  python wids_cli.py start -c custom.ini          # Start with custom config
  python wids_cli.py status                        # Show current status
  python wids_cli.py alerts -H 6                  # Show alerts from last 6 hours
  python wids_cli.py add-device aa:bb:cc:dd:ee:ff "My Laptop"
  python wids_cli.py test-notifications            # Test notification system

Note: On Windows, install Npcap (https://nmap.org/npcap/) for packet capture,
      or use --simulate flag for testing without packet capture.
        """
    )
    
    parser.add_argument('-c', '--config', 
                       default='config/config.ini',
                       help='Configuration file path')
    parser.add_argument('--simulate', action='store_true',
                       help='Run in simulation mode (no packet capture required)')
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Start command
    start_parser = subparsers.add_parser('start', help='Start WIDS monitoring')
    start_parser.add_argument('--simulate', action='store_true',
                             help='Run in simulation mode (no packet capture required)')
    
    # Status command
    status_parser = subparsers.add_parser('status', help='Show WIDS status')
    
    # Alerts command
    alerts_parser = subparsers.add_parser('alerts', help='List recent alerts')
    alerts_parser.add_argument('-H', '--hours', type=int, default=24,
                             help='Hours to look back (default: 24)')
    
    # Add device command
    device_parser = subparsers.add_parser('add-device', help='Add known device')
    device_parser.add_argument('mac_address', help='MAC address of the device')
    device_parser.add_argument('device_name', nargs='?', help='Optional device name')
    
    # Test notifications command
    test_parser = subparsers.add_parser('test-notifications', 
                                       help='Test notification system')
    
    args = parser.parse_args()
    
    # Create CLI instance
    cli = WIDSCLI()
    
    # Execute command
    if args.command == 'start':
        cli.start(args.config, getattr(args, 'simulate', False))
    
    elif args.command == 'status':
        cli.status(args.config)
    
    elif args.command == 'alerts':
        cli.list_alerts(args.hours, args.config)
    
    elif args.command == 'add-device':
        cli.add_known_device(args.mac_address, args.device_name, args.config)
    
    elif args.command == 'test-notifications':
        cli.test_notifications(args.config)
    
    else:
        parser.print_help()


if __name__ == "__main__":
    main()