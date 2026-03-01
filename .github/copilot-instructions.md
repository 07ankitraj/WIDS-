# Wi-Fi Intrusion Detection System (Mini WIDS) Project

This project implements a comprehensive Wi-Fi Intrusion Detection System with the following capabilities:
- Real-time Wi-Fi network monitoring
- Unknown device detection and alerting  
- MAC spoofing detection
- Traffic spike monitoring
- Desktop notifications and logging

## Project Structure
- `src/` - Main source code modules
- `wids/` - Core WIDS engine and monitoring
- `config/` - Configuration files
- `logs/` - Log files directory
- `tests/` - Unit and integration tests

## Development Guidelines
- Use Python 3.8+ with type hints
- Follow PEP 8 coding standards
- Implement proper error handling and logging
- Use modular design for maintainability
- Include comprehensive unit tests

## Key Components
- Network packet analysis using scapy
- SQLite database for device tracking
- Desktop notification system
- Configuration management
- CLI interface for administration

## Security Considerations
- Requires elevated privileges for packet capture
- Implements secure credential handling
- Uses proper input validation
- Follows security best practices for network monitoring