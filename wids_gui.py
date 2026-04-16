"""
Wi-Fi Intrusion Detection System (WIDS) GUI
Modern GUI application for monitoring Wi-Fi networks
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

# Import WIDS components
from src.wids_engine import WIDSEngine
from src.database import WIDSDatabase

# Import GUI components
from gui.dashboard import DashboardFrame
from gui.device_list import DeviceListFrame
from gui.alerts_panel import AlertsPanel
from gui.traffic_chart import TrafficChartFrame
from gui.system_logs import SystemLogsFrame


class WIDSApplication:
    """Main WIDS GUI Application"""
    
    def __init__(self, root: tk.Tk):
        """Initialize the WIDS GUI application"""
        self.root = root
        self.root.title("Wi-Fi Intrusion Detection System")
        self.root.geometry("1400x800")
        self.root.configure(bg='#0a0e27')
        
        # Initialize WIDS Engine
        try:
            self.wids_engine = WIDSEngine()
            self.logger = logging.getLogger(__name__)
        except Exception as e:
            messagebox.showerror("Initialization Error", 
                               f"Failed to initialize WIDS engine:\n{e}")
            self.wids_engine = None
        
        # GUI state
        self.monitoring = False
        self.update_interval = 2000  # Update every 2 seconds
        
        # Theme colors
        self.colors = {
            'bg_primary': '#0a0e27',
            'bg_secondary': '#1a1f3a',
            'bg_card': '#252b48',
            'accent': '#00d9ff',
            'success': '#00ff88',
            'warning': '#ffaa00',
            'danger': '#ff4444',
            'text_primary': '#ffffff',
            'text_secondary': '#8892b0',
            'border': '#2d3561'
        }
        
        # Setup GUI
        self._setup_styles()
        self._create_widgets()
        self._create_layout()
        
        # Start GUI update loop
        self._update_gui_data()
        
        # Bind cleanup on close
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
    
    def _setup_styles(self):
        """Configure custom styles for widgets"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure colors
        style.configure('Dark.TFrame', background=self.colors['bg_primary'])
        style.configure('Card.TFrame', background=self.colors['bg_card'])
        style.configure('Header.TLabel', 
                       background=self.colors['bg_primary'],
                       foreground=self.colors['text_primary'],
                       font=('Segoe UI', 24, 'bold'))
        style.configure('Title.TLabel',
                       background=self.colors['bg_card'],
                       foreground=self.colors['text_primary'],
                       font=('Segoe UI', 14, 'bold'))
        style.configure('Success.TButton',
                       background=self.colors['success'],
                       foreground='#000000',
                       font=('Segoe UI', 11, 'bold'),
                       borderwidth=0,
                       focuscolor='none')
        style.configure('Danger.TButton',
                       background=self.colors['danger'],
                       foreground='#ffffff',
                       font=('Segoe UI', 11, 'bold'),
                       borderwidth=0,
                       focuscolor='none')
    
    def _create_widgets(self):
        """Create main GUI widgets"""
        # Main container
        self.main_container = tk.Frame(self.root, bg=self.colors['bg_primary'])
        self.main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Header
        self._create_header()
        
        # Top section (Detected Devices and Security Alerts)
        self.top_section = tk.Frame(self.main_container, bg=self.colors['bg_primary'])
        self.top_section.pack(fill=tk.BOTH, expand=False, pady=(10, 5))
        
        # Device List Frame (left)
        self.device_list_frame = DeviceListFrame(
            self.top_section, 
            self.colors,
            self.wids_engine
        )
        self.device_list_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        # Alerts Panel (right)
        self.alerts_panel = AlertsPanel(
            self.top_section,
            self.colors,
            self.wids_engine
        )
        self.alerts_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        # Middle section (Network Statistics)
        self.middle_section = tk.Frame(self.main_container, bg=self.colors['bg_primary'])
        self.middle_section.pack(fill=tk.BOTH, expand=False, pady=5)
        
        # Dashboard with gauges
        self.dashboard_frame = DashboardFrame(
            self.middle_section,
            self.colors,
            self.wids_engine
        )
        self.dashboard_frame.pack(fill=tk.BOTH, expand=True)
        
        # Bottom section (Traffic Chart and System Logs)
        self.bottom_section = tk.Frame(self.main_container, bg=self.colors['bg_primary'])
        self.bottom_section.pack(fill=tk.BOTH, expand=True, pady=(5, 0))
        
        # Traffic Chart (full width)
        self.traffic_chart_frame = TrafficChartFrame(
            self.bottom_section,
            self.colors,
            self.wids_engine
        )
        self.traffic_chart_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 5))
        
        # System Logs
        self.system_logs_frame = SystemLogsFrame(
            self.bottom_section,
            self.colors,
            self.wids_engine
        )
        self.system_logs_frame.pack(fill=tk.BOTH, expand=True)
    
    def _create_header(self):
        """Create application header with title and controls"""
        header_frame = tk.Frame(self.main_container, bg=self.colors['bg_primary'])
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Left side - Logo and title
        left_frame = tk.Frame(header_frame, bg=self.colors['bg_primary'])
        left_frame.pack(side=tk.LEFT)
        
        # WiFi icon (using Unicode)
        icon_label = tk.Label(
            left_frame,
            text="📡",
            font=('Segoe UI', 32),
            bg=self.colors['bg_primary'],
            fg=self.colors['accent']
        )
        icon_label.pack(side=tk.LEFT, padx=(0, 15))
        
        title_label = tk.Label(
            left_frame,
            text="Wi-Fi Intrusion Detection System",
            font=('Segoe UI', 24, 'bold'),
            bg=self.colors['bg_primary'],
            fg=self.colors['text_primary']
        )
        title_label.pack(side=tk.LEFT)
        
        # Right side - Control buttons
        right_frame = tk.Frame(header_frame, bg=self.colors['bg_primary'])
        right_frame.pack(side=tk.RIGHT)
        
        # Start button
        self.start_button = tk.Button(
            right_frame,
            text="▶ Start Monitoring",
            command=self._start_monitoring,
            bg=self.colors['success'],
            fg='#000000',
            font=('Segoe UI', 12, 'bold'),
            padx=20,
            pady=10,
            border=0,
            cursor='hand2',
            activebackground='#00cc70'
        )
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        # Stop button
        self.stop_button = tk.Button(
            right_frame,
            text="⬛ Stop Monitoring",
            command=self._stop_monitoring,
            bg=self.colors['danger'],
            fg='#ffffff',
            font=('Segoe UI', 12, 'bold'),
            padx=20,
            pady=10,
            border=0,
            cursor='hand2',
            state=tk.DISABLED,
            activebackground='#cc0000'
        )
        self.stop_button.pack(side=tk.LEFT, padx=5)
    
    def _create_layout(self):
        """Configure grid layout weights"""
        # Configure weights for responsive layout
        self.main_container.grid_rowconfigure(0, weight=0)  # Header
        self.main_container.grid_rowconfigure(1, weight=1)  # Top section
        self.main_container.grid_rowconfigure(2, weight=1)  # Middle section
        self.main_container.grid_rowconfigure(3, weight=2)  # Bottom section
        self.main_container.grid_columnconfigure(0, weight=1)
    
    def _start_monitoring(self):
        """Start WIDS monitoring"""
        if not self.wids_engine:
            messagebox.showerror("Error", "WIDS engine not initialized")
            return
        
        try:
            # Start monitoring in background thread
            threading.Thread(
                target=self.wids_engine.start_monitoring,
                daemon=True
            ).start()
            
            self.monitoring = True
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
            
            self.logger.info("Monitoring started from GUI")
            messagebox.showinfo("Monitoring Started", 
                              "WIDS is now monitoring your Wi-Fi network")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start monitoring:\n{e}")
            self.logger.error(f"Failed to start monitoring: {e}")
    
    def _stop_monitoring(self):
        """Stop WIDS monitoring"""
        if not self.wids_engine:
            return
        
        try:
            self.wids_engine.stop_monitoring()
            self.monitoring = False
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            
            self.logger.info("Monitoring stopped from GUI")
            messagebox.showinfo("Monitoring Stopped", 
                              "WIDS monitoring has been stopped")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to stop monitoring:\n{e}")
            self.logger.error(f"Failed to stop monitoring: {e}")
    
    def _update_gui_data(self):
        """Update GUI with latest data from WIDS engine"""
        try:
            if self.wids_engine:
                # Update all panels
                self.device_list_frame.update_devices()
                self.alerts_panel.update_alerts()
                self.dashboard_frame.update_statistics()
                self.traffic_chart_frame.update_chart()
                self.system_logs_frame.update_logs()
        
        except Exception as e:
            self.logger.error(f"Error updating GUI: {e}")
        
        finally:
            # Schedule next update
            self.root.after(self.update_interval, self._update_gui_data)
    
    def _on_closing(self):
        """Handle application closing"""
        if self.monitoring:
            if messagebox.askokcancel("Quit", 
                                     "Monitoring is active. Do you want to stop and quit?"):
                self._stop_monitoring()
                time.sleep(0.5)
                self.root.destroy()
        else:
            self.root.destroy()


def main():
    """Main entry point for WIDS GUI"""
    # Create root window
    root = tk.Tk()
    
    # Create application
    app = WIDSApplication(root)
    
    # Start GUI event loop
    root.mainloop()


if __name__ == "__main__":
    main()
