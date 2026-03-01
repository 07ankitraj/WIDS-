"""
Database module for WIDS
Handles storage of device information, alerts, and monitoring data
"""

import sqlite3
import threading
import logging
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
from contextlib import contextmanager


class WIDSDatabase:
    """Database handler for WIDS system"""
    
    def __init__(self, db_path: str):
        """Initialize database connection and setup tables"""
        self.db_path = db_path
        self.logger = logging.getLogger(__name__)
        self._lock = threading.Lock()
        
        # For in-memory databases, keep a persistent connection
        self._persistent_conn = None
        if db_path == ':memory:':
            self._persistent_conn = sqlite3.connect(':memory:', check_same_thread=False)
            self._persistent_conn.row_factory = sqlite3.Row
        
        # Create data directory if it doesn't exist
        import os
        if db_path != ':memory:':
            db_dir = os.path.dirname(db_path)
            if db_dir:
                os.makedirs(db_dir, exist_ok=True)
        
        # Initialize database tables first
        self._init_database()
        self.logger.info(f"Database initialized: {db_path}")
    
    @contextmanager
    def get_connection(self):
        """Get database connection with proper locking"""
        with self._lock:
            if self._persistent_conn:
                # Use persistent connection for in-memory databases
                yield self._persistent_conn
            else:
                # Use fresh connections for file-based databases
                conn = sqlite3.connect(self.db_path, timeout=30.0)
                conn.row_factory = sqlite3.Row  # Enable dict-like access
                try:
                    yield conn
                finally:
                    conn.close()
    
    def _init_database(self) -> None:
        """Initialize database tables"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Devices table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS devices (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        mac_address TEXT UNIQUE NOT NULL,
                        first_seen TIMESTAMP NOT NULL,
                        last_seen TIMESTAMP NOT NULL,
                        ssid TEXT,
                        vendor TEXT,
                        signal_strength INTEGER DEFAULT 0,
                        packet_count INTEGER DEFAULT 0,
                        is_associated BOOLEAN DEFAULT 0,
                        auth_attempts INTEGER DEFAULT 0,
                        is_known BOOLEAN DEFAULT 0,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Alerts table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS alerts (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        alert_type TEXT NOT NULL,
                        message TEXT NOT NULL,
                        mac_address TEXT,
                        severity TEXT DEFAULT 'medium',
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        resolved BOOLEAN DEFAULT 0,
                        resolved_at TIMESTAMP,
                        metadata TEXT  -- JSON data for additional information
                    )
                """)
                
                # Network traffic statistics
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS traffic_stats (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        mac_address TEXT NOT NULL,
                        packets_per_minute INTEGER DEFAULT 0,
                        bytes_per_minute INTEGER DEFAULT 0,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (mac_address) REFERENCES devices (mac_address)
                    )
                """)
                
                # Known networks/SSIDs
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS known_networks (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        ssid TEXT UNIQUE NOT NULL,
                        bssid TEXT,
                        security_type TEXT,
                        first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        is_trusted BOOLEAN DEFAULT 1
                    )
                """)
                
                # Create indexes for better performance
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_devices_mac ON devices (mac_address)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_devices_last_seen ON devices (last_seen)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_timestamp ON alerts (timestamp)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_type ON alerts (alert_type)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_traffic_timestamp ON traffic_stats (timestamp)")
                
                conn.commit()
                
        except Exception as e:
            self.logger.error(f"Error initializing database: {e}")
    
    def update_device(self, device) -> None:
        """Update or insert device information"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT OR REPLACE INTO devices 
                    (mac_address, first_seen, last_seen, ssid, vendor, signal_strength, 
                     packet_count, is_associated, auth_attempts, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """, (
                    device.mac_address,
                    device.first_seen.isoformat(),
                    device.last_seen.isoformat(),
                    device.ssid,
                    device.vendor,
                    device.signal_strength,
                    device.packet_count,
                    device.is_associated,
                    device.auth_attempts
                ))
                
                conn.commit()
        
        except Exception as e:
            self.logger.error(f"Error updating device {device.mac_address}: {e}")
    
    def get_device(self, mac_address: str) -> Optional[Dict[str, Any]]:
        """Get device information by MAC address"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT * FROM devices WHERE mac_address = ?", 
                    (mac_address,)
                )
                row = cursor.fetchone()
                return dict(row) if row else None
        
        except Exception as e:
            self.logger.error(f"Error retrieving device {mac_address}: {e}")
            return None
    
    def get_all_devices(self, active_only: bool = False) -> List[Dict[str, Any]]:
        """Get all devices, optionally filter for active ones"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                if active_only:
                    # Consider devices active if seen within last hour
                    cutoff_time = (datetime.now() - timedelta(hours=1)).isoformat()
                    cursor.execute(
                        "SELECT * FROM devices WHERE last_seen > ? ORDER BY last_seen DESC",
                        (cutoff_time,)
                    )
                else:
                    cursor.execute("SELECT * FROM devices ORDER BY last_seen DESC")
                
                return [dict(row) for row in cursor.fetchall()]
        
        except Exception as e:
            self.logger.error(f"Error retrieving devices: {e}")
            return []
    
    def log_alert(self, alert_type: str, message: str, mac_address: str = None, 
                  severity: str = "medium", metadata: str = None) -> None:
        """Log security alert to database"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO alerts (alert_type, message, mac_address, severity, metadata)
                    VALUES (?, ?, ?, ?, ?)
                """, (alert_type, message, mac_address, severity, metadata))
                
                conn.commit()
                
                self.logger.info(f"Alert logged: {alert_type} - {message}")
        
        except Exception as e:
            self.logger.error(f"Error logging alert: {e}")
    
    def get_recent_alerts(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Get alerts from the last N hours"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT * FROM alerts 
                    WHERE datetime(timestamp) > datetime('now', '-{} hours') 
                    ORDER BY timestamp DESC
                """.format(hours))
                
                return [dict(row) for row in cursor.fetchall()]
        
        except Exception as e:
            self.logger.error(f"Error retrieving alerts: {e}")
            return []
    
    def get_alert_summary(self, hours: int = 24) -> Dict[str, int]:
        """Get summary of alerts by type"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT alert_type, COUNT(*) as count
                    FROM alerts 
                    WHERE datetime(timestamp) > datetime('now', '-{} hours')
                    GROUP BY alert_type
                """.format(hours))
                
                return {row['alert_type']: row['count'] for row in cursor.fetchall()}
        
        except Exception as e:
            self.logger.error(f"Error retrieving alert summary: {e}")
            return {}
    
    def mark_alert_resolved(self, alert_id: int) -> None:
        """Mark an alert as resolved"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE alerts 
                    SET resolved = 1, resolved_at = CURRENT_TIMESTAMP 
                    WHERE id = ?
                """, (alert_id,))
                
                conn.commit()
        
        except Exception as e:
            self.logger.error(f"Error marking alert resolved: {e}")
    
    def log_traffic_stats(self, mac_address: str, packets_per_minute: int, 
                         bytes_per_minute: int = 0) -> None:
        """Log traffic statistics"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO traffic_stats (mac_address, packets_per_minute, bytes_per_minute)
                    VALUES (?, ?, ?)
                """, (mac_address, packets_per_minute, bytes_per_minute))
                
                conn.commit()
        
        except Exception as e:
            self.logger.error(f"Error logging traffic stats: {e}")
    
    def get_traffic_history(self, mac_address: str, hours: int = 24) -> List[Dict[str, Any]]:
        """Get traffic history for a device"""
        try:
            cutoff_time = (datetime.now() - timedelta(hours=hours)).isoformat()
            
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT * FROM traffic_stats 
                    WHERE mac_address = ? AND timestamp > ?
                    ORDER BY timestamp DESC
                """, (mac_address, cutoff_time))
                
                return [dict(row) for row in cursor.fetchall()]
        
        except Exception as e:
            self.logger.error(f"Error retrieving traffic history: {e}")
            return []
    
    def add_known_network(self, ssid: str, bssid: str = None, 
                         security_type: str = None) -> None:
        """Add a network to the known networks list"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO known_networks 
                    (ssid, bssid, security_type, last_seen)
                    VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                """, (ssid, bssid, security_type))
                
                conn.commit()
        
        except Exception as e:
            self.logger.error(f"Error adding known network: {e}")
    
    def is_known_network(self, ssid: str) -> bool:
        """Check if a network is in the known networks list"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT COUNT(*) as count FROM known_networks WHERE ssid = ? AND is_trusted = 1",
                    (ssid,)
                )
                result = cursor.fetchone()
                return result['count'] > 0
        
        except Exception as e:
            self.logger.error(f"Error checking known network: {e}")
            return False
    
    def cleanup_old_data(self, days: int = 30) -> None:
        """Clean up old data from database"""
        try:
            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
            
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Clean old traffic stats
                cursor.execute(
                    "DELETE FROM traffic_stats WHERE timestamp < ?",
                    (cutoff_date,)
                )
                
                # Clean old resolved alerts
                cursor.execute("""
                    DELETE FROM alerts 
                    WHERE timestamp < ? AND resolved = 1
                """, (cutoff_date,))
                
                # Remove devices not seen for more than retention period
                cursor.execute(
                    "DELETE FROM devices WHERE last_seen < ?",
                    (cutoff_date,)
                )
                
                conn.commit()
                
                self.logger.info(f"Cleaned up data older than {days} days")
        
        except Exception as e:
            self.logger.error(f"Error during cleanup: {e}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Count devices
                cursor.execute("SELECT COUNT(*) as count FROM devices")
                device_count = cursor.fetchone()['count']
                
                # Count alerts
                cursor.execute("SELECT COUNT(*) as count FROM alerts WHERE resolved = 0")
                unresolved_alerts = cursor.fetchone()['count']
                
                cursor.execute("SELECT COUNT(*) as count FROM alerts")
                total_alerts = cursor.fetchone()['count']
                
                # Count known networks
                cursor.execute("SELECT COUNT(*) as count FROM known_networks")
                known_networks = cursor.fetchone()['count']
                
                return {
                    'total_devices': device_count,
                    'unresolved_alerts': unresolved_alerts,
                    'total_alerts': total_alerts,
                    'known_networks': known_networks
                }
        
        except Exception as e:
            self.logger.error(f"Error retrieving statistics: {e}")
            return {}
    
    def close(self) -> None:
        """Close database connections (cleanup)"""
        # Close persistent connection if it exists
        if self._persistent_conn:
            self._persistent_conn.close()
            self._persistent_conn = None
        
        # With context managers, other connections are automatically closed
        self.logger.info("Database connections closed")


# Example usage and testing
if __name__ == "__main__":
    import tempfile
    import os
    
    # Create temporary database for testing
    temp_db = os.path.join(tempfile.gettempdir(), "test_wids.db")
    
    try:
        db = WIDSDatabase(temp_db)
        
        # Test device operations
        from datetime import datetime
        from types import SimpleNamespace
        
        # Create a mock device
        device = SimpleNamespace(
            mac_address="aa:bb:cc:dd:ee:ff",
            first_seen=datetime.now(),
            last_seen=datetime.now(),
            ssid="TestNetwork",
            vendor="TestVendor",
            signal_strength=-50,
            packet_count=100,
            is_associated=True,
            auth_attempts=1
        )
        
        # Test operations
        print("Testing database operations...")
        
        db.update_device(device)
        print("✓ Device added")
        
        retrieved = db.get_device(device.mac_address)
        print(f"✓ Device retrieved: {retrieved['mac_address']}")
        
        db.log_alert("test_alert", "Test alert message", device.mac_address)
        print("✓ Alert logged")
        
        alerts = db.get_recent_alerts(1)
        print(f"✓ Retrieved {len(alerts)} alerts")
        
        stats = db.get_statistics()
        print(f"✓ Database statistics: {stats}")
        
        print("All tests passed!")
        
    finally:
        # Cleanup
        if os.path.exists(temp_db):
            os.remove(temp_db)