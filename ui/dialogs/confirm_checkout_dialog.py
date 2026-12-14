"""
Діалог підтвердження виходу з роботи.
Показується, коли працівник сканує картку на вихід раніше 18:00.
"""

import customtkinter as ctk


class ConfirmCheckoutDialog(ctk.CTkToplevel):
    """
    Модальне вікно підтвердження виходу.

    Використання:
        ConfirmCheckoutDialog(
            parent=app,
            name="Іваненко О.С.",
            on_confirm=callback,
        )
    """

    def __init__(self, parent, name: str, on_confirm):
        super().__init__(parent)
        self._on_confirm = on_confirm

        self.title("Підтвердження виходу")
        self.geometry("420x280")
        self.resizable(False, False)

        self.transient(parent)
        self.grab_set()
        self.configure(fg_color="#fff8e1")

        # --- Іконка ---
        ctk.CTkLabel(
            self,
            text="⏰",
            font=ctk.CTkFont(size=52),
        ).pack(pady=(22, 8))

        # --- Заголовок ---
        ctk.CTkLabel(
            self,
            text="Підтвердити вихід з роботи?",
            font=ctk.CTkFont(size=19, weight="bold"),
            text_color="#1f2a44",
        ).pack()

        # --- Деталі ---
        ctk.CTkLabel(
            self,
            text=f"{name}\nВи виходите раніше 18:00.",
            font=ctk.CTkFont(size=13),
            text_color="#555555",
            justify="center",
        ).pack(pady=(8, 4))

        # --- Кнопки (притиснуті до низу) ---
        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.pack(side="bottom", fill="x", padx=30, pady=(10, 20))

        ctk.CTkButton(
            buttons,
            text="Скасувати",
            width=165,
            height=40,
            corner_radius=8,
            fg_color="#e1e7f0",
            hover_color="#d0d8e5",
            text_color="#1f2a44",
            command=self.destroy,
        ).pack(side="left")

        ctk.CTkButton(
            buttons,
            text="Підтвердити",
            width=165,
            height=40,
            corner_radius=8,
            command=self._confirm,
        ).pack(side="right")

        self._center_on_parent(parent)

    def _confirm(self):
        """Закриває діалог і викликає callback підтвердження."""
        self.destroy()
        if callable(self._on_confirm):
            self._on_confirm()

    def _center_on_parent(self, parent):
        self.update_idletasks()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_x(), parent.winfo_y()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"{w}x{h}+{px + (pw - w)//2}+{py + (ph - h)//2}")