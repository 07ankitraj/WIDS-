"""Traffic chart panel for WIDS GUI."""

from __future__ import annotations

import tkinter as tk
from datetime import datetime, timedelta
from typing import Dict, List, Tuple


class TrafficChartFrame(tk.Frame):
    """Shows recent traffic and threat activity as a dual-line chart."""

    def __init__(self, parent, colors: Dict[str, str], wids_engine):
        super().__init__(parent, bg=colors["bg_card"])
        self.colors = colors
        self.wids_engine = wids_engine

        self._history_points = 20
        self._normal_history: List[int] = [0] * self._history_points
        self._threat_history: List[int] = [0] * self._history_points
        self._time_labels: List[str] = []

        self._create_widgets()

    def _create_widgets(self) -> None:
        header_frame = tk.Frame(self, bg=self.colors["bg_card"])
        header_frame.pack(fill=tk.X, padx=15, pady=(12, 8))

        title = tk.Label(
            header_frame,
            text="Traffic Activity",
            font=("Segoe UI", 14, "bold"),
            bg=self.colors["bg_card"],
            fg=self.colors["text_primary"],
        )
        title.pack(side=tk.LEFT)

        self.canvas = tk.Canvas(
            self,
            height=220,
            bg=self.colors["bg_secondary"],
            highlightthickness=1,
            highlightbackground=self.colors["border"],
        )
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 12))
        self.canvas.bind("<Configure>", lambda _e: self._draw_chart())

    def update_chart(self) -> None:
        normal_value = 0
        threat_value = 0

        if self.wids_engine:
            try:
                summary = self.wids_engine.get_device_summary()
                normal_value = int(summary.get("total_devices", 0))

                recent_alerts = self.wids_engine.get_recent_alerts(hours=1)
                threat_value = len(recent_alerts)
            except Exception:
                normal_value = 0
                threat_value = 0

        self._normal_history.append(normal_value)
        self._threat_history.append(threat_value)
        self._normal_history = self._normal_history[-self._history_points :]
        self._threat_history = self._threat_history[-self._history_points :]

        now = datetime.now()
        self._time_labels = [
            (now - timedelta(minutes=(self._history_points - 1 - index))).strftime("%H:%M")
            for index in range(self._history_points)
        ]

        self._draw_chart()

    def _draw_chart(self) -> None:
        self.canvas.delete("all")

        width = max(self.canvas.winfo_width(), 300)
        height = max(self.canvas.winfo_height(), 180)
        padding_left = 48
        padding_right = 20
        padding_top = 20
        padding_bottom = 40

        chart_w = width - padding_left - padding_right
        chart_h = height - padding_top - padding_bottom
        if chart_w <= 0 or chart_h <= 0:
            return

        max_y = max(max(self._normal_history, default=0), max(self._threat_history, default=0), 5)
        max_y = int(max_y * 1.2) + 1

        self._draw_grid(padding_left, padding_top, chart_w, chart_h, max_y)
        self._draw_line(self._normal_history, padding_left, padding_top, chart_w, chart_h, max_y, self.colors["accent"])
        self._draw_line(self._threat_history, padding_left, padding_top, chart_w, chart_h, max_y, self.colors["danger"])
        self._draw_legend(width - 180, 16)

        if self._time_labels:
            step = max(1, self._history_points // 5)
            for i in range(0, self._history_points, step):
                x = padding_left + (i / (self._history_points - 1)) * chart_w
                self.canvas.create_text(
                    x,
                    padding_top + chart_h + 18,
                    text=self._time_labels[i],
                    fill=self.colors["text_secondary"],
                    font=("Segoe UI", 8),
                )

    def _draw_grid(self, x: int, y: int, width: int, height: int, max_y: int) -> None:
        rows = 4
        for row in range(rows + 1):
            y_line = y + (row / rows) * height
            self.canvas.create_line(x, y_line, x + width, y_line, fill=self.colors["border"], dash=(2, 4))

            value = int(max_y - (row / rows) * max_y)
            self.canvas.create_text(
                x - 8,
                y_line,
                text=str(value),
                fill=self.colors["text_secondary"],
                anchor="e",
                font=("Consolas", 8),
            )

        self.canvas.create_line(x, y, x, y + height, fill=self.colors["text_secondary"])
        self.canvas.create_line(x, y + height, x + width, y + height, fill=self.colors["text_secondary"])

    def _draw_line(
        self,
        values: List[int],
        x: int,
        y: int,
        width: int,
        height: int,
        max_y: int,
        color: str,
    ) -> None:
        if len(values) < 2:
            return

        points: List[Tuple[float, float]] = []
        for index, value in enumerate(values):
            point_x = x + (index / (len(values) - 1)) * width
            point_y = y + height - (value / max_y) * height
            points.append((point_x, point_y))

        flat = [coord for point in points for coord in point]
        self.canvas.create_line(*flat, fill=color, width=2, smooth=True)

        for point_x, point_y in points[:: max(1, len(points) // 10)]:
            self.canvas.create_oval(
                point_x - 2,
                point_y - 2,
                point_x + 2,
                point_y + 2,
                fill=color,
                outline=color,
            )

    def _draw_legend(self, x: int, y: int) -> None:
        legend_bg = self.colors["bg_card"]
        self.canvas.create_rectangle(x, y, x + 160, y + 56, fill=legend_bg, outline=self.colors["border"])

        self.canvas.create_oval(x + 10, y + 10, x + 22, y + 22, fill=self.colors["accent"], outline=self.colors["accent"])
        self.canvas.create_text(
            x + 28,
            y + 16,
            text="Normal Traffic",
            fill=self.colors["text_primary"],
            anchor="w",
            font=("Segoe UI", 9),
        )

        self.canvas.create_oval(x + 10, y + 32, x + 22, y + 44, fill=self.colors["danger"], outline=self.colors["danger"])
        self.canvas.create_text(
            x + 28,
            y + 38,
            text="Threats Detected",
            fill=self.colors["text_primary"],
            anchor="w",
            font=("Segoe UI", 9),
        )
