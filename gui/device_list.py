"""
Device List Panel - Shows detected devices in a table
"""

import tkinter as tk
from tkinter import ttk
from typing import Dict, Optional


class DeviceListFrame(tk.Frame):
    """Frame displaying detected Wi-Fi devices"""
    
    def __init__(self, parent, colors: Dict, wids_engine):
        super().__init__(parent, bg=colors['bg_card'])
        self.colors = colors
        self.wids_engine = wids_engine
        
        self._create_widgets()
    
    def _create_widgets(self):
        """Create device list widgets"""
        # Header
        header_frame = tk.Frame(self, bg=self.colors['bg_card'])
        header_frame.pack(fill=tk.X, padx=15, pady=(15, 10))
        
        title_label = tk.Label(
            header_frame,
            text="Detected Devices",
            font=('Segoe UI', 16, 'bold'),
            bg=self.colors['bg_card'],
            fg=self.colors['text_primary']
        )
        title_label.pack(side=tk.LEFT)
        
        # Refresh button
        refresh_btn = tk.Button(
            header_frame,
            text="🔄",
            command=self.update_devices,
            bg=self.colors['bg_secondary'],
            fg=self.colors['accent'],
            font=('Segoe UI', 10),
            border=0,
            padx=8,
            pady=4,
            cursor='hand2'
        )
        refresh_btn.pack(side=tk.RIGHT)
        
        # Create treeview for devices
        tree_frame = tk.Frame(self, bg=self.colors['bg_card'])
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(tree_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Treeview
        columns = ('MAC Address', 'Vendor', 'Signal')
        self.tree = ttk.Treeview(
            tree_frame,
            columns=columns,
            show='headings',
            yscrollcommand=scrollbar.set,
            height=8
        )
        
        # Configure columns
        self.tree.heading('MAC Address', text='MAC Address')
        self.tree.heading('Vendor', text='Vendor')
        self.tree.heading('Signal', text='Signal')
        
        self.tree.column('MAC Address', width=150, anchor='w')
        self.tree.column('Vendor', width=150, anchor='w')
        self.tree.column('Signal', width=80, anchor='center')
        
        # Style configuration
        style = ttk.Style()
        style.configure('Treeview',
                       background=self.colors['bg_secondary'],
                       foreground=self.colors['text_primary'],
                       fieldbackground=self.colors['bg_secondary'],
                       borderwidth=0,
                       font=('Consolas', 10))
        style.configure('Treeview.Heading',
                       background=self.colors['bg_primary'],
                       foreground=self.colors['accent'],
                       borderwidth=1,
                       font=('Segoe UI', 10, 'bold'))
        style.map('Treeview',
                 background=[('selected', self.colors['accent'])],
                 foreground=[('selected', '#000000')])
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.tree.yview)
        
        # Add tag colors for different device types
        self.tree.tag_configure('known', foreground=self.colors['success'])
        self.tree.tag_configure('unknown', foreground=self.colors['warning'])
        self.tree.tag_configure('threat', foreground=self.colors['danger'])
    
    def update_devices(self):
        """Update device list from WIDS engine"""
        # Clear existing items
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        if not self.wids_engine:
            return
        
        try:
            # Get devices from engine
            devices = self.wids_engine.devices
            
            for mac, device in devices.items():
                # Format signal strength
                signal = f"{device.signal_strength} dBm" if device.signal_strength else "N/A"
                
                # Determine vendor
                vendor = device.vendor if device.vendor else "Unknown"
                
                # Determine tag (known/unknown/threat)
                tag = 'known' if mac in self.wids_engine.known_devices else 'unknown'
                
                # Insert into tree
                self.tree.insert('', tk.END, 
                               values=(mac, vendor, signal),
                               tags=(tag,))
        
        except Exception as e:
            print(f"Error updating device list: {e}")
