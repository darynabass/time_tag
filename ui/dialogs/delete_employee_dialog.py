"""
Employee delete dialog (SCRUM-5): deactivation via EmployeeService.
"""

import customtkinter as ctk

from services.employees import EmployeeError, EmployeeService


class DeleteEmployeeDialog(ctk.CTkToplevel):
    """Modal confirmation window for employee deactivation."""

    def __init__(self, parent, employee: dict):
        super().__init__(parent)
        self._employee = employee

        self.title("Видалення працівника")
        self.geometry("460x310")
        self.resizable(False, False)
        self.transient(parent)
        self.configure(fg_color="#fdf3f3")

        # Top content
        ctk.CTkLabel(self, text="⚠️", font=ctk.CTkFont(size=52)).pack(pady=(20, 6))

        ctk.CTkLabel(
            self,
            text="Видалити працівника?",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#b3261e",
        ).pack()

        ctk.CTkLabel(
            self,
            text=f"Обліковий запис «{employee['full_name']}» буде деактивовано,\n"
                 "усі його картки — вимкнено.",
            font=ctk.CTkFont(size=13),
            text_color="#444444",
            justify="center",
        ).pack(pady=(8, 4))

        ctk.CTkLabel(
            self,
            text="Історія відвідувань збережеться.",
            font=ctk.CTkFont(size=12),
            text_color="#8f1d16",
        ).pack()

        # Error message pinned right above the buttons
        self._error_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="#b3261e",
            wraplength=400,
        )
        self._error_label.pack(side="bottom", pady=(0, 6))

        # Action buttons pinned to the very bottom
        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(side="bottom", fill="x", padx=30, pady=(0, 16))

        ctk.CTkButton(
            buttons,
            text="Скасувати",
            width=185,
            height=40,
            corner_radius=8,
            fg_color="#e1e7f0",
            hover_color="#d0d8e5",
            text_color="#1f2a44",
            command=self.destroy,
        ).pack(side="left")

        ctk.CTkButton(
            buttons,
            text="Видалити",
            width=185,
            height=40,
            corner_radius=8,
            fg_color="#b3261e",
            hover_color="#8f1d16",
            command=self._on_confirm,
        ).pack(side="right")

        # Error message right above the buttons
        self._error_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="#b3261e",
            wraplength=400,
        )
        self._error_label.pack(side="bottom", pady=(0, 6))

    def _on_confirm(self):
        try:
            EmployeeService().deactivate_employee(self._employee["id"])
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