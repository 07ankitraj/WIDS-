"""
Logging utilities for WIDS
Configures logging with proper formatting and rotation
"""

import logging
import logging.handlers
import os
from typing import Optional


def setup_logging(config, logger_name: str = None) -> logging.Logger:
    """
    Setup logging configuration for WIDS
    
    Args:
        config: Configuration manager instance
        logger_name: Name of the logger (default: root logger)
    
    Returns:
        Configured logger instance
    """
    
    # Get logging configuration
    log_level = config.get('logging', 'log_level', fallback='INFO').upper()
    log_file = config.get('logging', 'log_file', fallback='./logs/wids.log')
    max_log_size = config.getint('logging', 'max_log_size', fallback=50) * 1024 * 1024  # Convert MB to bytes
    backup_count = config.getint('logging', 'log_backup_count', fallback=5)
    
    # Create logs directory if it doesn't exist
    log_dir = os.path.dirname(log_file)
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)
    
    # Get or create logger
    if logger_name:
        logger = logging.getLogger(logger_name)
    else:
        logger = logging.getLogger()
    
    # Clear existing handlers to avoid duplicates
    logger.handlers.clear()
    
    # Set log level
    numeric_level = getattr(logging, log_level, logging.INFO)
    logger.setLevel(numeric_level)
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    simple_formatter = logging.Formatter(
        fmt='%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # File handler with rotation
    try:
        file_handler = logging.handlers.RotatingFileHandler(
            filename=log_file,
            maxBytes=max_log_size,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(detailed_formatter)
        logger.addHandler(file_handler)
    
    except Exception as e:
        print(f"Warning: Could not create file handler: {e}")
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(simple_formatter)
    logger.addHandler(console_handler)
    
    # Create a custom handler for security alerts
    security_log_file = log_file.replace('.log', '_security.log')
    try:
        security_handler = logging.handlers.RotatingFileHandler(
            filename=security_log_file,
            maxBytes=max_log_size,
            backupCount=backup_count,
            encoding='utf-8'
        )
        security_handler.setLevel(logging.WARNING)
        security_handler.setFormatter(detailed_formatter)
        
        # Add filter to only log security-related messages
        security_handler.addFilter(SecurityLogFilter())
        logger.addHandler(security_handler)
    
    except Exception as e:
        print(f"Warning: Could not create security handler: {e}")
    
    logger.info(f"Logging initialized - Level: {log_level}, File: {log_file}")
    return logger


class SecurityLogFilter(logging.Filter):
    """Filter for security-related log messages"""
    
    def filter(self, record):
        """Filter security-related messages"""
        security_keywords = [
            'alert', 'threat', 'attack', 'suspicious', 'unauthorized',
            'intrusion', 'anomaly', 'spoofing', 'rogue', 'unknown device'
        ]
        
        message = record.getMessage().lower()
        return any(keyword in message for keyword in security_keywords)


class WIDSLogger:
    """Enhanced logger with WIDS-specific methods"""
    
    def __init__(self, config, name: str = None):
        """Initialize WIDS logger"""
        self.logger = setup_logging(config, name)
        self.config = config
    
    def log_device_event(self, event_type: str, mac_address: str, 
                        details: str = None, severity: str = "info"):
        """Log device-related events"""
        message = f"DEVICE_EVENT [{event_type.upper()}]: {mac_address}"
        if details:
            message += f" - {details}"
        
        level_map = {
            'debug': self.logger.debug,
            'info': self.logger.info,
            'warning': self.logger.warning,
            'error': self.logger.error,
            'critical': self.logger.critical
        }
        
        log_func = level_map.get(severity.lower(), self.logger.info)
        log_func(message)
    
    def log_security_alert(self, alert_type: str, message: str, 
                          mac_address: str = None, severity: str = "warning"):
        """Log security alerts"""
        alert_message = f"SECURITY_ALERT [{alert_type.upper()}]: {message}"
        if mac_address:
            alert_message += f" (MAC: {mac_address})"
        
        if severity.lower() == "critical":
            self.logger.critical(alert_message)
        elif severity.lower() == "high":
            self.logger.error(alert_message)
        else:
            self.logger.warning(alert_message)
    
    def log_network_event(self, event_type: str, details: str):
        """Log network-related events"""
        message = f"NETWORK_EVENT [{event_type.upper()}]: {details}"
        self.logger.info(message)
    
    def log_system_event(self, event_type: str, details: str, 
                        severity: str = "info"):
        """Log system events"""
        message = f"SYSTEM_EVENT [{event_type.upper()}]: {details}"
        
        if severity.lower() == "error":
            self.logger.error(message)
        elif severity.lower() == "warning":
            self.logger.warning(message)
        else:
            self.logger.info(message)
    
    def log_performance_metrics(self, metrics: dict):
        """Log performance metrics"""
        metrics_str = ", ".join([f"{k}={v}" for k, v in metrics.items()])
        self.logger.info(f"PERFORMANCE_METRICS: {metrics_str}")
    
    def debug(self, message: str):
        """Debug logging"""
        self.logger.debug(message)
    
    def info(self, message: str):
        """Info logging"""
        self.logger.info(message)
    
    def warning(self, message: str):
        """Warning logging"""
        self.logger.warning(message)
    
    def error(self, message: str):
        """Error logging"""
        self.logger.error(message)
    
    def critical(self, message: str):
        """Critical logging"""
        self.logger.critical(message)


# Example usage and testing
if __name__ == "__main__":
    from types import SimpleNamespace
    
    # Mock config for testing
    class MockConfig:
        def get(self, section, key, fallback=None):
            config_map = {
                ('logging', 'log_level'): 'DEBUG',
                ('logging', 'log_file'): './logs/test_wids.log',
            }
            return config_map.get((section, key), fallback)
        
        def getint(self, section, key, fallback=None):
            config_map = {
                ('logging', 'max_log_size'): 10,
                ('logging', 'log_backup_count'): 3
            }
            return config_map.get((section, key), fallback)
    
    try:
        print("Testing logging utilities...")
        
        config = MockConfig()
        
        # Test basic logger setup
        logger = setup_logging(config, "test_wids")
        logger.info("Test log message")
        
        # Test enhanced WIDS logger
        wids_logger = WIDSLogger(config, "wids_test")
        
        # Test different types of logging
        wids_logger.log_device_event("new_device", "aa:bb:cc:dd:ee:ff", "Unknown device detected")
        wids_logger.log_security_alert("mac_spoofing", "Possible MAC spoofing detected", "aa:bb:cc:dd:ee:ff", "high")
        wids_logger.log_network_event("monitor_start", "Started monitoring on wlan0")
        wids_logger.log_system_event("config_loaded", "Configuration loaded successfully")
        
        # Test performance logging
        metrics = {
            "packets_processed": 1500,
            "devices_detected": 12,
            "alerts_generated": 3
        }
        wids_logger.log_performance_metrics(metrics)
        
        print("✓ Logging tests completed successfully!")
        print(f"Check log files in: {config.get('logging', 'log_file')}")
        
    except Exception as e:
        print(f"Test error: {e}")
    
    finally:
        # Cleanup test log files
        import glob
        for log_file in glob.glob("./logs/test_*.log*"):
            try:
                os.remove(log_file)
            except:
                pass