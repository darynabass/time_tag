"""
Employee edit dialog (SCRUM-5): updates full name / role via EmployeeService.
"""

import customtkinter as ctk

from services.employees import EmployeeError, EmployeeService
from ui.dialogs.add_employee_dialog import WideOptionMenu


class EditEmployeeDialog(ctk.CTkToplevel):
    """Modal window for editing an employee."""

    def __init__(self, parent, employee: dict):
        super().__init__(parent)
        self._employee = employee

        self.title("Редагування працівника")
        self.geometry("480x390")
        self.resizable(False, False)
        self.transient(parent)
        self.configure(fg_color="#ffffff")

        ctk.CTkLabel(
            self, text="✏️  Редагування працівника",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#1f2a44"
        ).pack(anchor="w", padx=30, pady=(22, 14))

        # Full name field
        ctk.CTkLabel(
            self, text="ПІБ *", font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#1f2a44"
        ).pack(anchor="w", padx=30, pady=(0, 5))

        self._name_entry = ctk.CTkEntry(self, width=420, height=38, corner_radius=8)
        self._name_entry.insert(0, employee["full_name"])
        self._name_entry.pack(padx=30)

        # Role dropdown with Ukrainian labels
        ctk.CTkLabel(
            self, text="Роль", font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#1f2a44"
        ).pack(anchor="w", padx=30, pady=(12, 5))

        current_role = "Адмін" if employee.get("role") == "admin" else "Працівник"
        self._role_menu = WideOptionMenu(
            self,
            values=["Працівник", "Адмін"],
            default=current_role,
            width=420,
            height=38,
        )
        self._role_menu.pack(padx=30)

        # Read-only status hint
        status = "На роботі" if employee.get("work_status") == "present" else "Відсутній"
        ctk.CTkLabel(
            self,
            text=f"Статус: {status} (визначається сканами картки)",
            font=ctk.CTkFont(size=12),
            text_color="#667085"
        ).pack(anchor="w", padx=30, pady=(12, 0))

        # Error message area
        self._error_label = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=13),
            text_color="#b3261e", wraplength=420
        )
        self._error_label.pack(padx=30, pady=(6, 0))

        # Bottom action buttons
        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(side="bottom", fill="x", padx=30, pady=(10, 16))

        ctk.CTkButton(
            buttons, text="Скасувати", width=200, height=40, corner_radius=8,
            fg_color="#e1e7f0", hover_color="#d0d8e5", text_color="#1f2a44",
            command=self.destroy
        ).pack(side="left")

        ctk.CTkButton(
            buttons, text="Зберегти", width=200, height=40, corner_radius=8,
            command=self._on_save
        ).pack(side="right")

        self._center_on_parent(parent)
        self.grab_set()

    def _on_save(self):
        new_name = self._name_entry.get().strip()

        # Map Ukrainian UI label back to internal role value
        new_role = "admin" if self._role_menu.get() == "Адмін" else "employee"

        try:
            EmployeeService().edit_employee(
                self._employee["id"],
                full_name=new_name,
                role=new_role,
            )
        except EmployeeError as error:
            self._error_label.configure(text=str(error))
            return
        self.destroy()

    def _center_on_parent(self, parent):
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"{w}x{h}+{px + (pw - w)//2}+{py + (ph - h)//2}")