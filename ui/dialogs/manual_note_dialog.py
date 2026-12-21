"""
Manual note dialog (admin only).
Employee is selected in the admin table; this dialog only displays the name.
The event type is determined automatically and cannot be changed (item 6).
"""

from __future__ import annotations

import calendar
from datetime import date, datetime, time as dtime

import customtkinter as ctk

from services.attendance import AttendanceError, AttendanceService


class TimeSpinner(ctk.CTkFrame):
    """Compact vertical-arrow time spinner in CustomTkinter style."""

    def __init__(self, master, minimum: int, maximum: int, default: int = 0):
        super().__init__(master, fg_color="transparent")

        self._minimum = minimum
        self._maximum = maximum
        self._value = default

        # Read-only display box
        self._display = ctk.CTkEntry(
            self,
            width=44,
            height=38,
            corner_radius=8,
            justify="center",
            fg_color="#f4f7fb",
            border_color="#d5dce8",
            text_color="#1f2a44",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self._display.pack(side="left")
        self._update_display()

        # Up / down buttons column
        arrows = ctk.CTkFrame(self, fg_color="transparent")
        arrows.pack(side="left", padx=(4, 0))

        ctk.CTkButton(
            arrows,
            text="▲",
            width=24,
            height=17,
            corner_radius=5,
            fg_color="#eef3fa",
            hover_color="#dbe7ff",
            text_color="#1f2a44",
            font=ctk.CTkFont(size=9),
            command=self._increment,
        ).pack(pady=(0, 2))

        ctk.CTkButton(
            arrows,
            text="▼",
            width=24,
            height=17,
            corner_radius=5,
            fg_color="#eef3fa",
            hover_color="#dbe7ff",
            text_color="#1f2a44",
            font=ctk.CTkFont(size=9),
            command=self._decrement,
        ).pack()

    def _increment(self):
        self._value += 1
        if self._value > self._maximum:
            self._value = self._minimum
        self._update_display()

    def _decrement(self):
        self._value -= 1
        if self._value < self._minimum:
            self._value = self._maximum
        self._update_display()

    def _update_display(self):
        self._display.configure(state="normal")
        self._display.delete(0, "end")
        self._display.insert(0, f"{self._value:02d}")
        self._display.configure(state="disabled")

    def get(self) -> str:
        """Return the current value formatted as two digits."""
        return f"{self._value:02d}"


class CalendarPopup(ctk.CTkToplevel):
    """Clean modal calendar popup for date selection (future days disabled)."""

    MONTHS_UK = (
        "", "Січень", "Лютий", "Березень", "Квітень", "Травень", "Червень",
        "Липень", "Серпень", "Вересень", "Жовтень", "Листопад", "Грудень",
    )

    def __init__(self, parent, initial_date: date | None, on_select):
        super().__init__(parent)
        self._on_select = on_select

        today = date.today()
        base = initial_date or today
        self._year = base.year
        self._month = base.month
        self._selected = initial_date

        self.title("Вибір дати")
        self.geometry("300x335")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.configure(fg_color="#ffffff")

        # Header: navigation arrows + month/year label
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=16, pady=(16, 10))

        ctk.CTkButton(
            header,
            text="‹",
            width=34,
            height=34,
            corner_radius=8,
            fg_color="#eef3fa",
            hover_color="#dbe7ff",
            text_color="#1f2a44",
            font=ctk.CTkFont(size=18, weight="bold"),
            command=lambda: self._shift_month(-1),
        ).pack(side="left")

        self._title = ctk.CTkLabel(
            header,
            text="",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color="#1f2a44",
        )
        self._title.pack(side="left", expand=True)

        ctk.CTkButton(
            header,
            text="›",
            width=34,
            height=34,
            corner_radius=8,
            fg_color="#eef3fa",
            hover_color="#dbe7ff",
            text_color="#1f2a44",
            font=ctk.CTkFont(size=18, weight="bold"),
            command=lambda: self._shift_month(1),
        ).pack(side="right")

        # Weekday headers
        weekdays = ctk.CTkFrame(self, fg_color="transparent")
        weekdays.pack(fill="x", padx=14, pady=(0, 4))
        for col, name in enumerate(("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд")):
            ctk.CTkLabel(
                weekdays,
                text=name,
                width=34,
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color="#667085",
            ).grid(row=0, column=col, padx=2)

        # Days grid
        self._grid = ctk.CTkFrame(self, fg_color="transparent")
        self._grid.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        self._render_days()
        self._center_on_parent(parent)
        self.bind("<Escape>", lambda _e: self.destroy())

    def _shift_month(self, delta: int):
        month = self._month + delta
        year = self._year
        if month < 1:
            month, year = 12, year - 1
        elif month > 12:
            month, year = 1, year + 1
        self._month, self._year = month, year
        self._render_days()

    def _render_days(self):
        for widget in self._grid.winfo_children():
            widget.destroy()

        self._title.configure(text=f"{self.MONTHS_UK[self._month]} {self._year}")

        today = date.today()
        for row, week in enumerate(
            calendar.monthcalendar(self._year, self._month), start=0
        ):
            for col, day in enumerate(week):
                if day == 0:
                    continue

                current = date(self._year, self._month, day)
                is_selected = self._selected == current
                is_today = current == today
                is_future = current > today

                if is_future:
                    fg_color = "#f2f2f2"
                    hover_color = "#f2f2f2"
                    text_color = "#b8b8b8"
                elif is_selected:
                    fg_color = "#3B8ED0"
                    hover_color = "#367BC0"
                    text_color = "#ffffff"
                elif is_today:
                    fg_color = "#dbe7ff"
                    hover_color = "#c9dcff"
                    text_color = "#1f2a44"
                else:
                    fg_color = "transparent"
                    hover_color = "#eef3fa"
                    text_color = "#1f2a44"

                ctk.CTkButton(
                    self._grid,
                    text=str(day),
                    width=34,
                    height=32,
                    corner_radius=7,
                    fg_color=fg_color,
                    hover_color=hover_color,
                    text_color=text_color,
                    font=ctk.CTkFont(size=12, weight="bold" if is_selected else "normal"),
                    state="disabled" if is_future else "normal",
                    command=None if is_future else lambda d=day: self._choose(d),
                ).grid(row=row, column=col, padx=2, pady=2)

    def _choose(self, day: int):
        chosen = date(self._year, self._month, day)
        self.destroy()
        self._on_select(chosen)

    def _center_on_parent(self, parent):
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"{w}x{h}+{px + (pw - w)//2}+{py + (ph - h)//2}")


