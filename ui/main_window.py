"""
Main application window.
Consists of Sidebar (left) + central area with pages (right).
"""

import customtkinter as ctk

from ui.sidebar import Sidebar
from ui.pages.home_page import HomePage
from ui.pages.reports_page import ReportsPage
from ui.pages.admin_page import AdminPage

from services.controllers.rfid_controller import RFIDController


class MainWindow(ctk.CTk):
    """Main application window."""

    def __init__(self):
        super().__init__()

        self.title("Трекер робочого часу")
        self.geometry("1100x700")
        self.minsize(900, 600)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # RFID Controller
        self.rfid_controller = RFIDController()
        self.current_page = None

        # --- Left sidebar ---
        self.sidebar = Sidebar(self, on_navigate=self._on_navigate)
        self.sidebar.grid(row=0, column=0, sticky="nsw")

        # --- Central area ---
        self.content = ctk.CTkFrame(self, corner_radius=0, fg_color="white")
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        # --- Create all pages once ---
        # They all occupy cell (0,0) stacked on top of each other.
        # Show the required one via tkraise().
        self.pages = {
            "home": HomePage(self.content, self.rfid_controller),
            "reports": ReportsPage(self.content),
            "admin": AdminPage(self.content, self.rfid_controller),
        }
        for page in self.pages.values():
            page.grid(row=0, column=0, sticky="nsew")

        # Home page by default
        self._show_page("home")

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------
    #  Navigation
    # ------------------------------------------------------------------
    def _on_navigate(self, key: str):
        """Called by the sidebar when a navigation button is clicked."""
        if key in self.pages:
            self._show_page(key)
        else:
            print(f"[nav] Невідома сторінка: {key}")

    def _show_page(self, key: str):
        """Raise the requested page to the front."""

        if self.current_page is not None:
            on_hide = getattr(self.current_page, "on_hide", None)
            if callable(on_hide):
                on_hide()

        page = self.pages[key]
        page.tkraise()
        self.current_page = page

        on_show = getattr(page, "on_show", None)
        if callable(on_show):
            on_show()

        print(f"[nav] Показано сторінку: {key}")

    def _on_close(self):
        """Stop the RFID reader before closing the application."""

        if self.current_page is not None:
            on_hide = getattr(self.current_page, "on_hide", None)
            if callable(on_hide):
                on_hide()

        self.destroy()