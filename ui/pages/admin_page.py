"""
Admin panel page.
Has two states: login screen and authenticated panel.
"""

import customtkinter as ctk
from tkinter import ttk

from ui.dialogs.add_employee_dialog import AddEmployeeDialog
from ui.dialogs.edit_employee_dialog import EditEmployeeDialog
from ui.dialogs.delete_employee_dialog import DeleteEmployeeDialog
from ui.dialogs.manual_note_dialog import ManualNoteDialog
from ui.dialogs.error_dialog import ErrorDialog
from services.employees import EmployeeError, EmployeeService
from services.check_admin import (
    AdminAccessError,
    check_admin_card,
    create_first_admin,
    has_usable_admin,
)
from config import TEST_MODE


class AdminPage(ctk.CTkFrame):
    """Administrator page."""

    def __init__(self, master, rfid_controller):
        super().__init__(master, corner_radius=0, fg_color="white")

        self.rfid_controller = rfid_controller
        self._poll_job = None
        self._is_authorized = False
        self._admin = None
        self._setup_mode = False

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._login_view = self._build_login_view()
        self._panel_view = self._build_panel_view()

        self._login_view.grid(row=0, column=0, sticky="nsew")

    # ------------------------------------------------------------------
    #  Login screen
    # ------------------------------------------------------------------
    def _build_login_view(self) -> ctk.CTkFrame:
        view = ctk.CTkFrame(self, fg_color="transparent")
        view.grid_columnconfigure(0, weight=1)
        view.grid_rowconfigure(0, weight=1)

        box = ctk.CTkFrame(view, fg_color="transparent")
        box.grid(row=0, column=0)
        self._login_box = box

        ctk.CTkLabel(
            box, text="Авторизація адміністратора",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="#1f2a44",
        ).pack(pady=(0, 8))

        ctk.CTkLabel(
            box,
            text="Піднесіть адмін-картку до зчитувача",
            font=ctk.CTkFont(size=14),
            text_color="gray",
        ).pack(pady=(0, 26))

        # In test mode, allow manual UID entry to simulate a card scan.
        if TEST_MODE:
            self._card_entry = ctk.CTkEntry(
                box,
                width=260,
                height=40,
                show="•",
                justify="center",
                placeholder_text="UID картки",
            )
            self._card_entry.pack()
            self._card_entry.bind("<Return>", self._on_card_submitted)
            self._card_entry.bind("<KP_Enter>", self._on_card_submitted)

            ctk.CTkButton(
                box,
                text="Увійти",
                width=220,
                height=40,
                corner_radius=10,
                command=self._on_card_submitted,
            ).pack(pady=(8, 0))

        self._login_error = ctk.CTkLabel(
            box,
            text="",
            font=ctk.CTkFont(size=13),
            text_color="#b3261e",
            wraplength=320,
        )
        self._login_error.pack(pady=(10, 10))

        self._setup_box = self._build_setup_box(view)

        return view

    def _build_setup_box(self, view) -> ctk.CTkFrame:
        """Form for creating the first administrator (shown while none exists)."""
        box = ctk.CTkFrame(view, fg_color="transparent")

        ctk.CTkLabel(
            box,
            text="Створіть адміністратора",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="#1f2a44",
        ).pack()

        ctk.CTkLabel(
            box,
            text="У системі ще немає адміністратора. Введіть ПІБ і піднесіть\n"
                 "картку до зчитувача (або введіть її UID вручну).",
            font=ctk.CTkFont(size=14),
            text_color="gray",
            justify="center",
        ).pack(pady=(5, 25))

        self._setup_name_entry = ctk.CTkEntry(
            box, width=300, height=40,
            placeholder_text="ПІБ адміністратора",
        )
        self._setup_name_entry.pack()

        # Pressing Enter in the name field moves focus to the card field.
        if TEST_MODE:
            self._setup_name_entry.bind(
                "<Return>", lambda _e: self._setup_card_entry.focus_set())

        if TEST_MODE:
            self._setup_card_entry = ctk.CTkEntry(
                box, width=300, height=40, justify="center",
                placeholder_text="UID картки",
            )
            self._setup_card_entry.pack(pady=(10, 0))
            self._setup_card_entry.bind("<Return>", self._on_setup_submitted)
            self._setup_card_entry.bind("<KP_Enter>", self._on_setup_submitted)

        self._setup_error = ctk.CTkLabel(
            box,
            text="",
            font=ctk.CTkFont(size=13),
            text_color="#b3261e",
            wraplength=340,
        )
        self._setup_error.pack(pady=(10, 10))

        if TEST_MODE:
            ctk.CTkButton(
                box,
                text="Створити адміністратора",
                width=240,
                height=40,
                corner_radius=10,
                command=self._on_setup_submitted,
            ).pack()

        return box

    # ------------------------------------------------------------------
    #  Admin panel
    # ------------------------------------------------------------------
    def _build_panel_view(self) -> ctk.CTkFrame:
        view = ctk.CTkFrame(self, fg_color="transparent")
        view.grid_columnconfigure(0, weight=1)
        view.grid_rowconfigure(1, weight=1)

        # Header
        header = ctk.CTkFrame(view, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=40, pady=(30, 20))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Панель адміністратора",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="#1f2a44",
        ).grid(row=0, column=0, sticky="w")

        self._admin_label = ctk.CTkLabel(
            header,
            text="",
            font=ctk.CTkFont(size=13),
            text_color="#667085",
        )
        self._admin_label.grid(row=1, column=0, sticky="w", pady=(4, 0))

        ctk.CTkButton(
            header,
            text="Вийти",
            width=100,
            height=34,
            corner_radius=8,
            fg_color="#b3261e",
            hover_color="#8f1d16",
            command=self._on_logout,
        ).grid(row=0, column=1, sticky="e")

        # Main body
        body = ctk.CTkFrame(
            view, fg_color="#f4f7fb",
            corner_radius=12,
            border_width=1, border_color="#e1e7f0",
        )
        body.grid(row=1, column=0, sticky="nsew", padx=40, pady=(0, 30))
        body.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            body,
            text="Управління працівниками",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#1f2a44",
        ).grid(row=0, column=0, padx=25, pady=(20, 4), sticky="w")

        ctk.CTkLabel(
            body,
            text="Оберіть дію для керування обліковими записами працівників.",
            font=ctk.CTkFont(size=13),
            text_color="#667085",
            justify="left",
        ).grid(row=1, column=0, padx=25, pady=(0, 16), sticky="w")

        # Evenly stretched action buttons aligned with the table width
        actions_frame = ctk.CTkFrame(body, fg_color="transparent")
        actions_frame.grid(row=2, column=0, padx=25, pady=(0, 16), sticky="ew")
        for col in range(4):
            actions_frame.grid_columnconfigure(col, weight=1)

        buttons = [
            ("Додати працівника", self._open_add_dialog),
            ("Редагувати",        self._open_edit_dialog),
            ("Видалити",          self._open_delete_dialog),
            ("Ручна відмітка",    self._open_manual_note_dialog),
        ]
        for idx, (label, handler) in enumerate(buttons):
            ctk.CTkButton(
                actions_frame,
                text=label,
                height=36,
                corner_radius=8,
                fg_color="#eef3fa",
                hover_color="#dbe7ff",
                text_color="#1f2a44",
                border_width=1,
                border_color="#d9e2ec",
                font=ctk.CTkFont(size=13),
                command=handler,
            ).grid(
                row=0,
                column=idx,
                padx=(0 if idx == 0 else 5, 0 if idx == 3 else 5),
                sticky="ew",
            )

        # Employees table
        table_frame = ctk.CTkFrame(
            body, fg_color="#ffffff", corner_radius=10,
            border_width=1, border_color="#e1e7f0",
        )
        table_frame.grid(row=3, column=0, padx=25, pady=(0, 25), sticky="nsew")
        body.grid_rowconfigure(3, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Admin.Treeview",
            background="#ffffff", fieldbackground="#ffffff",
            foreground="#222222", borderwidth=0,
            rowheight=34, font=("Segoe UI", 11),
        )
        style.configure(
            "Admin.Treeview.Heading",
            background="#f4f7fb", foreground="#1f2a44",
            font=("Segoe UI", 11, "bold"),
            relief="flat", padding=(8, 8),
        )
        style.map(
            "Admin.Treeview",
            background=[("selected", "#dbe7ff")],
            foreground=[("selected", "#1f2a44")],
        )

        self._tree = ttk.Treeview(
            table_frame,
            columns=("id", "name", "role", "status"),
            show="headings",
            style="Admin.Treeview",
            selectmode="browse",
        )

        columns = (
            ("id", "ID працівника", 120),
            ("name", "Ім'я", 260),
            ("role", "Роль", 120),
            ("status", "Статус на роботі/відсутній", 240),
        )
        for key, title, width in columns:
            self._tree.heading(key, text=title, anchor="w")
            self._tree.column(key, width=width, anchor="w", stretch=True)

        scrollbar = ctk.CTkScrollbar(table_frame, command=self._tree.yview)
        self._tree.configure(yscrollcommand=scrollbar.set)

        self._tree.grid(row=0, column=0, sticky="nsew", padx=(10, 0), pady=10)
        scrollbar.grid(row=0, column=1, sticky="ns", padx=(4, 8), pady=10)

        self._employees_cache = {}

        return view

    # ------------------------------------------------------------------
    #  State switching
    # ------------------------------------------------------------------
    def on_show(self):
        """Called by the main window when the page becomes visible."""
        if not self._is_authorized:
            self._refresh_login_mode()
            self._start_rfid_polling()

    def on_hide(self):
        """Stop polling and auto-logout when leaving the admin page (item 7)."""
        if self._poll_job is not None:
            self.after_cancel(self._poll_job)
            self._poll_job = None

        self.rfid_controller.stop()

        if self._is_authorized:
            self._logout_silent()

    def _logout_silent(self):
        """Reset the session without restarting card polling (used on hide)."""
        self._admin = None
        self._is_authorized = False
        self._admin_label.configure(text="")
        self._panel_view.grid_forget()
        self._login_view.grid(row=0, column=0, sticky="nsew")

    def _start_rfid_polling(self):
        """Starts the RFID reader and card polling loop."""
        if self._poll_job is not None:
            return

        try:
            self.rfid_controller.start()
            self._poll_card()
        except RuntimeError as exc:
            print(f"Помилка RFID: {exc}")

    def _poll_card(self):
        """Checks whether a card has been presented."""
        if self._is_authorized:
            return

        uid = self.rfid_controller.get_card()

        if uid:
            if self._setup_mode:
                if TEST_MODE:
                    self._setup_card_entry.delete(0, "end")
                    self._setup_card_entry.insert(0, uid)
                    self._on_setup_submitted()
                else:
                    self._on_setup_submitted(card_uid=uid)
            else:
                if TEST_MODE:
                    self._card_entry.delete(0, "end")
                    self._card_entry.insert(0, uid)
                    self._on_card_submitted()
                else:
                    self._on_card_submitted(card_uid=uid)

        if not self._is_authorized:
            self._poll_job = self.after(100, self._poll_card)

    def _refresh_login_mode(self):
        """Shows either the regular login or the first-admin setup form."""
        try:
            setup_needed = not has_usable_admin()
        except AdminAccessError:
            setup_needed = False

        self._setup_mode = setup_needed

        if setup_needed:
            self._login_box.grid_forget()
            self._setup_box.grid(row=0, column=0)
            self._focus(self._setup_name_entry)
        else:
            self._setup_box.grid_forget()
            self._login_box.grid(row=0, column=0)

            if TEST_MODE:
                self._focus(self._card_entry)

    def _focus(self, widget):
        # Small delay because the page was just raised with tkraise().
        self.after(50, widget.focus_set)

    def _enter_panel(self, admin: dict):
        """Opens the admin panel after successful authorization."""
        self._admin = admin
        self._is_authorized = True

        if self._poll_job is not None:
            self.after_cancel(self._poll_job)
            self._poll_job = None

        self.rfid_controller.stop()

        self._login_error.configure(text="")
        self._setup_error.configure(text="")
        self._admin_label.configure(text=f"Адміністратор: {admin['full_name']}")
        self._login_view.grid_forget()
        self._panel_view.grid(row=0, column=0, sticky="nsew")
        self._load_employees_table()

    def _on_card_submitted(self, _event=None, card_uid=None):
        """Validates the card UID and opens the admin panel."""
        if card_uid is None:
            if not TEST_MODE:
                return

            card_uid = self._card_entry.get().strip()
            self._card_entry.delete(0, "end")

        try:
            admin = check_admin_card(card_uid)
        except AdminAccessError as exc:
            self._login_error.configure(text=str(exc))

            if TEST_MODE:
                self._card_entry.focus_set()

            return

        self._enter_panel(admin)

    def _on_setup_submitted(self, _event=None, card_uid=None):
        """Creates the first administrator and enters the panel."""
        full_name = self._setup_name_entry.get().strip()

        if card_uid is None:
            if not TEST_MODE:
                self._setup_error.configure(
                    text="Піднесіть картку до зчитувача."
                )
                return

            card_uid = self._setup_card_entry.get().strip()
            self._setup_card_entry.delete(0, "end")

        try:
            admin = create_first_admin(full_name, card_uid)
        except AdminAccessError as exc:
            self._setup_error.configure(text=str(exc))
            return

        self._setup_name_entry.delete(0, "end")

        self._enter_panel(admin)

    def _on_logout(self):
        self._admin = None
        self._is_authorized = False
        self._admin_label.configure(text="")
        self._panel_view.grid_forget()
        self._login_view.grid(row=0, column=0, sticky="nsew")
        self._refresh_login_mode()

        self._start_rfid_polling()

    # ------------------------------------------------------------------
    #  Table helpers
    # ------------------------------------------------------------------
    def _load_employees_table(self):
        """Loads active employees sorted by ID into the admin table."""
        self._tree.delete(*self._tree.get_children())
        self._employees_cache = {}

        try:
            employees = EmployeeService().list_employees(include_inactive=False)
        except EmployeeError:
            return

        employees.sort(key=lambda emp: emp["id"])

        for emp in employees:
            role_label = "Адмін" if emp["role"] == "admin" else "Працівник"
            work_status = "На роботі" if emp["work_status"] == "present" else "Відсутній"
            iid = self._tree.insert(
                "", "end",
                values=(emp["id"], emp["full_name"], role_label, work_status),
            )
            self._employees_cache[iid] = emp

    def _get_selected_employee(self):
        """Returns the currently selected employee dict, or None."""
        selection = self._tree.selection()
        if not selection:
            return None
        return self._employees_cache.get(selection[0])

    # ------------------------------------------------------------------
    #  Dialog openers
    # ------------------------------------------------------------------
    def _get_parent_window(self):
        """Returns the root window (MainWindow) for centering dialogs."""
        return self.winfo_toplevel()

    def _open_add_dialog(self):
        dialog = AddEmployeeDialog(
            self._get_parent_window(),
            self.rfid_controller,
        )
        self.wait_window(dialog)
        self._load_employees_table()

    def _open_edit_dialog(self):
        emp = self._get_selected_employee()
        if emp is None:
            ErrorDialog(
                self._get_parent_window(),
                "Оберіть працівника в таблиці.",
            )
            return
        dialog = EditEmployeeDialog(self._get_parent_window(), emp)
        self.wait_window(dialog)
        self._load_employees_table()

    def _open_delete_dialog(self):
        emp = self._get_selected_employee()
        if emp is None:
            ErrorDialog(
                self._get_parent_window(),
                "Оберіть працівника в таблиці.",
            )
            return
        # Block deleting the admin account that owns the active session (item 5).
        if self._admin is not None and emp["id"] == self._admin["id"]:
            ErrorDialog(
                self._get_parent_window(),
                "Не можна видалити акаунт адміністратора, "
                "у якому зараз активна сесія.",
            )
            return
        dialog = DeleteEmployeeDialog(self._get_parent_window(), emp)
        self.wait_window(dialog)
        self._load_employees_table()

    def _open_manual_note_dialog(self):
        emp = self._get_selected_employee()
        if emp is None:
            ErrorDialog(
                self._get_parent_window(),
                "Оберіть працівника в таблиці.",
            )
            return
        dialog = ManualNoteDialog(
            self._get_parent_window(),
            employee_id=emp["id"],
            employee_name=emp["full_name"],
        )
        self.wait_window(dialog)
        self._load_employees_table()