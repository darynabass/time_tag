"""
Modal dialog for simulating an RFID card scan in test mode.
Anchored and centered relative to the parent window.
"""

import customtkinter as ctk


class SimulateScanDialog(ctk.CTkToplevel):
    """Modal UID input dialog for simulating a card scan."""

    def __init__(self, parent):
        super().__init__(parent)
        self._result: str | None = None

        self.title("Симуляція зчитування")
        self.geometry("420x230")
        self.resizable(False, False)
        self.transient(parent)
        self.configure(fg_color="#ffffff")

        # Title
        ctk.CTkLabel(
            self,
            text="📡  Симуляція зчитування",
            font=ctk.CTkFont(size=17, weight="bold"),
            text_color="#1f2a44",
        ).pack(anchor="w", padx=30, pady=(20, 12))

        # Hint
        ctk.CTkLabel(
            self,
            text="Введіть UID картки (напр. CARD001):",
            font=ctk.CTkFont(size=13),
            text_color="#667085",
        ).pack(anchor="w", padx=30, pady=(0, 5))

        # UID entry
        self._entry = ctk.CTkEntry(
            self,
            placeholder_text="CARD001",
            width=360,
            height=38,
            corner_radius=8,
        )
        self._entry.pack(padx=30)

        # Error label above buttons
        self._error = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="#b3261e",
        )
        self._error.pack(pady=(6, 0))

        # Bottom buttons (packed first so they stay at the very bottom)
        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(side="bottom", fill="x", padx=30, pady=(10, 16))

        ctk.CTkButton(
            buttons,
            text="Скасувати",
            width=160,
            height=38,
            corner_radius=8,
            fg_color="#e1e7f0",
            hover_color="#d0d8e5",
            text_color="#1f2a44",
            command=self._on_cancel,
        ).pack(side="left")

        ctk.CTkButton(
            buttons,
            text="ОК",
            width=160,
            height=38,
            corner_radius=8,
            command=self._on_ok,
        ).pack(side="right")

        # Keyboard bindings
        self.bind("<Return>", lambda _e: self._on_ok())
        self.bind("<KP_Enter>", lambda _e: self._on_ok())
        self.bind("<Escape>", lambda _e: self._on_cancel())

        self._center_on_parent(parent)
        self._entry.focus_set()
        self.grab_set()

    def _on_ok(self):
        uid = self._entry.get().strip()
        if not uid:
            self._error.configure(text="Введіть UID картки.")
            return
        self._result = uid
        self.destroy()

    def _on_cancel(self):
        self._result = None
        self.destroy()

    def get_input(self) -> str | None:
        """Block until the dialog is closed and return the entered UID."""
        self.wait_window()
        return self._result

    def _center_on_parent(self, parent):
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"{w}x{h}+{px + (pw - w)//2}+{py + (ph - h)//2}")