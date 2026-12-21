"""
Dialog for adding a new employee (SCRUM-5).
Saves the employee via EmployeeService; the card can be scanned
or its UID entered manually.
"""

import customtkinter as ctk

from services.employees import EmployeeError, EmployeeService
from config import TEST_MODE


class WideOptionMenu(ctk.CTkOptionMenu):
    """Option menu whose popup list matches the full control width."""

    def __init__(self, master, values, default, width=420, height=38, command=None):
        super().__init__(
            master,
            values=values,
            width=width,
            height=height,
            corner_radius=8,
            command=command,
        )
        self.set(default)
        self._width = width
        self._height = height
        self._popup = None
        self._bind_id = None

        # Ensure our custom dropdown opens on button click
        if hasattr(self, "_button"):
            self._button.configure(command=self._open_dropdown_menu)

    def _open_dropdown_menu(self):
        # Toggle if already open
        if self._popup is not None and self._popup.winfo_exists():
            self._close_popup()
            return

        toplevel = self.winfo_toplevel()
        popup_height = len(self._values) * 38 + 8

        self._popup = ctk.CTkFrame(
            toplevel,
            width=self._width,
            height=popup_height,
            fg_color="#ffffff",
            border_width=1,
            border_color="#cbd5e1",
            corner_radius=8,
        )
        self._popup.pack_propagate(False)

        for value in self._values:
            ctk.CTkButton(
                self._popup,
                text=value,
                anchor="w",
                height=34,
                corner_radius=6,
                fg_color="transparent",
                hover_color="#dbe7ff",
                text_color="#1f2a44",
                font=ctk.CTkFont(size=13),
                command=lambda v=value: self._select(v),
            ).pack(fill="x", padx=4, pady=2)

        x = self.winfo_rootx() - toplevel.winfo_rootx()
        y = (
            self.winfo_rooty()
            - toplevel.winfo_rooty()
            + self.winfo_height()
            + 2
        )
        self._popup.place(x=x, y=y)
        self._popup.lift()

        self._bind_id = toplevel.bind("<Button-1>", self._on_global_click, add="+")

    def _select(self, value):
        self.set(value)
        if callable(self._command):
            self._command(value)
        self._close_popup()

    def _close_popup(self):
        if self._popup is not None and self._popup.winfo_exists():
            self._popup.destroy()
        self._popup = None
        if self._bind_id is not None:
            try:
                self.winfo_toplevel().unbind("<Button-1>", self._bind_id)
            except Exception:
                pass
            self._bind_id = None

    def _on_global_click(self, event):
        if self._popup is None or not self._popup.winfo_exists():
            return
        current = event.widget
        while current is not None:
            if current == self._popup or current == self:
                return
            current = getattr(current, "master", None)
        self._close_popup()


class AddEmployeeDialog(ctk.CTkToplevel):
    """Modal window for adding a new employee."""

    def __init__(self, parent, rfid_controller):
        super().__init__(parent)

        self._rfid_controller = rfid_controller
        self._card_uid = None
        self._poll_job = None
        self._reader_started = False

        self.title("Додавання працівника")
        self.geometry("480x475" if TEST_MODE else "480x425")
        self.resizable(False, False)
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.configure(fg_color="#ffffff")

        ctk.CTkLabel(
            self, text="👤  Додавання працівника",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#1f2a44"
        ).pack(anchor="w", padx=30, pady=(22, 14))

        # Full name field
        ctk.CTkLabel(
            self, text="ПІБ *", font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#1f2a44"
        ).pack(anchor="w", padx=30, pady=(0, 5))

        self._name_entry = ctk.CTkEntry(
            self, placeholder_text="Прізвище Ім'я По батькові",
            width=420, height=38, corner_radius=8
        )
        self._name_entry.pack(padx=30)

        # Role dropdown (defaults to Employee)
        ctk.CTkLabel(
            self, text="Роль", font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#1f2a44"
        ).pack(anchor="w", padx=30, pady=(12, 5))

        self._role_menu = WideOptionMenu(
            self,
            values=["Працівник", "Адмін"],
            default="Працівник",
            width=420,
            height=38,
        )
        self._role_menu.pack(padx=30)

        # RFID card section
        ctk.CTkLabel(
            self, text="RFID-картка", font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#1f2a44"
        ).pack(anchor="w", padx=30, pady=(12, 5))

        card_frame = ctk.CTkFrame(
            self, fg_color="#f4f7fb", corner_radius=8,
            border_width=1, border_color="#e1e7f0"
        )
        card_frame.pack(padx=30, fill="x")

        self._card_label = ctk.CTkLabel(
            card_frame, text="📡  Піднесіть картку до зчитувача",
            font=ctk.CTkFont(size=13), text_color="#667085"
        )
        self._card_label.pack(pady=12)

        # Manual UID input is only shown in test mode
        if TEST_MODE:
            self._uid_entry = ctk.CTkEntry(
                self, placeholder_text="або введіть UID вручну",
                width=420, height=38, corner_radius=8
            )
            self._uid_entry.pack(padx=30, pady=(8, 0))

        # Error label
        self._error_label = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=13),
            text_color="#b3261e", wraplength=420
        )
        self._error_label.pack(padx=30, pady=(6, 0))

        # Action buttons pinned to the bottom
        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(side="bottom", fill="x", padx=30, pady=(10, 16))

        ctk.CTkButton(
            buttons, text="Скасувати", width=200, height=40, corner_radius=8,
            fg_color="#e1e7f0", hover_color="#d0d8e5", text_color="#1f2a44",
            command=self._close
        ).pack(side="left")

        ctk.CTkButton(
            buttons, text="Зберегти", width=200, height=40, corner_radius=8,
            command=self._on_save
        ).pack(side="right")

        self._center_on_parent(parent)
        self.grab_set()
        self._start_rfid_reader()

    def _start_rfid_reader(self):
        try:
            self._rfid_controller.start()
            self._reader_started = True
            self._poll_card()
        except RuntimeError as error:
            print(f"[RFID] {error}")
            self._card_label.configure(
                text="Зчитувач недоступний — введіть UID вручну",
                text_color="#d92d20"
            )

    def _poll_card(self):
        if not self.winfo_exists():
            return
        card_uid = self._rfid_controller.get_card()
        if card_uid:
            self._card_uid = card_uid
            self._card_label.configure(
                text=f"✓  Картку зчитано: {card_uid}",
                text_color="#12a150"
            )
            return
        self._poll_job = self.after(100, self._poll_card)

    def _on_save(self):
        name = self._name_entry.get().strip()
        uid = self._card_uid or (
            self._uid_entry.get().strip() if TEST_MODE else ""
        )
        # Save is allowed only when both a name and a card are present (item 2).
        if not name:
            self._error_label.configure(text="Вкажіть ПІБ працівника.")
            return
        if not uid:
            self._error_label.configure(
                text="Вкажіть UID картки: піднесіть картку або введіть вручну."
            )
            return
        # Map Ukrainian UI label to internal role value
        role = "admin" if self._role_menu.get() == "Адмін" else "employee"

        try:
            EmployeeService().add_employee(name, uid, role)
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