class ManualNoteDialog(ctk.CTkToplevel):
    """Modal window for a manual check-in / check-out note (item 6)."""

    def __init__(self, parent, employee_id: int, employee_name: str):
        super().__init__(parent)
        self._employee_id = employee_id
        self._employee_name = employee_name

        # Pre-fill today's date and the current time (item 6).
        now = datetime.now()
        self._selected_date: date | None = now.date()

        self.title("Ручна відмітка")
        self.geometry("480x460")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.configure(fg_color="#ffffff")

        # Header (no broken emoji icon)
        ctk.CTkLabel(
            self,
            text="Ручна відмітка",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#1f2a44",
        ).pack(anchor="w", padx=30, pady=(22, 16))

        # Employee name (non-editable)
        ctk.CTkLabel(
            self,
            text="Працівник *",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#1f2a44",
        ).pack(anchor="w", padx=30, pady=(0, 5))

        self._name_entry = ctk.CTkEntry(
            self,
            width=420,
            height=38,
            corner_radius=8,
            fg_color="#f4f7fb",
            border_color="#e1e7f0",
            text_color="#667085",
        )
        self._name_entry.insert(0, employee_name)
        self._name_entry.configure(state="disabled")
        self._name_entry.pack(padx=30)

        # Date and time row
        ctk.CTkLabel(
            self,
            text="Дата та час",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#1f2a44",
        ).pack(anchor="w", padx=30, pady=(14, 5))

        dt_row = ctk.CTkFrame(self, fg_color="transparent")
        dt_row.pack(padx=30, fill="x")

        # Date selector button (pre-filled with today)
        self._date_button = ctk.CTkButton(
            dt_row,
            text=now.strftime("%d.%m.%Y"),
            width=230,
            height=38,
            corner_radius=8,
            fg_color="#eef3fa",
            hover_color="#dbe7ff",
            text_color="#1f2a44",
            font=ctk.CTkFont(size=13),
            anchor="w",
            command=self._open_calendar,
        )
        self._date_button.pack(side="left")

        # Time spinners (pre-filled with the current time)
        time_frame = ctk.CTkFrame(dt_row, fg_color="transparent")
        time_frame.pack(side="right")

        self._hour_spin = TimeSpinner(time_frame, 0, 23, default=now.hour)
        self._hour_spin.pack(side="left")

        ctk.CTkLabel(
            time_frame,
            text=":",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#1f2a44",
        ).pack(side="left", padx=4)

        self._minute_spin = TimeSpinner(time_frame, 0, 59, default=now.minute)
        self._minute_spin.pack(side="left")

        # Event type (automatic + fixed, not editable)
        ctk.CTkLabel(
            self,
            text="Тип події",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#1f2a44",
        ).pack(anchor="w", padx=30, pady=(14, 5))

        self._event_var = ctk.StringVar(value="Прихід")
        self._event_segment = ctk.CTkSegmentedButton(
            self,
            values=["Прихід", "Вихід"],
            variable=self._event_var,
            height=38,
            corner_radius=8,
            font=ctk.CTkFont(size=13),
            selected_color="#3B8ED0",
            selected_hover_color="#367BC0",
            unselected_color="#e1e7f0",
            unselected_hover_color="#d0d8e5",
            text_color="#1f2a44",
            state="disabled",
        )
        self._event_segment.pack(fill="x", padx=30)

        # Bottom action buttons (packed first to stay at the bottom)
        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(side="bottom", fill="x", padx=30, pady=(8, 16))

        ctk.CTkButton(
            buttons,
            text="Скасувати",
            width=200,
            height=40,
            corner_radius=8,
            fg_color="#e1e7f0",
            hover_color="#d0d8e5",
            text_color="#1f2a44",
            command=self.destroy,
        ).pack(side="left")

        self._confirm_button = ctk.CTkButton(
            buttons,
            text="Підтвердити",
            width=200,
            height=40,
            corner_radius=8,
            command=self._on_confirm,
        )
        self._confirm_button.pack(side="right")

        # Hint immediately above the buttons
        self._hint_label = ctk.CTkLabel(
            self,
            text="Програма автоматично визначить, чи це прихід чи вихід,\n"
                 "залежно від останнього запису працівника.",
            font=ctk.CTkFont(size=11),
            text_color="#667085",
            justify="center",
        )
        self._hint_label.pack(side="bottom", pady=(0, 6))

        # Validation message above the hint
        self._error_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="#b3261e",
        )
        self._error_label.pack(side="bottom", pady=(0, 2))

        self._center_on_parent(parent)
        self._refresh_event_type()

    def _refresh_event_type(self):
        """Show the automatic, fixed event type for the selected date."""
        if self._selected_date is None:
            return
        try:
            event = AttendanceService().peek_manual_event(
                self._employee_id, self._selected_date
            )
        except AttendanceError as error:
            self._error_label.configure(text=str(error))
            self._confirm_button.configure(state="disabled")
            return
        self._error_label.configure(text="")
        self._confirm_button.configure(state="normal")
        self._event_segment.set(event)

    def _open_calendar(self):
        """Open styled calendar popup."""
        CalendarPopup(self, self._selected_date, self._on_date_selected)

    def _on_date_selected(self, chosen: date):
        self._selected_date = chosen
        self._date_button.configure(text=chosen.strftime("%d.%m.%Y"))
        self._refresh_event_type()

    def _on_confirm(self):
        if self._selected_date is None:
            self._error_label.configure(text="Оберіть дату.")
            return

        when = datetime.combine(
            self._selected_date,
            dtime(int(self._hour_spin.get()), int(self._minute_spin.get())),
        )
        if when > datetime.now():
            self._error_label.configure(text="Не можна обрати час у майбутньому.")
            return

        try:
            AttendanceService().manual_note(self._employee_id, when)
        except AttendanceError as error:
            self._error_label.configure(text=str(error))
            return
        self.destroy()

    def _center_on_parent(self, parent):
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"{w}x{h}+{px + (pw - w)//2}+{py + (ph - h)//2}")