"""System logs panel for WIDS GUI."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Dict


class SystemLogsFrame(tk.Frame):
    """Displays recent log-style security events."""

    def __init__(self, parent, colors: Dict[str, str], wids_engine):
        super().__init__(parent, bg=colors["bg_card"])
        self.colors = colors
        self.wids_engine = wids_engine
        self._create_widgets()

    def _create_widgets(self) -> None:
        header = tk.Frame(self, bg=self.colors["bg_card"])
        header.pack(fill=tk.X, padx=15, pady=(10, 8))

        title = tk.Label(
            header,
            text="System Logs",
            font=("Segoe UI", 14, "bold"),
            bg=self.colors["bg_card"],
            fg=self.colors["text_primary"],
        )
        title.pack(side=tk.LEFT)

        self.text = tk.Text(
            self,
            height=8,
            bg=self.colors["bg_secondary"],
            fg=self.colors["text_primary"],
            insertbackground=self.colors["text_primary"],
            relief=tk.FLAT,
            borderwidth=0,
            font=("Consolas", 10),
            wrap=tk.WORD,
            state=tk.DISABLED,
        )
        self.text.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 12))

        self.text.tag_configure("INFO", foreground=self.colors["accent"])
        self.text.tag_configure("NOTICE", foreground=self.colors["success"])
        self.text.tag_configure("WARNING", foreground=self.colors["warning"])
        self.text.tag_configure("ALERT", foreground=self.colors["danger"])

    def update_logs(self) -> None:
        if not self.wids_engine:
            return

        try:
            alerts = self.wids_engine.get_recent_alerts(hours=6)
            alerts = alerts[:12]

            self.text.configure(state=tk.NORMAL)
            self.text.delete("1.0", tk.END)

            if not alerts:
                self._append_line("[--:--:--] INFO: No alerts yet. Monitoring is idle.", "INFO")
            else:
                for alert in alerts:
                    timestamp = str(alert.get("timestamp", ""))
                    time_part = timestamp.split(" ")[-1][:8] if " " in timestamp else timestamp[:8]
                    severity = str(alert.get("severity", "medium")).lower()
                    message = alert.get("message", "Unknown event")

                    if severity == "high":
                        label = "ALERT"
                    elif severity == "medium":
                        label = "WARNING"
                    elif severity == "low":
                        label = "NOTICE"
                    else:
                        label = "INFO"

                    self._append_line(f"[{time_part}] {label}: {message}", label)

            self.text.configure(state=tk.DISABLED)
        except Exception:
            self.text.configure(state=tk.NORMAL)
            self.text.delete("1.0", tk.END)
            self._append_line("[--:--:--] WARNING: Unable to load logs from database.", "WARNING")
            self.text.configure(state=tk.DISABLED)

    def _append_line(self, text: str, tag: str) -> None:
        start = self.text.index(tk.END)
        self.text.insert(tk.END, text + "\n")
        end = self.text.index(tk.END)
        self.text.tag_add(tag, start, end)
