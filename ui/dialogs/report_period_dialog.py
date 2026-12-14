"""
Dialog for choosing the month and year of the attendance report.
"""

from __future__ import annotations

from datetime import date
from typing import Callable
import tkinter as tk

import customtkinter as ctk

from reports.report import MONTH_NAMES


class WideOptionMenu(ctk.CTkFrame):
    """Wide dropdown menu with a full-width popup list in app style."""

    def __init__(self, master, values, default, width=380, height=38, command=None):
        super().__init__(master, fg_color="transparent", width=width, height=height)
        self.pack_propagate(False)

        self._values = list(values)
        self._value = default
        self._command = command
        self._width = width
        self._height = height
        self._popup = None
        self._bind_id = None

        # Main blue selector bar
        self._bar = ctk.CTkFrame(
            self,
            fg_color="#3B8ED0",
            corner_radius=8,
            height=height,
        )
        self._bar.pack(fill="both", expand=True)

        self._label = ctk.CTkLabel(
            self._bar,
            text=self._value,
            text_color="white",
            font=ctk.CTkFont(size=13),
            anchor="w",
        )
        self._label.pack(side="left", padx=12)

        self._arrow = ctk.CTkLabel(
            self._bar,
            text="▾",
            text_color="white",
            font=ctk.CTkFont(size=15, weight="bold"),
        )
        self._arrow.pack(side="right", padx=12)

        # Click and hover bindings
        for widget in (self._bar, self._label, self._arrow):
            widget.bind("<Button-1>", lambda _e: self._toggle_popup())
            widget.bind("<Enter>", lambda _e: self._bar.configure(fg_color="#367BC0"))
            widget.bind("<Leave>", lambda _e: self._bar.configure(fg_color="#3B8ED0"))

    def get(self) -> str:
        """Return currently selected value."""
        return self._value

    def set(self, value: str) -> None:
        """Set selected value without triggering callback."""
        self._value = value
        self._label.configure(text=value)

    def _toggle_popup(self) -> None:
        if self._popup is not None and self._popup.winfo_exists():
            self._close_popup()
        else:
            self._open_popup()

    def _open_popup(self) -> None:
        """Open borderless popup list anchored below the selector bar."""
        self._close_popup()

        popup_height = len(self._values) * 34 + 8
        popup = tk.Toplevel(self.winfo_toplevel())
        popup.overrideredirect(True)
        popup.attributes("-topmost", True)
        popup.configure(bg="#ffffff")

        container = ctk.CTkFrame(
            popup,
            fg_color="#ffffff",
            border_width=1,
            border_color="#cbd5e1",
            corner_radius=8,
        )
        container.pack(fill="both", expand=True)

        for value in self._values:
            is_selected = value == self._value
            ctk.CTkButton(
                container,
                text=value,
                anchor="w",
                height=30,
                corner_radius=6,
                fg_color="#eef3fa" if is_selected else "transparent",
                hover_color="#dbe7ff",
                text_color="#1f2a44",
                font=ctk.CTkFont(
                    size=13,
                    weight="bold" if is_selected else "normal",
                ),
                command=lambda v=value: self._select(v),
            ).pack(fill="x", padx=4, pady=2)

        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height() + 2
        popup.geometry(f"{self._width}x{popup_height}+{x}+{y}")

        # Close when focus leaves the popup or Escape is pressed
        popup.bind("<FocusOut>", lambda _e: self._close_popup())
        popup.bind("<Escape>", lambda _e: self._close_popup())
        popup.focus_force()

        # Close when user clicks anywhere inside the dialog outside the popup
        self._bind_id = self.winfo_toplevel().bind(
            "<Button-1>", self._on_global_click, add="+"
        )
        self._popup = popup

    def _select(self, value: str) -> None:
        self._value = value
        self._label.configure(text=value)
        self._close_popup()
        if callable(self._command):
            self._command(value)

    def _close_popup(self) -> None:
        if self._popup is not None and self._popup.winfo_exists():
            self._popup.destroy()
        self._popup = None
        if self._bind_id is not None:
            try:
                self.winfo_toplevel().unbind("<Button-1>", self._bind_id)
            except Exception:
                pass
            self._bind_id = None

    def _on_global_click(self, event) -> None:
        if self._popup is None or not self._popup.winfo_exists():
            return
        current = event.widget
        while current is not None:
            if current in (self, self._bar, self._label, self._arrow):
                return
            current = getattr(current, "master", None)
        self._close_popup()


