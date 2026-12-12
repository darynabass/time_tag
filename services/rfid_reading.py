"""
Direct RFID reading through the vendor-defined HID interface.

The reader receives card UIDs directly from MI_01,
without using keyboard emulation.
"""

import queue
import threading
import time

import hid


class RFIDReading:
    """Read RFID card UIDs through the vendor-defined HID interface."""

    VID = 0x1A86
    PID = 0x2366

    USAGE_PAGE = 0xFF00
    USAGE = 0x01

    REPORT_HEADER = bytes([0x10, 0x00, 0x00, 0x05])
    UID_START = 4
    UID_LENGTH = 5

    def __init__(self) -> None:
        """Initialize the RFID reader."""
        self.cards = queue.Queue()
        self.running = False

        self._stop_event = threading.Event()
        self._thread = None
        self.error = None

    def start(self) -> None:
        """Start the RFID reading thread."""
        if self.running:
            return

        self._stop_event.clear()
        self.error = None

        self._thread = threading.Thread(
            target=self._read_loop,
            daemon=True
        )
        self._thread.start()

    def _find_vendor_interface(self):
        """Find the vendor-defined HID interface."""
        devices = hid.enumerate(self.VID, self.PID)

        for device in devices:
            if (
                device.get("usage_page") == self.USAGE_PAGE
                and device.get("usage") == self.USAGE
            ):
                return device

        raise RuntimeError(
            "Vendor-defined RFID interface (MI_01) not found."
        )

    def _read_loop(self) -> None:
        """Read HID reports and extract card UIDs."""
        reader = hid.device()

        try:
            device_info = self._find_vendor_interface()

            reader.open_path(device_info["path"])
            reader.set_nonblocking(0)

            self.running = True

            print("RFID reader started through HID MI_01.")

            last_uid = None
            last_scan_time = 0.0

            while not self._stop_event.is_set():
                report = reader.read(64, timeout_ms=100)

                if not report:
                    continue

                report = bytes(report)

                if len(report) < self.UID_START + self.UID_LENGTH:
                    continue

                if report[:4] != self.REPORT_HEADER:
                    continue

                uid_bytes = report[
                    self.UID_START:
                    self.UID_START + self.UID_LENGTH
                ]

                uid = uid_bytes.hex().upper()

                if not uid or not any(uid_bytes):
                    continue

                current_time = time.monotonic()

                # Ignore an identical report received immediately again.
                if (
                    uid == last_uid
                    and current_time - last_scan_time < 1.0
                ):
                    continue

                last_uid = uid
                last_scan_time = current_time

                self.cards.put(uid)

                print(f"RFID card detected: {uid}")

        except Exception as exc:
            self.error = str(exc)
            print(f"RFID reader error: {exc}")

        finally:
            self.running = False
            reader.close()
            print("RFID reader stopped.")

    def get_card(self, timeout: float = 0) -> str | None:
        """Return the next scanned card UID."""
        try:
            return self.cards.get(timeout=timeout)
        except queue.Empty:
            return None

    def stop(self) -> None:
        """Stop the RFID reading thread."""
        self._stop_event.set()

        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2)

        self.running = False
