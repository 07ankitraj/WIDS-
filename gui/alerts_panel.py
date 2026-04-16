"""
Security Alerts Panel - Displays recent security alerts
"""

import tkinter as tk
from tkinter import ttk
from typing import Dict
from datetime import datetime, timedelta


class AlertsPanel(tk.Frame):
    """Panel displaying security alerts"""
    
    def __init__(self, parent, colors: Dict, wids_engine):
        super().__init__(parent, bg=colors['bg_card'])
        self.colors = colors
        self.wids_engine = wids_engine
        
        self._create_widgets()
    
    def _create_widgets(self):
        """Create alerts panel widgets"""
        # Header
        header_frame = tk.Frame(self, bg=self.colors['bg_card'])
        header_frame.pack(fill=tk.X, padx=15, pady=(15, 10))
        
        title_label = tk.Label(
            header_frame,
            text="Security Alerts",
            font=('Segoe UI', 16, 'bold'),
            bg=self.colors['bg_card'],
            fg=self.colors['text_primary']
        )
        title_label.pack(side=tk.LEFT)
        
        # Clear button
        clear_btn = tk.Button(
            header_frame,
            text="Clear",
            command=self._clear_alerts_display,
            bg=self.colors['bg_secondary'],
            fg=self.colors['text_secondary'],
            font=('Segoe UI', 9),
            border=0,
            padx=10,
            pady=4,
            cursor='hand2'
        )
        clear_btn.pack(side=tk.RIGHT)
        
        # Alerts container with scrollbar
        alerts_container = tk.Frame(self, bg=self.colors['bg_card'])
        alerts_container.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(alerts_container)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Canvas for scrollable content
        self.canvas = tk.Canvas(
            alerts_container,
            bg=self.colors['bg_secondary'],
            highlightthickness=0,
            yscrollcommand=scrollbar.set
        )
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.canvas.yview)
        
        # Frame inside canvas
        self.alerts_frame = tk.Frame(self.canvas, bg=self.colors['bg_secondary'])
        self.canvas_window = self.canvas.create_window(
            (0, 0),
            window=self.alerts_frame,
            anchor='nw'
        )
        
        # Bind resize
        self.alerts_frame.bind('<Configure>', self._on_frame_configure)
        self.canvas.bind('<Configure>', self._on_canvas_configure)
    
    def _on_frame_configure(self, event=None):
        """Update scrollregion when frame size changes"""
        self.canvas.configure(scrollregion=self.canvas.bbox('all'))
    
    def _on_canvas_configure(self, event):
        """Update frame width when canvas is resized"""
        self.canvas.itemconfig(self.canvas_window, width=event.width)
    
    def _clear_alerts_display(self):
        """Clear alerts from display (not database)"""
        for widget in self.alerts_frame.winfo_children():
            widget.destroy()
    
    def update_alerts(self):
        """Update alerts from WIDS engine"""
        if not self.wids_engine:
            return
        
        try:
            # Get recent alerts (last 24 hours)
            alerts = self.wids_engine.get_recent_alerts(hours=24)
            
            # Limit to most recent 10 alerts
            recent_alerts = alerts[-10:] if len(alerts) > 10 else alerts
            
            # Clear current display
            for widget in self.alerts_frame.winfo_children():
                widget.destroy()
            
            # Add alerts
            for alert in reversed(recent_alerts):  # Most recent first
                self._add_alert_item(alert)
        
        except Exception as e:
            print(f"Error updating alerts: {e}")
    
    def _add_alert_item(self, alert: Dict):
        """Add a single alert item to the display"""
        # Determine severity color and icon
        severity = alert.get('severity', 'medium').upper()
        
        if severity == 'HIGH':
            icon = '🔴'
            severity_color = self.colors['danger']
            severity_text = 'HIGH'
        elif severity == 'MEDIUM':
            icon = '🟠'
            severity_color = self.colors['warning']
            severity_text = 'MEDIUM'
        else:
            icon = '🟢'
            severity_color = self.colors['success']
            severity_text = 'LOW'
        
        # Create alert frame
        alert_frame = tk.Frame(
            self.alerts_frame,
            bg=self.colors['bg_card'],
            relief=tk.FLAT,
            borderwidth=1
        )
        alert_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Top row: Icon, Time, Severity
        top_row = tk.Frame(alert_frame, bg=self.colors['bg_card'])
        top_row.pack(fill=tk.X, padx=10, pady=(10, 5))
        
        # Icon
        icon_label = tk.Label(
            top_row,
            text=icon,
            font=('Segoe UI', 14),
            bg=self.colors['bg_card']
        )
        icon_label.pack(side=tk.LEFT, padx=(0, 10))
        
        # Time
        timestamp = alert.get('timestamp', datetime.now())
        if isinstance(timestamp, str):
            try:
                timestamp = datetime.fromisoformat(timestamp)
            except:
                timestamp = datetime.now()
        
        time_str = timestamp.strftime("%H:%M:%S")
        time_label = tk.Label(
            top_row,
            text=time_str,
            font=('Consolas', 10),
            bg=self.colors['bg_card'],
            fg=self.colors['text_secondary']
        )
        time_label.pack(side=tk.LEFT)
        
        # Severity badge
        severity_label = tk.Label(
            top_row,
            text=severity_text,
            font=('Segoe UI', 9, 'bold'),
            bg=severity_color,
            fg='#ffffff' if severity != 'LOW' else '#000000',
            padx=8,
            pady=2
        )
        severity_label.pack(side=tk.RIGHT)
        
        # Message
        message = alert.get('message', 'Unknown alert')
        message_label = tk.Label(
            alert_frame,
            text=message,
            font=('Segoe UI', 10),
            bg=self.colors['bg_card'],
            fg=self.colors['text_primary'],
            wraplength=400,
            justify=tk.LEFT,
            anchor='w'
        )
        message_label.pack(fill=tk.X, padx=10, pady=(0, 10))
