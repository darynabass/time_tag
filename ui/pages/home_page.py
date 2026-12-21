"""
Main screen: waiting for a card + recent events.
SCRUM-6 (check-in/check-out registration) and SCRUM-11 (late arrival / early leave control).
"""

import customtkinter as ctk

from services.attendance import AttendanceError, AttendanceService
from ui.dialogs.success_dialog import SuccessDialog
from ui.dialogs.error_dialog import ErrorDialog
from ui.dialogs.confirm_checkout_dialog import ConfirmCheckoutDialog
from config import TEST_MODE
from ui.dialogs.simulate_scan_dialog import SimulateScanDialog


class HomePage(ctk.CTkFrame):
    """Central area: waiting for a card + recent events list."""

    def __init__(self, master, rfid_controller):
        super().__init__(master, corner_radius=0, fg_color="white")

        self.rfid_controller = rfid_controller
        self._poll_job = None
        self._auto_checkout_job = None

        self._attendance = AttendanceService()
        self._events = self._load_events()

        self._build_ui()

    def _load_events(self):
        """Load recent events from the database (SCRUM-6)."""
        try:
            return self._attendance.get_recent_events(limit=5)
        except AttendanceError:
            return []

    def _build_ui(self):
        """Two columns: left — waiting area, right — status + events."""
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(self, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(40, 20), pady=40)
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(0, weight=1)

        center_box = ctk.CTkFrame(left, fg_color="transparent")
        center_box.grid(row=0, column=0)

        ctk.CTkLabel(center_box, text="📡", font=ctk.CTkFont(size=90)).pack(pady=(0, 10))
        ctk.CTkLabel(center_box, text="Очікування RFID-картки",
                     font=ctk.CTkFont(size=26, weight="bold"),
                     text_color="#1f2a44").pack()

        self.reader_hint = ctk.CTkLabel(center_box, text="Піднесіть картку до зчитувача",
                                        font=ctk.CTkFont(size=14), text_color="gray")
        self.reader_hint.pack(pady=(5, 30))

        if TEST_MODE:
            ctk.CTkButton(center_box, text="Симулювати зчитування", width=220, height=40,
                          corner_radius=10, command=self._on_simulate_scan).pack()

        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(20, 40), pady=40)
        right.grid_columnconfigure(0, weight=1)

        status_card = ctk.CTkFrame(right, corner_radius=14, fg_color="#f4f7fb",
                                   border_width=1, border_color="#e1e7f0")
        status_card.grid(row=0, column=0, sticky="ew", pady=(40, 15))
        status_card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(status_card, text="Поточний статус", font=ctk.CTkFont(size=13),
                     text_color="#667085").grid(row=0, column=0, padx=(20, 10), pady=(15, 0), sticky="w")

        status_row = ctk.CTkFrame(status_card, fg_color="transparent")
        status_row.grid(row=1, column=0, columnspan=2, padx=20, pady=(4, 15), sticky="w")
        ctk.CTkLabel(status_row, text="●", font=ctk.CTkFont(size=16),
                     text_color="#2ecc71").pack(side="left", padx=(0, 6))
        ctk.CTkLabel(status_row, text="На роботі", font=ctk.CTkFont(size=15, weight="bold"),
                     text_color="#222222").pack(side="left")

        events_card = ctk.CTkFrame(right, corner_radius=14, fg_color="#ffffff",
                                   border_width=1, border_color="#e1e7f0")
        events_card.grid(row=1, column=0, sticky="ew")
        events_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(events_card, text="Останні події", font=ctk.CTkFont(size=15, weight="bold"),
                     text_color="#1f2a44").grid(row=0, column=0, padx=20, pady=(15, 10), sticky="w")

        self.events_list = ctk.CTkFrame(events_card, fg_color="transparent")
        self.events_list.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))

        self._render_events()

    def _render_events(self):
        """Redraw the recent events list."""
        for w in self.events_list.winfo_children():
            w.destroy()

        for ev in self._events:
            row = ctk.CTkFrame(self.events_list, fg_color="transparent")
            row.pack(fill="x", pady=6)

            color = "#2ecc71" if ev["status"] == "Прихід" else "#e74c3c"
            ctk.CTkLabel(row, text="●", font=ctk.CTkFont(size=14),
                         text_color=color).pack(side="left", padx=(10, 8))
            ctk.CTkLabel(row, text=ev["name"], anchor="w",
                         font=ctk.CTkFont(size=13, weight="bold"),
                         text_color="#222222").pack(side="left")
            ctk.CTkLabel(row, text=ev["time"], font=ctk.CTkFont(size=12),
                         text_color="#667085").pack(side="right", padx=(0, 10))
            ctk.CTkLabel(row, text=ev["status"], font=ctk.CTkFont(size=12),
                         text_color=color).pack(side="right", padx=(0, 12))

    def _process_uid(self, uid):
        """Preview the scan; ask confirmation BEFORE an early check-out write."""
        root = self.winfo_toplevel()
        try:
            preview = self._attendance.preview_card(uid)
        except AttendanceError as error:
            ErrorDialog(parent=root, message=str(error))
            return

        # Early check-out must be confirmed before it is written (item 1).
        if preview.get("needs_confirmation"):
            ConfirmCheckoutDialog(
                parent=root,
                name=preview["name"],
                on_confirm=lambda: self._commit_scan(uid),
            )
            return

        self._commit_scan(uid)

    def _commit_scan(self, uid):
        """Write the scan to the DB and show the result."""
        root = self.winfo_toplevel()
        try:
            result = self._attendance.process_card(uid)
        except AttendanceError as error:
            ErrorDialog(parent=root, message=str(error))
            return
        self._finish_event(result)

    def _finish_event(self, result):
        """Show the success dialog and update the events list."""
        self._events = self._load_events()
        self._render_events()

        SuccessDialog(
            parent=self.winfo_toplevel(),
            name=result["name"],
            status=result["status"],
            time=result["time"],
        )

    def _run_auto_checkout(self):
        """Close forgotten open records at end of day; reschedule (item 1)."""
        try:
            closed = self._attendance.auto_checkout_open_records()
        except AttendanceError:
            closed = []
        if closed:
            self._events = self._load_events()
            self._render_events()
        self._auto_checkout_job = self.after(60000, self._run_auto_checkout)

    def _on_simulate_scan(self):
        """Manual UID entry — real registration without a physical reader."""
        dialog = SimulateScanDialog(self.winfo_toplevel())
        uid = dialog.get_input()
        if uid and uid.strip():
            self._process_uid(uid.strip())

    def on_show(self):
        """Start the RFID reader and the auto-checkout timer on page open."""
        self._events = self._load_events()
        self._render_events()
        self._run_auto_checkout()
        try:
            self.rfid_controller.start()
            self._poll_card()
        except RuntimeError as error:
            self.reader_hint.configure(text="Помилка запуску RFID-зчитувача",
                                       text_color="#e74c3c")
            print(f"[RFID] {error}")

    def on_hide(self):
        """Stop the RFID reader and the auto-checkout timer on page leave."""
        if self._poll_job is not None:
            self.after_cancel(self._poll_job)
            self._poll_job = None
        if self._auto_checkout_job is not None:
            self.after_cancel(self._auto_checkout_job)
            self._auto_checkout_job = None
        self.rfid_controller.stop()

    def _poll_card(self):
        """Check for a new RFID card."""
        uid = self.rfid_controller.get_card()
        if uid:
            self._process_uid(uid)
        self._poll_job = self.after(100, self._poll_card)