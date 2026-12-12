"""
Діалог «Додавання працівника» (SCRUM-5).
Зберігає працівника через EmployeeService; картку можна піднести
до зчитувача або ввести UID вручну.
"""

import customtkinter as ctk

from services.employees import EmployeeError, EmployeeService
from config import TEST_MODE


class AddEmployeeDialog(ctk.CTkToplevel):
    """Модальне вікно додавання нового працівника."""

    def __init__(self, parent, rfid_controller):
        super().__init__(parent)

        self._rfid_controller = rfid_controller
        self._card_uid = None
        self._poll_job = None
        self._reader_started = False

        self.title("Додавання працівника")
        self.geometry("480x520")
        self.resizable(False, False)
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.configure(fg_color="#ffffff")

        ctk.CTkLabel(self, text="👤  Додавання працівника",
                     font=ctk.CTkFont(size=18, weight="bold"),
                     text_color="#1f2a44").pack(anchor="w", padx=30, pady=(25, 20))

        ctk.CTkLabel(self, text="ПІБ *", font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="#1f2a44").pack(anchor="w", padx=30, pady=(0, 5))
        self._name_entry = ctk.CTkEntry(self, placeholder_text="Прізвище Ім'я По батькові",
                                        width=420, height=38, corner_radius=8)
        self._name_entry.pack(padx=30)

        ctk.CTkLabel(self, text="RFID-картка", font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="#1f2a44").pack(anchor="w", padx=30, pady=(15, 5))
        card_frame = ctk.CTkFrame(self, fg_color="#f4f7fb", corner_radius=8,
                                  border_width=1, border_color="#e1e7f0")
        card_frame.pack(padx=30, fill="x")
        self._card_label = ctk.CTkLabel(card_frame, text="📡  Піднесіть картку до зчитувача",
                                        font=ctk.CTkFont(size=13), text_color="#667085")
        self._card_label.pack(pady=12)

        if TEST_MODE:
            self._uid_entry = ctk.CTkEntry(self, placeholder_text="або введіть UID вручну (необов'язково)",
                                        width=420, height=38, corner_radius=8)
            self._uid_entry.pack(padx=30, pady=(8, 0))

        self._error_label = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=13),
                                         text_color="#b3261e", wraplength=420)
        self._error_label.pack(padx=30, pady=(10, 0))

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(fill="x", padx=30, pady=(20, 20))
        ctk.CTkButton(buttons, text="Скасувати", width=200, height=40, corner_radius=8,
                      fg_color="#e1e7f0", hover_color="#d0d8e5", text_color="#1f2a44",
                      command=self._close).pack(side="left")
        ctk.CTkButton(buttons, text="Зберегти", width=200, height=40, corner_radius=8,
                      command=self._on_save).pack(side="right")

        self._center_on_parent(parent)
        self.wait_visibility()
        self.grab_set()
        self._start_rfid_reader()

    def _start_rfid_reader(self):
        try:
            self._rfid_controller.start()
            self._reader_started = True
            self._poll_card()
        except RuntimeError as error:
            print(f"[RFID] {error}")
            self._card_label.configure(text="Зчитувач недоступний — введіть UID вручну",
                                       text_color="#d92d20")

    def _poll_card(self):
        if not self.winfo_exists():
            return
        card_uid = self._rfid_controller.get_card()
        if card_uid:
            self._card_uid = card_uid
            self._card_label.configure(text=f"✓  Картку зчитано: {card_uid}",
                                       text_color="#12a150")
            return
        self._poll_job = self.after(100, self._poll_card)

    def _on_save(self):
        name = self._name_entry.get().strip()
        uid = self._card_uid or self._uid_entry.get().strip()
        try:
            EmployeeService().add_employee(name, uid)
        except EmployeeError as error:
            self._error_label.configure(text=str(error))
            return
        self._close()

    def _close(self):
        if self._poll_job is not None:
            self.after_cancel(self._poll_job)
            self._poll_job = None
        if self._reader_started:
            try:
                self._rfid_controller.stop()
            except RuntimeError:
                pass
        self.destroy()

    def _center_on_parent(self, parent):
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"{w}x{h}+{px + (pw - w)//2}+{py + (ph - h)//2}")