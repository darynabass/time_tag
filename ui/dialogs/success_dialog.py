"""
Success dialog (SCRUM-6).
Shown after a card scan or manual note registers successfully.
Auto-closes after 5 seconds (backlog item 1).
"""

import customtkinter as ctk


class SuccessDialog(ctk.CTkToplevel):
    """Modal success window; auto-closes after 5 seconds."""

    AUTO_CLOSE_MS = 5000

    def __init__(self, parent, name: str, status: str, time: str):
        super().__init__(parent)

        self.title("Успішно")
        self.geometry("420x360")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.configure(fg_color="#f4fbf6")

        # Drawn status dot (renders on every platform, no broken emoji).
        ctk.CTkLabel(
            self, text="●", font=ctk.CTkFont(size=44), text_color="#1f7a3d"
        ).pack(pady=(24, 6))

        ctk.CTkLabel(
            self, text="Успішно",
            font=ctk.CTkFont(size=22, weight="bold"), text_color="#1f7a3d"
        ).pack()

        details = ctk.CTkFrame(self, fg_color="transparent")
        details.pack(pady=14, padx=30, fill="x")
        self._add_row(details, "Працівник:", name)
        self._add_row(details, "Статус:", status)
        self._add_row(details, "Час:", time)

        ctk.CTkLabel(
            self, text="Вікно закриється автоматично через 5 секунд",
            font=ctk.CTkFont(size=11), text_color="#667085"
        ).pack(pady=(0, 8))

        ctk.CTkButton(
            self, text="ОК", width=140, height=38, corner_radius=8,
            fg_color="#1f7a3d", hover_color="#155c2d", command=self.destroy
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

    def _add_row(self, parent, label: str, value: str):
        """One 'label: value' row in the details block."""
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=3)
        ctk.CTkLabel(
            row, text=label, width=110, anchor="w",
            font=ctk.CTkFont(size=13), text_color="#555555"
        ).pack(side="left")
        ctk.CTkLabel(
            row, text=value, anchor="w",
            font=ctk.CTkFont(size=13, weight="bold"), text_color="#222222"
        ).pack(side="left")

    def _center_on_parent(self, parent):
        """Center the dialog over its parent window."""
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"{w}x{h}+{px + (pw - w)//2}+{py + (ph - h)//2}")