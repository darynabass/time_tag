"""
Діалог «Редагування працівника» (SCRUM-5): оновлює ПІБ/роль через EmployeeService.
"""

import customtkinter as ctk

from services.employees import EmployeeError, EmployeeService


class EditEmployeeDialog(ctk.CTkToplevel):
    """Модальне вікно редагування працівника."""

    def __init__(self, parent, employee: dict):
        super().__init__(parent)
        self._employee = employee

        self.title("Редагування працівника")
        self.geometry("480x420")
        self.resizable(False, False)
        self.transient(parent)
        self.configure(fg_color="#ffffff")

        ctk.CTkLabel(self, text="✏️  Редагування працівника",
                     font=ctk.CTkFont(size=18, weight="bold"),
                     text_color="#1f2a44").pack(anchor="w", padx=30, pady=(25, 20))

        ctk.CTkLabel(self, text="ПІБ *", font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="#1f2a44").pack(anchor="w", padx=30, pady=(0, 5))
        self._name_entry = ctk.CTkEntry(self, width=420, height=38, corner_radius=8)
        self._name_entry.insert(0, employee["full_name"])
        self._name_entry.pack(padx=30)

        ctk.CTkLabel(self, text="Роль", font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="#1f2a44").pack(anchor="w", padx=30, pady=(15, 5))
        self._role_var = ctk.StringVar(value=employee.get("role", "employee"))
        ctk.CTkOptionMenu(self, values=["employee", "admin"], variable=self._role_var,
                          width=420, height=38, corner_radius=8).pack(padx=30)

        status = "На роботі" if employee.get("work_status") == "present" else "Відсутній"
        ctk.CTkLabel(self, text=f"Статус: {status} (визначається сканами картки)",
                     font=ctk.CTkFont(size=12), text_color="#667085").pack(anchor="w", padx=30, pady=(12, 0))

        self._error_label = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=13),
                                         text_color="#b3261e", wraplength=420)
        self._error_label.pack(padx=30, pady=(8, 0))

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(fill="x", padx=30, pady=(20, 20))
        ctk.CTkButton(buttons, text="Скасувати", width=200, height=40, corner_radius=8,
                      fg_color="#e1e7f0", hover_color="#d0d8e5", text_color="#1f2a44",
                      command=self.destroy).pack(side="left")
        ctk.CTkButton(buttons, text="Зберегти", width=200, height=40, corner_radius=8,
                      command=self._on_save).pack(side="right")

        self._center_on_parent(parent)
        self.wait_visibility()
        self.grab_set()

    def _on_save(self):
        new_name = self._name_entry.get().strip()
        new_role = self._role_var.get()
        try:
            EmployeeService().edit_employee(self._employee["id"],
                                            full_name=new_name, role=new_role)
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