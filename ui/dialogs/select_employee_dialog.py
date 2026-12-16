"""
Employee selection dialog (for editing/deleting). SCRUM-5.
"""

import customtkinter as ctk

from services.employees import EmployeeError, EmployeeService
from ui.dialogs.error_dialog import ErrorDialog


class SelectEmployeeDialog(ctk.CTkToplevel):
    """Employee list; calls on_select(employee_dict) after selection."""

    def __init__(self, parent, title: str, on_select):
        super().__init__(parent)
        self._on_select = on_select

        self.title(title)
        self.geometry("460x440")
        self.resizable(False, False)
        self.transient(parent)
        self.configure(fg_color="#ffffff")

        try:
            employees = EmployeeService().list_employees()
        except EmployeeError as error:
            self.destroy()
            ErrorDialog(parent=parent, message=str(error))
            return

        ctk.CTkLabel(
            self,
            text="Оберіть працівника",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#1f2a44",
        ).pack(anchor="w", padx=20, pady=(18, 10))

        listing = ctk.CTkScrollableFrame(self, fg_color="#f4f7fb", corner_radius=8)
        listing.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        if not employees:
            ctk.CTkLabel(
                listing,
                text="Працівників ще немає.",
                text_color="#667085",
            ).pack(pady=20)

        for emp in employees:
            mark = "" if emp["status"] == "active" else " (неактивний)"
            card = emp["card_uid"] or "без картки"
            ctk.CTkButton(
                listing,
                anchor="w",
                height=38,
                corner_radius=8,
                fg_color="#e1e7f0",
                hover_color="#d0d8e5",
                text_color="#1f2a44",
                text=f"{emp['full_name']}{mark}  ·  {card}",
                command=lambda e=emp: self._choose(e),
            ).pack(fill="x", pady=4, padx=6)

        self._center_on_parent(parent)
        self.wait_visibility()
        self.grab_set()

    def _choose(self, employee):
        """Close the dialog and pass the selected employee to the callback."""
        self.destroy()
        self._on_select(employee)

    def _center_on_parent(self, parent):
        """Center the dialog relative to the parent window."""
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"{w}x{h}+{px + (pw - w)//2}+{py + (ph - h)//2}")