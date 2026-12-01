
"""SCRUM-6 and SCRUM-11: employee attendance and work schedule control.

This module registers employee check-ins and check-outs using RFID cards.
It also detects late arrivals and early departures according to the
work schedule defined in reports.report.
"""

from __future__ import annotations

from datetime import datetime, time
from pathlib import Path
import sqlite3

from reports.report import WORK_END, WORK_START


class AttendanceError(ValueError):
    """Raised when an attendance operation cannot be completed."""


class AttendanceService:
    """Manage daily attendance records and schedule deviations."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        """Initialize the service using the application's SQLite database.

        Args:
            db_path: Optional path to a database file.
        """
        project_root = Path(__file__).resolve().parent.parent
        self.db_path = (
            Path(db_path).expanduser().resolve()
            if db_path is not None
            else project_root / "TimeTag.db"
        )

        if not self.db_path.is_file():
            raise AttendanceError(
                f"Базу даних не знайдено: {self.db_path}"
            )

    def _connect(self) -> sqlite3.Connection:
        """Create a database connection with foreign keys enabled."""
        connection = sqlite3.connect(str(self.db_path), timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def process_card(
        self,
        card_uid: str,
        scanned_at: datetime | None = None,
    ) -> dict:
        """Register an employee's arrival or departure.

        The first scan of the day registers check-in. The second scan
        registers check-out. Further scans are rejected.

        Args:
            card_uid: UID read from the RFID card.
            scanned_at: Optional scan timestamp, useful for testing.

        Returns:
            dict: Employee, event, time and schedule deviation details.

        Raises:
            AttendanceError: If the card or employee is invalid,
                or the daily attendance record is already complete.
        """
        if not isinstance(card_uid, str) or not card_uid.strip():
            raise AttendanceError("UID картки не може бути порожнім.")

        uid = card_uid.strip()
        scan_time = scanned_at or datetime.now()
        work_date = scan_time.strftime("%Y-%m-%d")
        time_value = scan_time.strftime("%H:%M:%S")

        connection = self._connect()

        try:
            connection.execute("BEGIN IMMEDIATE")

            employee = connection.execute(
                """
                SELECT e.id, e.full_name, e.status AS employee_status,
                       t.status AS card_status
                FROM rfid_tags AS t
                JOIN employees AS e ON e.id = t.employee_id
                WHERE UPPER(t.card_uid) = UPPER(?)
                """,
                (uid,),
            ).fetchone()

            if employee is None:
                raise AttendanceError(
                    "Картку не зареєстровано в системі."
                )

            if employee["employee_status"] != "active":
                raise AttendanceError(
                    "Обліковий запис працівника неактивний."
                )

            if employee["card_status"] != "active":
                raise AttendanceError(
                    "Ця RFID-картка неактивна."
                )

            employee_id = employee["id"]

            attendance = connection.execute(
                """
                SELECT id, check_in, check_out
                FROM attendance
                WHERE employee_id = ? AND work_date = ?
                """,
                (employee_id, work_date),
            ).fetchone()

            deviation = None
            deviation_minutes = 0

            if attendance is None:
                connection.execute(
                    """
                    INSERT INTO attendance
                        (employee_id, work_date, check_in)
                    VALUES (?, ?, ?)
                    """,
                    (employee_id, work_date, time_value),
                )

                connection.execute(
                    """
                    UPDATE employees
                    SET work_status = 'present'
                    WHERE id = ?
                    """,
                    (employee_id,),
                )

                event = "Прихід"

                if scan_time.time() > WORK_START:
                    deviation = "Запізнення"
                    deviation_minutes = self._minutes_between(
                        WORK_START, scan_time.time()
                    )

            else:
                if attendance["check_out"] is not None:
                    raise AttendanceError(
                        "Прихід і вихід за сьогодні вже зареєстровані."
                    )

                if attendance["check_in"] is None:
                    raise AttendanceError(
                        "У записі відвідування відсутній час приходу."
                    )

                connection.execute(
                    """
                    UPDATE attendance
                    SET check_out = ?
                    WHERE id = ?
                    """,
                    (time_value, attendance["id"]),
                )

                connection.execute(
                    """
                    UPDATE employees
                    SET work_status = 'absent'
                    WHERE id = ?
                    """,
                    (employee_id,),
                )

                event = "Вихід"

                if scan_time.time() < WORK_END:
                    deviation = "Ранній вихід"
                    deviation_minutes = self._minutes_between(
                        scan_time.time(), WORK_END
                    )

            connection.commit()

            display_status = event
            if deviation:
                display_status += (
                    f" · {deviation}: {deviation_minutes} хв"
                )

            return {
                "employee_id": employee_id,
                "name": employee["full_name"],
                "event": event,
                "status": display_status,
                "time": scan_time.strftime("%d.%m.%Y %H:%M:%S"),
                "work_date": work_date,
                "deviation": deviation,
                "deviation_minutes": deviation_minutes,
            }

        except sqlite3.Error as error:
            connection.rollback()
            raise AttendanceError(
                "Не вдалося зберегти відвідування в базі даних."
            ) from error

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    @staticmethod
    def _minutes_between(start: time, end: time) -> int:
        """Calculate the number of whole minutes between two times."""
        start_minutes = start.hour * 60 + start.minute
        end_minutes = end.hour * 60 + end.minute
        return max(0, end_minutes - start_minutes)

    def get_recent_events(self, limit: int = 5) -> list[dict]:
        """Return the latest arrival and departure events.

        Args:
            limit: Maximum number of events to return.

        Returns:
            list[dict]: Events ordered from newest to oldest.
        """
        if type(limit) is not int or limit < 1:
            raise AttendanceError("Кількість подій повинна бути додатною.")

        connection = self._connect()

        try:
            rows = connection.execute(
                """
                SELECT e.full_name, a.work_date,
                       a.check_in, a.check_out
                FROM attendance AS a
                JOIN employees AS e ON e.id = a.employee_id
                ORDER BY a.work_date DESC, a.id DESC
                """
            ).fetchall()

            events = []

            for row in rows:
                for event, event_time in (
                    ("Вихід", row["check_out"]),
                    ("Прихід", row["check_in"]),
                ):
                    if event_time:
                        try:
                            parsed = datetime.fromisoformat(
                                f"{row['work_date']} {event_time}"
                            )
                            display_time = parsed.strftime(
                                "%d.%m.%Y %H:%M"
                            )
                        except ValueError:
                            display_time = (
                                f"{row['work_date']} {event_time}"
                            )

                        events.append({
                            "name": row["full_name"],
                            "status": event,
                            "time": display_time,
                        })

                        if len(events) >= limit:
                            return events

            return events

        except sqlite3.Error as error:
            raise AttendanceError(
                "Не вдалося отримати історію відвідувань."
            ) from error

        finally:
            connection.close()
