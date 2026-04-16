"""
Dashboard Frame - Shows network statistics with gauges
"""

import tkinter as tk
from tkinter import ttk
from typing import Dict
import math


class DashboardFrame(tk.Frame):
    """Dashboard with circular gauges for statistics"""
    
    def __init__(self, parent, colors: Dict, wids_engine):
        super().__init__(parent, bg=colors['bg_card'])
        self.colors = colors
        self.wids_engine = wids_engine
        
        self._create_widgets()
    
    def _create_widgets(self):
        """Create dashboard widgets"""
        # Header
        header_frame = tk.Frame(self, bg=self.colors['bg_card'])
        header_frame.pack(fill=tk.X, padx=15, pady=(15, 10))
        
        title_label = tk.Label(
            header_frame,
            text="Network Statistics",
            font=('Segoe UI', 16, 'bold'),
            bg=self.colors['bg_card'],
            fg=self.colors['text_primary']
        )
        title_label.pack(side=tk.LEFT)
        
        # Statistics container
        stats_container = tk.Frame(self, bg=self.colors['bg_card'])
        stats_container.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))
        
        # Left gauge - Normal Traffic
        left_frame = tk.Frame(stats_container, bg=self.colors['bg_card'])
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        self.normal_traffic_gauge = CircularGauge(
            left_frame,
            self.colors,
            title="Normal Traffic",
            color=self.colors['success'],
            size=200
        )
        self.normal_traffic_gauge.pack(pady=20)
        
        # Right gauge - Critical Threats
        right_frame = tk.Frame(stats_container, bg=self.colors['bg_card'])
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0))
        
        self.threats_gauge = CircularGauge(
            right_frame,
            self.colors,
            title="Critical Threats",
            color=self.colors['danger'],
            size=200
        )
        self.threats_gauge.pack(pady=20)
    
    def update_statistics(self):
        """Update statistics from WIDS engine"""
        if not self.wids_engine:
            return
        
        try:
            # Get device summary
            summary = self.wids_engine.get_device_summary()
            
            # Normal traffic (total devices)
            total_devices = summary.get('total_devices', 0)
            self.normal_traffic_gauge.set_value(total_devices)
            
            # Get recent alerts
            alerts = self.wids_engine.get_recent_alerts(hours=1)
            critical_alerts = len([a for a in alerts if a.get('severity') == 'high'])
            self.threats_gauge.set_value(critical_alerts)
        
        except Exception as e:
            print(f"Error updating statistics: {e}")


class CircularGauge(tk.Canvas):
    """Circular gauge widget"""
    
    def __init__(self, parent, colors: Dict, title: str, color: str, size: int = 200):
        super().__init__(
            parent,
            width=size,
            height=size + 60,
            bg=colors['bg_card'],
            highlightthickness=0
        )
        
        self.colors = colors
        self.title = title
        self.gauge_color = color
        self.size = size
        self.value = 0
        self.max_value = 1000
        
        self._draw_gauge()
    
    def _draw_gauge(self):
        """Draw the circular gauge"""
        center_x = self.size // 2
        center_y = self.size // 2
        radius = (self.size - 40) // 2
        
        # Background circle
        self.create_oval(
            center_x - radius,
            center_y - radius,
            center_x + radius,
            center_y + radius,
            outline=self.colors['bg_secondary'],
            width=20,
            fill=self.colors['bg_card']
        )
        
        # Value arc (will be updated)
        self.value_arc = self.create_arc(
            center_x - radius,
            center_y - radius,
            center_x + radius,
            center_y + radius,
            start=90,
            extent=0,
            outline=self.gauge_color,
            width=20,
            style=tk.ARC
        )
        
        # Center value text
        self.value_text = self.create_text(
            center_x,
            center_y,
            text="0",
            font=('Segoe UI', 48, 'bold'),
            fill=self.gauge_color
        )
        
        # Label below gauge
        self.create_text(
            center_x,
            self.size + 20,
            text=self.title,
            font=('Segoe UI', 12, 'bold'),
            fill=self.colors['text_primary']
        )
    
    def set_value(self, value: int):
        """Update gauge value"""
        self.value = min(value, self.max_value)
        
        # Calculate arc extent (0 to -360 degrees)
        extent = -(self.value / self.max_value) * 360
        
        # Update arc
        self.itemconfig(self.value_arc, extent=extent)
        
        # Update text
        self.itemconfig(self.value_text, text=str(self.value))
