"""Controller of the "Reports" page: connects the UI with the report logic."""

from __future__ import annotations

from pathlib import Path

from reports.report import ReportError, count_rows_by_month, export_to_excel, get_report_rows


class ReportsController:
    """Loads attendance records and saves a monthly report to an Excel file."""

    def __init__(self, db_path: str | Path | None = None):
        self._db_path = db_path
        self.rows: list[dict] = []

    def load(self) -> list[dict]:
        """Read the current records from the database (sorted by date and time)."""
        self.rows = get_report_rows(self._db_path)
        return self.rows

    def periods(self) -> dict[tuple[int, int], int]:
        """Return {(year, month): number of records} for the loaded records."""
        return count_rows_by_month(self.rows)

    def export(self, file_path: str | Path,
               year: int | None = None, month: int | None = None) -> str:
        """Save the loaded records to an Excel file.

        Args:
            file_path: where to save the file.
            year, month: when both are given, only that month is exported.

        Raises:
            ReportError: if there is no data or the file cannot be saved.
        """
        if not self.rows:
            raise ReportError("Немає даних для експорту.")
        period = (year, month) if year is not None and month is not None else None
        return export_to_excel(self.rows, file_path, period)
