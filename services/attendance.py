"""SCRUM-6 and SCRUM-11: employee attendance and work schedule control.

This module registers employee check-ins and check-outs using RFID cards.
It also detects late arrivals and early departures according to the
work schedule defined in reports.report.
"""

from __future__ import annotations

from datetime import date, datetime, time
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

    @staticmethod
    def _validate_uid(card_uid: str) -> str:
        """Reject empty / non-string card UIDs."""
        if not isinstance(card_uid, str) or not card_uid.strip():
            raise AttendanceError("UID картки не може бути порожнім.")
        return card_uid.strip()

    @staticmethod
    def _load_employee(connection: sqlite3.Connection, uid: str):
        """Resolve an active employee + active card, or raise a user-safe error."""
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
            raise AttendanceError("Картку не зареєстровано в системі.")
        if employee["employee_status"] != "active":
            raise AttendanceError("Обліковий запис працівника неактивний.")
        if employee["card_status"] != "active":
            raise AttendanceError("Ця RFID-картка неактивна.")
        return employee

    @staticmethod
    def _load_attendance(connection: sqlite3.Connection, employee_id: int, work_date: str):
        """Return the single attendance row for an employee on a date."""
        return connection.execute(
            """
            SELECT id, check_in, check_out
            FROM attendance
            WHERE employee_id = ? AND work_date = ?
            """,
            (employee_id, work_date),
        ).fetchone()

    def _deviation_for(self, event: str, at: time) -> tuple:
        """Return (deviation_label, minutes) for an event at a given time."""
        if event == "Прихід" and at > WORK_START:
            return "Запізнення", self._minutes_between(WORK_START, at)
        if event == "Вихід" and at < WORK_END:
            return "Ранній вихід", self._minutes_between(at, WORK_END)
        return None, 0

    def process_card(
        self,
        card_uid: str,
        scanned_at: datetime | None = None,
    ) -> dict:
        """Register an employee's arrival or departure (writes to the DB).

        The first scan of the day registers check-in. The second scan
        registers check-out. Further scans are rejected.
        """
        uid = self._validate_uid(card_uid)
        scan_time = scanned_at or datetime.now()
        work_date = scan_time.strftime("%Y-%m-%d")
        time_value = scan_time.strftime("%H:%M:%S")

        connection = self._connect()

        try:
            connection.execute("BEGIN IMMEDIATE")

            employee = self._load_employee(connection, uid)
            employee_id = employee["id"]
            attendance = self._load_attendance(connection, employee_id, work_date)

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

            deviation, deviation_minutes = self._deviation_for(event, scan_time.time())
            connection.commit()
            return self._result(employee_id, employee["full_name"], event,
                                scan_time, work_date, deviation, deviation_minutes)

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

    def preview_card(
        self,
        card_uid: str,
        scanned_at: datetime | None = None,
    ) -> dict:
        """Read-only preview of what a scan would register (no DB writes).

        Used by the UI to ask for confirmation BEFORE an early check-out
        is actually written (backlog item 1). The returned dict carries
        ``needs_confirmation`` = True for an early check-out.
        """
        uid = self._validate_uid(card_uid)
        scan_time = scanned_at or datetime.now()
        work_date = scan_time.strftime("%Y-%m-%d")

        connection = self._connect()
        try:
            employee = self._load_employee(connection, uid)
            attendance = self._load_attendance(connection, employee["id"], work_date)
            if attendance is None:
                event = "Прихід"
            else:
                if attendance["check_out"] is not None:
                    raise AttendanceError(
                        "Прихід і вихід за сьогодні вже зареєстровані."
                    )
                if attendance["check_in"] is None:
                    raise AttendanceError(
                        "У записі відвідування відсутній час приходу."
                    )
                event = "Вихід"
            deviation, deviation_minutes = self._deviation_for(event, scan_time.time())
            result = self._result(employee["id"], employee["full_name"], event,
                                  scan_time, work_date, deviation, deviation_minutes)
            result["needs_confirmation"] = (
                event == "Вихід" and deviation == "Ранній вихід"
            )
            return result
        except sqlite3.Error as error:
            raise AttendanceError(
                "Не вдалося прочитати відвідування з бази даних."
            ) from error
        finally:
            connection.close()

    def auto_checkout_open_records(self, now: datetime | None = None) -> list[dict]:
        """Close forgotten open records at the end of the work day (item 1).

        Past days are closed at WORK_END of that day; today is closed only
        once the current time reaches WORK_END. After closing, the current
        presence (work_status) is recomputed from today's open records, so
        an employee who is still checked in today stays 'present'.
        """
        now = now or datetime.now()
        today = now.strftime("%Y-%m-%d")
        close_value = WORK_END.strftime("%H:%M:%S")
        closed: list[dict] = []

        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            rows = connection.execute(
                """
                SELECT a.id, a.employee_id, a.work_date, e.full_name
                FROM attendance AS a
                JOIN employees AS e ON e.id = a.employee_id
                WHERE a.check_in IS NOT NULL AND a.check_out IS NULL
                """
            ).fetchall()
            for row in rows:
                work_date = row["work_date"]
                if work_date == today and now.time() < WORK_END:
                    continue
                if work_date > today:
                    continue
                connection.execute(
                    "UPDATE attendance SET check_out = ? WHERE id = ?",
                    (close_value, row["id"]),
                )
                closed.append({
                    "employee_id": row["employee_id"],
                    "name": row["full_name"],
                    "event": "Вихід",
                    "status": "Вихід · авто",
                    "time": f"{work_date} {WORK_END.strftime('%H:%M')}",
                    "work_date": work_date,
                    "deviation": None,
                    "deviation_minutes": 0,
                    "auto": True,
                })

            # Recompute current presence from today's open records so that
            # closing a past day never marks a still-present employee absent.
            connection.execute(
                """
                UPDATE employees
                SET work_status = CASE
                    WHEN EXISTS (
                        SELECT 1 FROM attendance AS a
                        WHERE a.employee_id = employees.id
                          AND a.work_date = ?
                          AND a.check_in IS NOT NULL AND a.check_out IS NULL
                    ) THEN 'present' ELSE 'absent' END
                """,
                (today,),
            )
            connection.commit()
            return closed
        except sqlite3.Error as error:
            connection.rollback()
            raise AttendanceError(
                "Не вдалося закрити відкриті записи відвідувань."
            ) from error
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def peek_manual_event(self, employee_id: int, work_date) -> str:
        """Read-only: which event a manual note would create on a date (item 6).

        Returns "Прихід" or "Вихід"; raises if the day is already complete.
        """
        if type(employee_id) is not int or employee_id < 1:
            raise AttendanceError("ID працівника має бути додатним цілим числом.")
        if isinstance(work_date, date):
            work_date = work_date.strftime("%Y-%m-%d")
        connection = self._connect()
        try:
            employee = connection.execute(
                "SELECT id, status FROM employees WHERE id = ?", (employee_id,)
            ).fetchone()
            if employee is None:
                raise AttendanceError(f"Працівника з ID {employee_id} не знайдено.")
            if employee["status"] != "active":
                raise AttendanceError("Обліковий запис працівника неактивний.")
            attendance = self._load_attendance(connection, employee_id, work_date)
            if attendance is None:
                return "Прихід"
            if attendance["check_out"] is not None:
                raise AttendanceError("Запис за цю дату вже повний.")
            return "Вихід"
        except sqlite3.Error as error:
            raise AttendanceError(
                "Не вдалося прочитати відвідування з бази даних."
            ) from error
        finally:
            connection.close()

    def manual_note(self, employee_id: int, when: datetime) -> dict:
        """Write a manual check-in/check-out; event type is automatic (item 6).

        Future timestamps are rejected. The event type is derived from the
        existing record for that date (no record -> check-in, open record ->
        check-out, complete record -> error).
        """
        if type(employee_id) is not int or employee_id < 1:
            raise AttendanceError("ID працівника має бути додатним цілим числом.")
        if not isinstance(when, datetime):
            raise AttendanceError("Дата та час повинні бути коректними.")
        now = datetime.now()
        if when > now:
            raise AttendanceError("Не можна обрати час у майбутньому.")
        work_date = when.strftime("%Y-%m-%d")
        time_value = when.strftime("%H:%M:%S")
        today = now.strftime("%Y-%m-%d")

        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            employee = connection.execute(
                "SELECT id, full_name, status FROM employees WHERE id = ?",
                (employee_id,),
            ).fetchone()
            if employee is None:
                raise AttendanceError(f"Працівника з ID {employee_id} не знайдено.")
            if employee["status"] != "active":
                raise AttendanceError("Обліковий запис працівника неактивний.")
            attendance = self._load_attendance(connection, employee_id, work_date)
            if attendance is None:
                connection.execute(
                    """
                    INSERT INTO attendance
                        (employee_id, work_date, check_in)
                    VALUES (?, ?, ?)
                    """,
                    (employee_id, work_date, time_value),
                )
                event = "Прихід"
                if work_date == today:
                    connection.execute(
                        "UPDATE employees SET work_status = 'present' WHERE id = ?",
                        (employee_id,),
                    )
            else:
                if attendance["check_out"] is not None:
                    raise AttendanceError("Запис за цю дату вже повний.")
                if attendance["check_in"] is None:
                    raise AttendanceError(
                        "У записі відвідування відсутній час приходу."
                    )
                connection.execute(
                    "UPDATE attendance SET check_out = ? WHERE id = ?",
                    (time_value, attendance["id"]),
                )
                event = "Вихід"
                if work_date == today:
                    connection.execute(
                        "UPDATE employees SET work_status = 'absent' WHERE id = ?",
                        (employee_id,),
                    )
            deviation, deviation_minutes = self._deviation_for(event, when.time())
            connection.commit()
            return self._result(employee_id, employee["full_name"], event,
                                when, work_date, deviation, deviation_minutes)
        except sqlite3.Error as error:
            connection.rollback()
            raise AttendanceError("Не вдалося зберегти ручну відмітку.") from error
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _result(employee_id, name, event, when, work_date, deviation, deviation_minutes) -> dict:
        """Build the common result dict returned to the UI."""
        display_status = event
        if deviation:
            display_status += f" · {deviation}: {deviation_minutes} хв"
        return {
            "employee_id": employee_id,
            "name": name,
            "event": event,
            "status": display_status,
            "time": when.strftime("%d.%m.%Y %H:%M:%S"),
            "work_date": work_date,
            "deviation": deviation,
            "deviation_minutes": deviation_minutes,
        }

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