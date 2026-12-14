"""
"Reports" page.
Shows attendance records from the database (sorted by date and time) and
creates a monthly Excel report for the month and year chosen in a dialog.
"""

from tkinter import filedialog, ttk

import customtkinter as ctk

from reports.report import (
    MONTH_NAMES,
    REPORT_HEADERS,
    ReportError,
    default_report_filename,
)
from services.controllers.reports_controller import ReportsController
from ui.dialogs.error_dialog import ErrorDialog
from ui.dialogs.report_period_dialog import ReportPeriodDialog


class ReportsPage(ctk.CTkFrame):
    """Attendance reports page."""

    COLUMNS = ("date", "name", "check_in", "check_out", "hours")
    COLUMN_WIDTHS = (110, 260, 95, 95, 135)

    def __init__(self, master, controller=None):
        super().__init__(master, corner_radius=0, fg_color="white")

        self._controller = controller or ReportsController()

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=0)
        self.grid_rowconfigure(3, weight=0)
        self.grid_rowconfigure(4, weight=0)

        self._configure_style()

        # ---- Header ----
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=40, pady=(30, 18))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Звіти відвідувань",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="#1f2a44",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            header,
            text="Перегляд даних і створення звітів про робочий час",
            font=ctk.CTkFont(size=13),
            text_color="#667085",
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        # ---- Table container ----
        table_frame = ctk.CTkFrame(
            self,
            fg_color="#ffffff",
            corner_radius=12,
            border_width=1,
            border_color="#e1e7f0",
        )
        table_frame.grid(row=1, column=0, sticky="nsew", padx=40, pady=(0, 8))
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)

        self._tree = ttk.Treeview(
            table_frame,
            columns=self.COLUMNS,
            show="headings",
            style="Reports.Treeview",
            selectmode="browse",
        )

        # Configure headings and column alignment
        column_config = (
            ("date", REPORT_HEADERS[0], self.COLUMN_WIDTHS[0], "center"),
            ("name", REPORT_HEADERS[1], self.COLUMN_WIDTHS[1], "w"),
            ("check_in", REPORT_HEADERS[2], self.COLUMN_WIDTHS[2], "center"),
            ("check_out", REPORT_HEADERS[3], self.COLUMN_WIDTHS[3], "center"),
            ("hours", REPORT_HEADERS[4], self.COLUMN_WIDTHS[4], "center"),
        )
        for key, title, width, anchor in column_config:
            self._tree.heading(key, text=title, anchor=anchor)
            self._tree.column(key, width=width, anchor=anchor, stretch=True)

        # Alternating row colors
        self._tree.tag_configure("odd", background="#f7f9fc")
        self._tree.tag_configure("even", background="#ffffff")

        scrollbar = ctk.CTkScrollbar(table_frame, command=self._tree.yview)
        self._tree.configure(yscrollcommand=scrollbar.set)

        self._tree.grid(row=0, column=0, sticky="nsew", padx=(10, 0), pady=10)
        scrollbar.grid(row=0, column=1, sticky="ns", padx=(4, 10), pady=10)

        # ---- Status line under the table ----
        self._status = ctk.CTkLabel(
            self,
            text="",
            anchor="w",
            font=ctk.CTkFont(size=12),
            text_color="#667085",
        )
        self._status.grid(row=2, column=0, sticky="ew", padx=40, pady=(0, 10))

        # ---- Action buttons ----
        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.grid(row=3, column=0, sticky="ew", padx=40, pady=(0, 8))

        ctk.CTkButton(
            actions,
            text="📊  Створити звіт",
            width=180,
            height=40,
            corner_radius=10,
            command=self._on_create_report,
        ).pack(side="left")

        ctk.CTkButton(
            actions,
            text="🔄  Оновити",
            width=140,
            height=40,
            corner_radius=10,
            fg_color="#e1e7f0",
            hover_color="#d0d8e5",
            text_color="#1f2a44",
            command=self._on_refresh,
        ).pack(side="left", padx=(10, 0))

        # ---- Hint comment under buttons ----
        ctk.CTkLabel(
            self,
            text="Кнопка «Оновити» перечитує дані з бази. Записи додаються автоматично після сканування картки.",
            anchor="w",
            font=ctk.CTkFont(size=11),
            text_color="#8a94a6",
        ).grid(row=4, column=0, sticky="ew", padx=40, pady=(0, 24))

    # ------------------------------------------------------------------
    #  Table styling
    # ------------------------------------------------------------------
    @staticmethod
    def _configure_style():
        """Apply polished styling for the reports table."""
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Reports.Treeview",
            background="#ffffff",
            fieldbackground="#ffffff",
            foreground="#1f2a44",
            borderwidth=0,
            relief="flat",
            rowheight=38,
            font=("Segoe UI", 11),
        )
        style.configure(
            "Reports.Treeview.Heading",
            background="#eef3fa",
            foreground="#1f2a44",
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            padding=(10, 10),
            borderwidth=0,
        )
        style.map(
            "Reports.Treeview",
            background=[("selected", "#dbe7ff")],
            foreground=[("selected", "#1f2a44")],
        )
        style.map(
            "Reports.Treeview.Heading",
            background=[("active", "#dbe7ff")],
        )
        # Remove default dotted focus border for a cleaner look
        style.layout(
            "Reports.Treeview",
            [("Reports.Treeview.treearea", {"sticky": "nswe"})],
        )

    # ------------------------------------------------------------------
    #  Data
    # ------------------------------------------------------------------
    def on_show(self):
        """Called by the main window every time the page is opened."""
        self.refresh()

    def refresh(self) -> bool:
        """Reload records from the database and redraw the table.

        Returns:
            True if the records were loaded, False if an error was shown.
        """
        try:
            rows = self._controller.load()
        except ReportError as exc:
            self._fill_table([])
            self._set_status("", success=False)
            ErrorDialog(self.winfo_toplevel(), str(exc))
            return False

        self._fill_table(rows)
        if rows:
            self._set_status(f"Записів: {len(rows)}", success=False)
        else:
            self._set_status("Записів відвідування ще немає.", success=False)
        return True

    def _fill_table(self, rows):
        """Insert rows into the table with alternating row colors."""
        self._tree.delete(*self._tree.get_children())
        for index, row in enumerate(rows):
            tag = "odd" if index % 2 else "even"
            self._tree.insert(
                "",
                "end",
                values=(
                    row["date"],
                    row["name"],
                    row["check_in"],
                    row["check_out"],
                    row["hours"],
                ),
                tags=(tag,),
            )

    def _set_status(self, text: str, success: bool):
        self._status.configure(
            text=text,
            text_color="#1f7a3d" if success else "#667085",
        )

    # ------------------------------------------------------------------
    #  Buttons
    # ------------------------------------------------------------------
    def _on_refresh(self):
        self.refresh()

    def _on_create_report(self):
        """Ask for a month and a year, then create the report for that month."""
        # Reload first so the dialog offers months that are up to date.
        if not self.refresh():
            return

        periods = self._controller.periods()
        if not periods:
            ErrorDialog(self.winfo_toplevel(), "Немає даних для звіту.")
            return

        ReportPeriodDialog(
            self.winfo_toplevel(),
            periods,
            on_confirm=self._create_report,
        )

    def _create_report(self, year: int, month: int):
        """Ask where to save the file and export the chosen month."""
        path = filedialog.asksaveasfilename(
            parent=self.winfo_toplevel(),
            title="Зберегти звіт",
            defaultextension=".xlsx",
            filetypes=[("Файл Excel", "*.xlsx")],
            initialfile=default_report_filename(year, month),
        )
        if not path:  # the file dialog was closed without choosing a file
            return

        try:
            saved_path = self._controller.export(path, year, month)
        except ReportError as exc:
            ErrorDialog(self.winfo_toplevel(), str(exc))
            return

        self._set_status(
            f"Звіт за {MONTH_NAMES[month]} {year} збережено: {saved_path}",
            success=True,
        )