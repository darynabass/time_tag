"""
Modal error dialog.
Shown when a card is unknown or not registered.
"""

import customtkinter as ctk


class ErrorDialog(ctk.CTkToplevel):
    """
    Error dialog.

    Usage:
        ErrorDialog(parent=app, message="Невідома або незареєстрована картка.")
    """

    def __init__(self, parent, message: str):
        super().__init__(parent)

        self.title("Помилка")
        self.geometry("420x280")
        self.resizable(False, False)

        self.transient(parent)
        self.configure(fg_color="#fdf3f3")

        # Icon
        ctk.CTkLabel(
            self,
            text="❌",
            font=ctk.CTkFont(size=54),
        ).pack(pady=(20, 6))

        # Title
        ctk.CTkLabel(
            self,
            text="Помилка",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="#b3261e",
        ).pack()

        # Message text
        ctk.CTkLabel(
            self,
            text=message,
            font=ctk.CTkFont(size=13),
            text_color="#444444",
            wraplength=340,
            justify="center",
        ).pack(pady=(8, 10), padx=30)

        # OK button pinned to the bottom edge
        ctk.CTkButton(
            self,
            text="ОК",
            width=150,
            height=38,
            corner_radius=8,
            fg_color="#b3261e",
            hover_color="#8f1d16",
            command=self.destroy,
        ).pack(side="bottom", pady=(0, 18))

        self._center_on_parent(parent)
        self.wait_visibility()
        self.grab_set()

    def _center_on_parent(self, parent):
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        x = px + (pw - w) // 2
        y = py + (ph - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")