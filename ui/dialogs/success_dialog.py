"""
Modal success dialog shown after a card scan when the employee is found.
"""

import customtkinter as ctk


class SuccessDialog(ctk.CTkToplevel):
    """
    Success dialog.

    Usage:
        SuccessDialog(
            parent=app,
            name="Іваненко О.С.",
            status="Прихід",
            time="21.04.2025 14:32",
        )
    """

    def __init__(self, parent, name: str, status: str, time: str):
        super().__init__(parent)

        self.title("Успішно")
        self.geometry("420x300")
        self.resizable(False, False)

        # Modal window: blocks interaction with parent until closed
        self.transient(parent)
        self.configure(fg_color="#f4fbf6")

        # Icon
        ctk.CTkLabel(
            self,
            text="✅",
            font=ctk.CTkFont(size=54),
        ).pack(pady=(20, 6))

        # Title
        ctk.CTkLabel(
            self,
            text="Успішно",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="#1f7a3d",
        ).pack()

        # Details block
        details_frame = ctk.CTkFrame(self, fg_color="transparent")
        details_frame.pack(pady=12, padx=30, fill="x")

        self._add_row(details_frame, "Працівник:", name)
        self._add_row(details_frame, "Статус:", status)
        self._add_row(details_frame, "Час:", time)

        # OK button pinned to the bottom edge
        ctk.CTkButton(
            self,
            text="ОК",
            width=150,
            height=38,
            corner_radius=8,
            fg_color="#1f7a3d",
            hover_color="#155c2d",
            command=self.destroy,
        ).pack(side="bottom", pady=(0, 18))

        self._center_on_parent(parent)
        self.wait_visibility()
        self.grab_set()

    def _add_row(self, parent, label: str, value: str):
        """One 'Label: value' row."""
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=3)

        ctk.CTkLabel(
            row,
            text=label,
            width=110,
            anchor="w",
            font=ctk.CTkFont(size=13),
            text_color="#555555",
        ).pack(side="left")

        ctk.CTkLabel(
            row,
            text=value,
            anchor="w",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#222222",
        ).pack(side="left")

    def _center_on_parent(self, parent):
        """Center the dialog relative to the parent window."""
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        x = px + (pw - w) // 2
        y = py + (ph - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")