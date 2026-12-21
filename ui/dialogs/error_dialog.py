"""
Error dialog (SCRUM-6 / SCRUM-5).
Shown when a card is unknown/inactive or an operation is rejected.
Auto-closes after 5 seconds (backlog item 1).
"""

import customtkinter as ctk


class ErrorDialog(ctk.CTkToplevel):
    """Modal error window; auto-closes after 5 seconds."""

    AUTO_CLOSE_MS = 5000

    def __init__(self, parent, message: str):
        super().__init__(parent)

        self.title("Помилка")
        self.geometry("420x320")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.configure(fg_color="#fdf3f3")

        # Drawn status dot (renders on every platform, no broken emoji).
        ctk.CTkLabel(
            self, text="●", font=ctk.CTkFont(size=44), text_color="#b3261e"
        ).pack(pady=(24, 6))

        ctk.CTkLabel(
            self, text="Помилка",
            font=ctk.CTkFont(size=22, weight="bold"), text_color="#b3261e"
        ).pack()

        ctk.CTkLabel(
            self, text=message,
            font=ctk.CTkFont(size=13), text_color="#444444",
            wraplength=340, justify="center"
        ).pack(pady=(10, 12), padx=30)

        ctk.CTkLabel(
            self, text="Вікно закриється автоматично через 5 секунд",
            font=ctk.CTkFont(size=11), text_color="#667085"
        ).pack(pady=(0, 8))

        ctk.CTkButton(
            self, text="ОК", width=140, height=38, corner_radius=8,
            fg_color="#b3261e", hover_color="#8f1d16", command=self.destroy
        ).pack(pady=(0, 18))

        self._center_on_parent(parent)
        self._auto_close_job = self.after(self.AUTO_CLOSE_MS, self.destroy)

    def destroy(self):
        """Cancel the auto-close timer before destroying the window."""
        job = getattr(self, "_auto_close_job", None)
        if job is not None:
            self._auto_close_job = None
            try:
                self.after_cancel(job)
            except Exception:
                pass
        super().destroy()

    def _center_on_parent(self, parent):
        """Center the dialog over its parent window."""
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"{w}x{h}+{px + (pw - w)//2}+{py + (ph - h)//2}")