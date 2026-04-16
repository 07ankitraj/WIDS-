# WIDS GUI - Visual Layout & Component Guide

## Application Layout

```
┌─────────────────────────────────────────────────────────────────────────┐
│  📡 Wi-Fi Intrusion Detection System         [▶ Start] [⬛ Stop]        │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ┌────────────────────────────────┐  ┌────────────────────────────────┐ │
│  │  Detected Devices        🔄    │  │  Security Alerts         Clear  │ │
│  ├────────────────────────────────┤  ├────────────────────────────────┤ │
│  │ MAC Address | Vendor | Signal  │  │ 🔴 HIGH [14:32:15]           │ │
│  │ ───────────────────────────────│  │ Unknown device connected      │ │
│  │ aa:bb:cc:dd:ee:ff | Apple| -45 │  │                              │ │
│  │ 11:22:33:44:55:66 | Intel| -62 │  │ 🟠 MED [14:31:45]            │ │
│  │ 99:88:77:66:55:44 | Realtek|-51│  │ Traffic spike detected       │ │
│  │ ff:ee:dd:cc:bb:aa | Cisco| -58 │  │                              │ │
│  │                                │  │ 🟢 LOW [14:30:22]            │ │
│  │                                │  │ Device seen again            │ │
│  └────────────────────────────────┘  └────────────────────────────────┘ │
│                                                                           │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ┌──────────────────────────┐         ┌──────────────────────────┐      │
│  │   Normal Traffic      5  │         │ Critical Threats      2 │      │
│  │  ●─────────────●  100%   │         │  ●────●────●  40%     │      │
│  │                          │         │                        │      │
│  │                          │         │                        │      │
│  │                          │         │                        │      │
│  └──────────────────────────┘         └──────────────────────────┘      │
│                                                                           │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────────┐ │
│  │ Traffic Activity                                                    │ │
│  ├─────────────────────────────────────────────────────────────────────┤ │
│  │ 8 │                                                                 │ │
│  │   │     ●─────                                                      │ │
│  │ 6 │    ╱ ╲   ╲ ╱─╲                                                 │ │
│  │   │   ╱   ╲───╲│    ●───●─                                         │ │
│  │ 4 │  ╱       ╲        ╲  ╱╲                                         │ │
│  │   │ ╱         ●────●───╲╱  ╲●───                                    │ │
│  │ 2 │●─────────────────────────                                       │ │
│  │   │                                                                 │ │
│  │ 0 └────────────────────────────────────────────────────────────────│ │
│  │   14:12  14:14  14:16  14:18  14:20  14:22  14:24                 │ │
│  │   ║ Cyan: Normal Traffic   ║ Red: Threats Detected                 │ │
│  └─────────────────────────────────────────────────────────────────────┘ │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────────┐ │
│  │ System Logs                                                         │ │
│  ├─────────────────────────────────────────────────────────────────────┤ │
│  │ [14:32:15] ALERT: Unknown device connected: aa:bb:cc:dd:ee:ff     │ │
│  │ [14:31:45] WARNING: Traffic spike detected from: 11:22:33:44:55   │ │
│  │ [14:30:22] NOTICE: Device seen again: 99:88:77:66:55:44           │ │
│  │ [14:29:10] INFO: Monitoring started on interface eth0              │ │
│  │ [14:28:55] WARNING: Low signal from device: ff:ee:dd:cc:bb:aa     │ │
│  │ [14:27:30] NOTICE: New SSID detected: HomeNetwork                  │ │
│  └─────────────────────────────────────────────────────────────────────┘ │
│                                                                           │
└─────────────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. Header Bar
```
┌─ Logo & Title ─────────────┬─ Control Buttons ──────┐
│ 📡 Wi-Fi Intrusion         │ [▶ Start] [⬛ Stop]    │
│    Detection System         │                        │
└────────────────────────────┴────────────────────────┘
```

**Features:**
- WiFi emoji icon (📡)
- Bold application title
- Start button (enabled when idle)
- Stop button (enabled when monitoring)
- Color-coded buttons (Green = start, Red = stop)

### 2. Device List Panel

```
┌─────────────── Detected Devices 🔄 ──────────────┐
├─────────────┬──────────────┬──────────────────────┤
│ MAC Address │ Vendor       │ Signal               │
├─────────────┼──────────────┼──────────────────────┤
│ aa:bb:cc:.. │ Apple        │ -45 dBm (Strong)     │ ← Green
│ 11:22:33:.. │ Unknown      │ -62 dBm (Medium)     │ ← Orange
│ 99:88:77:.. │ Realtek      │ -51 dBm (Strong)     │ ← Red (Threat)
│ ff:ee:dd:.. │ Cisco        │ -58 dBm (Medium)     │ ← Green
└─────────────┴──────────────┴──────────────────────┘
```

**Colors:**
- **Green Text**: Known/trusted devices
- **Orange Text**: Unknown devices
- **Red Text**: Threatened/suspicious devices

**Features:**
- Scrollable table
- Real-time updates
- Refresh button (🔄)
- MAC address, vendor, signal strength
- Auto-updates every 2 seconds

### 3. Security Alerts Panel

```
┌──────────────── Security Alerts Clear ──────────────┐
├─────────────────────────────────────────────────────┤
│ 🔴 [14:32:15]                         HIGH         │
│ Unknown device connected: aa:bb:cc:dd:ee:ff        │
├─────────────────────────────────────────────────────┤
│ 🟠 [14:31:45]                       MEDIUM         │
│ Traffic spike detected from device: 11:22:33:44    │
├─────────────────────────────────────────────────────┤
│ 🟢 [14:30:22]                         LOW          │
│ Device seen again: 99:88:77:66:55:44              │
└─────────────────────────────────────────────────────┘
```

**Severity Levels:**
- 🔴 **HIGH** (Red): Critical threats requiring immediate action
- 🟠 **MEDIUM** (Orange): Suspicious activity worth investigating
- 🟢 **LOW** (Green): Informational events

**Features:**
- Scrollable alert history
- Most recent 10 alerts displayed
- Severity color badges
- Timestamps
- Clear button for display
- Auto-updates

### 4. Statistics Gauges

```
┌──────────────────┐         ┌──────────────────┐
│ Normal Traffic   │         │Critical Threats  │
├──────────────────┤         ├──────────────────┤
│                  │         │                  │
│   ◉───────────◉  │         │   ◉─────◉────◉   │
│  ╱       5       ╲│         │  ╱      2        ╲│
│ │                 │         │ │                 │
│  ╲               ╱│         │  ╲               ╱│
│   ◉───────────◉  │         │   ◉─────◉────◉   │
│    (100%)        │         │   (40%)          │
│                  │         │                  │
└──────────────────┘         └──────────────────┘
```

**Features:**
- Circular gauge design
- Real-time value updates
- Color-coded (Cyan, Red)
- Percentage display
- Responsive sizing

### 5. Traffic Activity Chart

```
Packets
    8│     ●─────                               Legend:
     │    ╱ ╲   ╲ ╱─╲                          ─── Cyan: Normal
    6│   ╱   ╲───╲│    ●───●─                  ─── Red: Threats
     │  ╱       ╲        ╲  ╱╲
    4│ ╱         ●────●───╲╱  ╲●───
     │╱                      ╲
    2│●─────────────────────────
     │
    0└────────────────────────
     14:12 14:14 14:16 14:18 14:20 14:22 14:24
                    Time (HH:MM)
