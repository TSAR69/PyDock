"""Calendar flyout for PyDock."""

from __future__ import annotations

import calendar
import datetime
import logging

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QGridLayout, QWidget

from .config import ConfigManager
from .flyout import Flyout
from .sysctl import SysCtl

logger = logging.getLogger("pydock.fly_cal")


class FlyCal(Flyout):
    """Calendar flyout with month navigation."""

    def __init__(self, config: ConfigManager, sysctl: SysCtl, trigger_pos, parent=None) -> None:
        super().__init__(config, trigger_pos, parent)
        self.sysctl = sysctl
        self._now = datetime.datetime.now()
        self._year = self._now.year
        self._month = self._now.month
        self._width = 320
        self._height = 420
        self._build_ui()
        self._refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        # Header
        header = QHBoxLayout()
        self._btn_prev = QPushButton("‹")
        self._btn_next = QPushButton("›")
        self._btn_prev.setFixedSize(28, 28)
        self._btn_next.setFixedSize(28, 28)
        self._btn_prev.clicked.connect(self._prev_month)
        self._btn_next.clicked.connect(self._next_month)
        self._title = QLabel()
        f = self._title.font()
        f.setPointSizeF(16)
        f.setBold(True)
        self._title.setFont(f)
        self._title.setStyleSheet("color: #FFFFFF;")
        self._title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.addWidget(self._btn_prev)
        header.addWidget(self._title, stretch=1)
        header.addWidget(self._btn_next)
        layout.addLayout(header)

        # Weekday headers
        week_grid = QGridLayout()
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        for d, day in enumerate(days):
            lb = QLabel(day)
            lb.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lb.setStyleSheet("color: #AAAAAA;")
            week_grid.addWidget(lb, 0, d)
        layout.addLayout(week_grid)

        # Days grid
        self._days_grid = QGridLayout()
        layout.addLayout(self._days_grid)

        # Clock
        self._clock = QLabel()
        self._clock.setAlignment(Qt.AlignmentFlag.AlignCenter)
        f2 = self._clock.font()
        f2.setPointSizeF(14)
        f2.setBold(True)
        self._clock.setFont(f2)
        self._clock.setStyleSheet("color: #FFFFFF;")
        layout.addWidget(self._clock)

        layout.addStretch()

        btn_settings = QPushButton("Open Date & Time Settings")
        btn_settings.clicked.connect(lambda: self.sysctl.open_windows_settings("time-language"))
        layout.addWidget(btn_settings)

        # Timer for clock
        from PySide6.QtCore import QTimer
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(1000)

    def _tick(self) -> None:
        now = datetime.datetime.now()
        self._clock.setText(now.strftime("%H:%M:%S"))
        if now.month != self._month or now.year != self._year:
            self._month = now.month
            self._year = now.year
            self._refresh()

    def _refresh(self) -> None:
        self._title.setText(calendar.month_name[self._month] + " " + str(self._year))
        # Clear grid
        while self._days_grid.count():
            child = self._days_grid.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        cal = calendar.monthcalendar(self._year, self._month)
        today = datetime.date.today()
        for r, week in enumerate(cal):
            for c, day in enumerate(week):
                if day == 0:
                    continue
                lb = QLabel(str(day))
                lb.setAlignment(Qt.AlignmentFlag.AlignCenter)
                lb.setFixedSize(32, 32)
                if day == today.day and self._month == today.month and self._year == today.year:
                    lb.setStyleSheet("color: #007AFF; font-weight: bold; border-radius: 16px; background: rgba(0,122,255,0.2);")
                else:
                    lb.setStyleSheet("color: #FFFFFF;")
                self._days_grid.addWidget(lb, r + 1, c)

    def _prev_month(self) -> None:
        self._month -= 1
        if self._month < 1:
            self._month = 12
            self._year -= 1
        self._refresh()

    def _next_month(self) -> None:
        self._month += 1
        if self._month > 12:
            self._month = 1
            self._year += 1
        self._refresh()
