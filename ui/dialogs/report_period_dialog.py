"""Dialog for choosing the month and year of the attendance report."""

from __future__ import annotations

from datetime import date
from typing import Callable

import customtkinter as ctk

from reports.report import MONTH_NAMES


class ReportPeriodDialog(ctk.CTkToplevel):
    """Ask for a month and a year, then call on_confirm(year, month).

    Usage:
        ReportPeriodDialog(parent, periods, on_confirm=callback)

    ``periods`` maps (year, month) to the number of attendance records, for
    example {(2026, 11): 42}. It is used to preselect the latest month with
    data, to build the list of years and to show how many records a period has.
    """

    def __init__(self, parent, periods: dict[tuple[int, int], int],
                 on_confirm: Callable[[int, int], None]):
        super().__init__(parent)
        self._periods = periods
        self._on_confirm = on_confirm

        self.title("Створення звіту")
        self.geometry("420x370")
        self.resizable(False, False)
        self.transient(parent)
        self.configure(fg_color="#ffffff")

        today = date.today()
        default_year, default_month = max(periods) if periods else (today.year, today.month)

        # Offer every year from the oldest record up to the current year.
        first_year = min((year for year, _ in periods), default=today.year)
        last_year = max(max((year for year, _ in periods), default=today.year), today.year)
        years = [str(year) for year in range(first_year, last_year + 1)]

        ctk.CTkLabel(
            self, text="Оберіть період звіту",
            font=ctk.CTkFont(size=20, weight="bold"), text_color="#1f2a44",
        ).pack(anchor="w", padx=30, pady=(25, 4))
        ctk.CTkLabel(
            self, text="Звіт буде створено за вибраний місяць.",
            font=ctk.CTkFont(size=13), text_color="#667085",
        ).pack(anchor="w", padx=30, pady=(0, 20))

        ctk.CTkLabel(
            self, text="Місяць", font=ctk.CTkFont(size=13), text_color="#1f2a44",
        ).pack(anchor="w", padx=30)
        self._month_menu = ctk.CTkOptionMenu(
            self, values=list(MONTH_NAMES[1:]), width=360, height=38,
            command=lambda _value: self._update_info(),
        )
        self._month_menu.set(MONTH_NAMES[default_month])
        self._month_menu.pack(padx=30, pady=(4, 14))

        ctk.CTkLabel(
            self, text="Рік", font=ctk.CTkFont(size=13), text_color="#1f2a44",
        ).pack(anchor="w", padx=30)
        self._year_menu = ctk.CTkOptionMenu(
            self, values=years, width=360, height=38,
            command=lambda _value: self._update_info(),
        )
        self._year_menu.set(str(default_year))
        self._year_menu.pack(padx=30, pady=(4, 14))

        self._info = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=13))
        self._info.pack(anchor="w", padx=30, pady=(0, 14))

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(fill="x", padx=30, pady=(0, 20))
        self._create_button = ctk.CTkButton(
            buttons, text="Створити", width=170, height=40, corner_radius=10,
            command=self._confirm,
        )
        self._create_button.pack(side="left")
        ctk.CTkButton(
            buttons, text="Скасувати", width=170, height=40, corner_radius=10,
            fg_color="#e1e7f0", hover_color="#d0d8e5", text_color="#1f2a44",
            command=self.destroy,
        ).pack(side="right")

        self._update_info()

        self.bind("<Escape>", lambda _event: self.destroy())
        self.bind("<Return>", lambda _event: self._confirm())

        self._center_on_parent(parent)
        self.wait_visibility()
        self.grab_set()

    def _selected_period(self) -> tuple[int, int]:
        """Return the (year, month) currently chosen in the menus."""
        month = MONTH_NAMES.index(self._month_menu.get())
        return int(self._year_menu.get()), month

    def _update_info(self):
        """Show how many records the chosen period has; block empty periods."""
        count = self._periods.get(self._selected_period(), 0)
        if count:
            self._info.configure(text=f"Записів за цей період: {count}",
                                 text_color="#1f7a3d")
            self._create_button.configure(state="normal")
        else:
            self._info.configure(text="За цей період записів немає.",
                                 text_color="#b3261e")
            self._create_button.configure(state="disabled")

    def _confirm(self):
        if self._periods.get(self._selected_period(), 0) == 0:
            return  # the Enter key must not bypass the disabled button
        year, month = self._selected_period()
        self.destroy()
        self._on_confirm(year, month)

    def _center_on_parent(self, parent):
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"{w}x{h}+{px + (pw - w) // 2}+{py + (ph - h) // 2}")