class ReportPeriodDialog(ctk.CTkToplevel):
    """Ask for a month and a year, then call on_confirm(year, month)."""

    def __init__(
        self,
        parent,
        periods: dict[tuple[int, int], int],
        on_confirm: Callable[[int, int], None],
    ):
        super().__init__(parent)
        self._periods = periods
        self._on_confirm = on_confirm

        self.title("Створення звіту")
        self.geometry("440x400")
        self.resizable(False, False)
        self.transient(parent)
        self.configure(fg_color="#ffffff")

        today = date.today()
        default_year, default_month = (
            max(periods) if periods else (today.year, today.month)
        )

        # Offer every year from the oldest record up to the current year
        first_year = min((year for year, _ in periods), default=today.year)
        last_year = max(
            max((year for year, _ in periods), default=today.year),
            today.year,
        )
        years = [str(year) for year in range(first_year, last_year + 1)]

        # Header
        ctk.CTkLabel(
            self,
            text="Оберіть період звіту",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#1f2a44",
        ).pack(anchor="w", padx=30, pady=(24, 4))

        ctk.CTkLabel(
            self,
            text="Звіт буде створено за вибраний місяць.",
            font=ctk.CTkFont(size=13),
            text_color="#667085",
        ).pack(anchor="w", padx=30, pady=(0, 18))

        # Month selector
        ctk.CTkLabel(
            self,
            text="Місяць",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#1f2a44",
        ).pack(anchor="w", padx=30, pady=(0, 4))

        self._month_menu = WideOptionMenu(
            self,
            values=list(MONTH_NAMES[1:]),
            default=MONTH_NAMES[default_month],
            width=380,
            height=38,
            command=lambda _v: self._update_info(),
        )
        self._month_menu.pack(padx=30)

        # Year selector
        ctk.CTkLabel(
            self,
            text="Рік",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#1f2a44",
        ).pack(anchor="w", padx=30, pady=(14, 4))

        self._year_menu = WideOptionMenu(
            self,
            values=years,
            default=str(default_year),
            width=380,
            height=38,
            command=lambda _v: self._update_info(),
        )
        self._year_menu.pack(padx=30)

        # Bottom action buttons (packed first to stay at the bottom)
        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(side="bottom", fill="x", padx=30, pady=(10, 18))

        self._create_button = ctk.CTkButton(
            buttons,
            text="Створити",
            width=175,
            height=40,
            corner_radius=10,
            command=self._confirm,
        )
        self._create_button.pack(side="left")

        ctk.CTkButton(
            buttons,
            text="Скасувати",
            width=175,
            height=40,
            corner_radius=10,
            fg_color="#e1e7f0",
            hover_color="#d0d8e5",
            text_color="#1f2a44",
            command=self.destroy,
        ).pack(side="right")

        # Hint/info label placed right above the buttons
        self._info = ctk.CTkLabel(
            self,
            text="",
            anchor="w",
            font=ctk.CTkFont(size=13),
        )
        self._info.pack(side="bottom", fill="x", padx=30, pady=(0, 6))

        self._update_info()

        self.bind("<Escape>", lambda _e: self.destroy())
        self.bind("<Return>", lambda _e: self._confirm())

        self._center_on_parent(parent)
        self.wait_visibility()
        self.grab_set()

    def _selected_period(self) -> tuple[int, int]:
        """Return the (year, month) currently chosen in the selectors."""
        month = MONTH_NAMES.index(self._month_menu.get())
        return int(self._year_menu.get()), month

    def _update_info(self) -> None:
        """Show how many records the chosen period has; block empty periods."""
        count = self._periods.get(self._selected_period(), 0)
        if count:
            self._info.configure(
                text=f"Записів за цей період: {count}",
                text_color="#1f7a3d",
            )
            self._create_button.configure(state="normal")
        else:
            self._info.configure(
                text="За цей період записів немає.",
                text_color="#b3261e",
            )
            self._create_button.configure(state="disabled")

    def _confirm(self) -> None:
        if self._periods.get(self._selected_period(), 0) == 0:
            return  # Enter key must not bypass the disabled button
        year, month = self._selected_period()
        self.destroy()
        self._on_confirm(year, month)

    def _center_on_parent(self, parent) -> None:
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"{w}x{h}+{px + (pw - w)//2}+{py + (ph - h)//2}")