```

**Features:**
- Dual-line chart
- Cyan line: Normal traffic (device count)
- Red line: Threat detection (alert count)
- 20-point history
- Time-based x-axis
- Grid background
- Smooth line rendering
- Legend display

### 6. System Logs Panel

```
[14:32:15] ALERT: Unknown device connected: aa:bb:cc:dd:ee:ff
[14:31:45] WARNING: Traffic spike detected from: 11:22:33:44:55
[14:30:22] NOTICE: Device seen again: 99:88:77:66:55:44
[14:29:10] INFO: Monitoring started on interface eth0
[14:28:55] WARNING: Low signal from device: ff:ee:dd:cc:bb:aa
[14:27:30] NOTICE: New SSID detected: HomeNetwork
[14:26:15] INFO: Baseline learning for device: aa:bb:cc:dd:ee:ff
[14:25:00] ALERT: Suspicious MAC spoofing attempt detected
[14:24:10] WARNING: High traffic volume from internal network
[14:23:45] INFO: Whitelist updated with known network: Starbucks
```

**Color-Coded Levels:**
- 🔴 **ALERT**: High severity (Red text)
- 🟠 **WARNING**: Medium severity (Orange text)
- 🟢 **NOTICE**: Low severity (Green text)
- 🔵 **INFO**: Informational (Cyan text)

**Features:**
- Scrollable text area
- Monospace font (Consolas)
- Timestamps
- Severity color coding
- Last 12 events
- Auto-updates

---

## Color Theme Reference

### Background Colors
| Element | Color | Hex |
|---------|-------|-----|
| Primary BG | Dark Navy Blue | #0a0e27 |
| Secondary BG | Darker Blue | #1a1f3a |
| Card BG | Blue-Gray | #252b48 |
| Border | Muted Blue | #2d3561 |

### Accent Colors
| Element | Color | Hex |
|---------|-------|-----|
| Accent | Cyan | #00d9ff |
| Success | Green | #00ff88 |
| Warning | Orange | #ffaa00 |
| Danger | Red | #ff4444 |

### Text Colors
| Element | Color | Hex |
|---------|-------|-----|
| Primary Text | White | #ffffff |
| Secondary Text | Light Gray | #8892b0 |

---

## Interactive Elements

### Buttons
- **Start Button** (Green)
  - Click to begin monitoring
  - Enabled: When idle
  - Disabled: When monitoring
  - Label: "▶ Start Monitoring"

- **Stop Button** (Red)
  - Click to end monitoring
  - Enabled: When monitoring
  - Disabled: When idle
  - Label: "⬛ Stop Monitoring"

- **Refresh Button** (Cyan)
  - Click to update device list immediately
  - Located in Device List header
  - Label: "🔄"

- **Clear Button** (Gray)
  - Click to clear alert display
  - Located in Alerts header
  - Data retained in database

### Interactive Features
- Click on device row to highlight
- Scroll through tables and logs
- Resize window (responsive layout)
- Hover effects on buttons
- Real-time updates without manual refresh

---

## Update Frequency

| Component | Update Interval |
|-----------|-----------------|
| Device List | 2 seconds |
| Alerts Panel | 2 seconds |
| Statistics Gauges | 2 seconds |
| Traffic Chart | 2 seconds |
| System Logs | 2 seconds |

---

## Responsive Behavior

```
Full Width (1400x800 - Default)
┌──────────────────────────────────────┐
│ Header (Full Width)                  │
├─────────────────┬────────────────────┤
│ Devices (50%)   │ Alerts (50%)       │
├──────────────────────────────────────┤
│ Gauges (Full Width)                  │
├──────────────────────────────────────┤
│ Chart (Full Width)                   │
├──────────────────────────────────────┤
│ Logs (Full Width)                    │
└──────────────────────────────────────┘

Narrow Width (800x600 - Minimum)
Components stack and scale accordingly
All text remains readable
```

---

## Status Indicators

### Device Status (Color in Device List)
- 🟢 **Green**: Known, trusted device
- 🟡 **Orange**: Unknown, needs verification
- 🔴 **Red**: Threat detected, suspicious behavior

### Alert Severity (Badge Color)
- 🔴 **RED**: HIGH - Immediate action needed
- 🟠 **ORANGE**: MEDIUM - Review recommended
- 🟢 **GREEN**: LOW - Informational only

### Chart Lines
- 💙 **Cyan**: Normal network activity level
- ❤️ **Red**: Security threat detection level

---

## Example Workflow

1. **Start**: Click [▶ Start Monitoring]
2. **Observe**: Devices begin appearing in Device List
3. **Monitor**: Chart shows activity over time
4. **Alert**: New alert appears if threat detected
5. **Check**: Review alert and device details
6. **Stop**: Click [⬛ Stop Monitoring] when done

---

**GUI Version**: 1.0.0  
**Last Updated**: April 2026
