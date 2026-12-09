"""
Infrastructure Guardian
Persistent event logging.

Provides severity-based event logging,
automatic log rotation, timestamps,
and recent event retrieval.
"""

import os
import time
import config


class EventLogger:
    """Manage persistent application event records."""

    LEVELS = (
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL"
    )

    def __init__(self):

        self.start_time = time.ticks_ms()
        self.last_tick = self.start_time
        self.uptime_ms = 0

        self.last_error = None
        self.events_written = 0
        self.rotation_count = 0

        self.clock_synced = False

    def set_clock_synced(self, synced=True):
        """Record whether the RTC has been synchronized."""

        self.clock_synced = bool(synced)

    def update_uptime(self):
        """Accumulate uptime across timer rollovers."""

        now = time.ticks_ms()

        self.uptime_ms += time.ticks_diff(
            now, self.last_tick
        )

        self.last_tick = now

    def get_timestamp(self):
        """Return a timestamp or unsynchronized marker."""

        if not self.clock_synced:
            return "UNSYNCED"

        current = time.localtime()

        return (
            "%04d-%02d-%02dT%02d:%02d:%02dZ"
            % (
                current[0],
                current[1],
                current[2],
                current[3],
                current[4],
                current[5]
            )
        )

    def get_uptime(self):
        """Return elapsed application uptime in seconds."""

        self.update_uptime()

        return self.uptime_ms // 1000

    def get_file_size(self, filename):
        """Return file size or zero if file is absent."""

        try:
            return os.stat(filename)[6]

        except OSError as error:
            if error.args[0] == 2:
                return 0

            raise

    def rotate_if_needed(self, incoming_bytes):
        """Rotate the active log before exceeding its limit."""

        current_size = self.get_file_size(
            config.LOG_FILE
        )

        if (
            current_size + incoming_bytes
            <= config.LOG_MAX_BYTES
        ):
            return

        # Remove the previous backup if it exists.
        try:
            os.remove(config.LOG_BACKUP_FILE)

        except OSError as error:
            if error.args[0] != 2:
                raise

        # Rename the active log.
        os.rename(
            config.LOG_FILE,
            config.LOG_BACKUP_FILE
        )

        self.rotation_count += 1

        print("LOG: Rotation completed")

    def log(self, level, source, message):
        """Write an event to console and persistent storage."""

        level = str(level).upper()

        if level not in self.LEVELS:
            level = "INFO"

        # Prevent multiline records and delimiter injection.
        source = str(source).replace(
            "\n", " "
        ).replace(
            "\r", " "
        ).replace("|", "/")[:32]

        message = str(message).replace(
            "\n", " "
        ).replace(
            "\r", " "
        ).replace("|", "/")[:256]

        record = (
            "%s | UP:%ds | %s | %s | %s"
            % (
                self.get_timestamp(),
                self.get_uptime(),
                level,
                source,
                message
            )
        )

        print(record)

        try:
            data = (record + "\n").encode("utf-8")

            if len(data) > config.LOG_MAX_BYTES:
                raise ValueError("Log record exceeds limit")

            self.rotate_if_needed(len(data))

            with open(config.LOG_FILE, "ab") as file:
                file.write(data)

            self.events_written += 1
            self.last_error = None

            return True

        except (OSError, ValueError) as error:

            self.last_error = str(error)

            print(
                "LOGGER ERROR:",
                self.last_error
            )

            return False

    def info(self, source, message):
        """Record an informational event."""

        return self.log("INFO", source, message)

    def warning(self, source, message):
        """Record a warning event."""

        return self.log("WARNING", source, message)

    def error(self, source, message):
        """Record an error event."""

        return self.log("ERROR", source, message)

    def critical(self, source, message):
        """Record a critical event."""

        return self.log("CRITICAL", source, message)

    def get_recent(self, limit=10):
        """Return recent events, oldest to newest."""

        limit = max(1, min(int(limit), 50))
        records = []

        try:
            # Read backup first, then active log.
            for filename in (
                config.LOG_BACKUP_FILE,
                config.LOG_FILE
            ):
                try:
                    with open(filename, "r") as file:

                        for line in file:

                            records.append(line.strip())

                            if len(records) > limit:
                                records.pop(0)

                except OSError as error:
                    if error.args[0] != 2:
                        raise

            return records

        except OSError as error:

            self.last_error = str(error)

            print(
                "LOGGER READ ERROR:",
                self.last_error
            )

            return records

    def get_status(self):
        """Return logger health and session statistics."""

        return {
            "events_written": self.events_written,
            "rotation_count": self.rotation_count,
            "last_error": self.last_error,
            "uptime_seconds": self.get_uptime(),
            "clock_synced": self.clock_synced
        }