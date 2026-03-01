"""
Configuration Manager for WIDS
Handles loading and managing configuration settings
"""

import configparser
import logging
import os
from typing import Any, Dict, List


class ConfigManager:
    """Configuration manager for WIDS system"""
    
    def __init__(self, config_path: str):
        """Initialize configuration manager"""
        self.config_path = config_path
        self.config = configparser.ConfigParser()
        self.logger = logging.getLogger(__name__)
        
        self._load_config()
    
    def _load_config(self) -> None:
        """Load configuration from file"""
        try:
            if not os.path.exists(self.config_path):
                raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
            
            self.config.read(self.config_path)
            self.logger.info(f"Configuration loaded from: {self.config_path}")
            
        except Exception as e:
            self.logger.error(f"Failed to load configuration: {e}")
            # Load default configuration
            self._load_defaults()
    
    def _load_defaults(self) -> None:
        """Load default configuration values"""
        self.logger.warning("Loading default configuration")
        
        # Network defaults
        self.config.add_section('network')
        self.config.set('network', 'interface', '')
        self.config.set('network', 'monitor_mode', 'false')
        self.config.set('network', 'scan_interval', '30')
        self.config.set('network', 'traffic_window', '300')
        
        # Detection defaults  
        self.config.add_section('detection')
        self.config.set('detection', 'detect_unknown_devices', 'true')
        self.config.set('detection', 'detect_mac_spoofing', 'true')
        self.config.set('detection', 'detect_traffic_spikes', 'true')
        self.config.set('detection', 'traffic_spike_threshold', '100')
        self.config.set('detection', 'mac_spoofing_min_packets', '50')
        
        # Database defaults
        self.config.add_section('database')
        self.config.set('database', 'db_path', './data/wids.db')
        self.config.set('database', 'log_retention_days', '30')
        
        # Notification defaults
        self.config.add_section('notifications')
        self.config.set('notifications', 'desktop_notifications', 'true')
        self.config.set('notifications', 'sound_alerts', 'false')
        self.config.set('notifications', 'notification_timeout', '10')
        
        # Logging defaults
        self.config.add_section('logging')
        self.config.set('logging', 'log_level', 'INFO')
        self.config.set('logging', 'log_file', './logs/wids.log')
        self.config.set('logging', 'max_log_size', '50')
        self.config.set('logging', 'log_backup_count', '5')
        
        # Whitelist defaults
        self.config.add_section('whitelist')
        self.config.set('whitelist', 'known_devices', '')
        
    def get(self, section: str, key: str, fallback: Any = None) -> str:
        """Get configuration value"""
        try:
            return self.config.get(section, key, fallback=fallback)
        except (configparser.NoSectionError, configparser.NoOptionError):
            return fallback
    
    def getint(self, section: str, key: str, fallback: int = None) -> int:
        """Get integer configuration value"""
        try:
            return self.config.getint(section, key, fallback=fallback)
        except (configparser.NoSectionError, configparser.NoOptionError, ValueError):
            return fallback
    
    def getfloat(self, section: str, key: str, fallback: float = None) -> float:
        """Get float configuration value"""
        try:
            return self.config.getfloat(section, key, fallback=fallback)
        except (configparser.NoSectionError, configparser.NoOptionError, ValueError):
            return fallback
    
    def getboolean(self, section: str, key: str, fallback: bool = None) -> bool:
        """Get boolean configuration value"""
        try:
            return self.config.getboolean(section, key, fallback=fallback)
        except (configparser.NoSectionError, configparser.NoOptionError, ValueError):
            return fallback
    
    def set(self, section: str, key: str, value: str) -> None:
        """Set configuration value"""
        if not self.config.has_section(section):
            self.config.add_section(section)
        
        self.config.set(section, key, str(value))
    
    def save(self) -> None:
        """Save configuration to file"""
        try:
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            
            with open(self.config_path, 'w') as configfile:
                self.config.write(configfile)
            
            self.logger.info("Configuration saved successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to save configuration: {e}")
    
    def reload(self) -> None:
        """Reload configuration from file"""
        self._load_config()
    
    def get_all_settings(self) -> Dict[str, Dict[str, str]]:
        """Get all configuration settings"""
        settings = {}
        for section_name in self.config.sections():
            settings[section_name] = dict(self.config[section_name])
        return settings
    
    def validate_config(self) -> List[str]:
        """Validate configuration and return list of issues"""
        issues = []
        
        # Check required sections
        required_sections = ['network', 'detection', 'database', 'notifications', 'logging']
        for section in required_sections:
            if not self.config.has_section(section):
                issues.append(f"Missing required section: {section}")
        
        # Validate specific settings
        try:
            # Check numeric values
            scan_interval = self.getint('network', 'scan_interval', 30)
            if scan_interval <= 0:
                issues.append("scan_interval must be positive")
            
            traffic_threshold = self.getint('detection', 'traffic_spike_threshold', 100)
            if traffic_threshold <= 0:
                issues.append("traffic_spike_threshold must be positive")
            
            # Check file paths
            db_path = self.get('database', 'db_path', './data/wids.db')
            if db_path and db_path != ':memory:':
                db_dir = os.path.dirname(db_path)
                if db_dir and not os.path.isdir(db_dir):
                    try:
                        os.makedirs(db_dir, exist_ok=True)
                    except Exception:
                        issues.append(f"Cannot create database directory: {db_dir}")
            
            log_file = self.get('logging', 'log_file', './logs/wids.log')
            if log_file:
                log_dir = os.path.dirname(log_file)
                if log_dir and not os.path.isdir(log_dir):
                    try:
                        os.makedirs(log_dir, exist_ok=True)
                    except Exception:
                        issues.append(f"Cannot create log directory: {log_dir}")
                    
        except Exception as e:
            issues.append(f"Configuration validation error: {e}")
        
        return issues