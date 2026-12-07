"""
Infrastructure Guardian
Security and alarm state

Provides button debouncing,
armed and maintenance modes, alarm evaluation,
and independent alarm acknowledgment.
"""

from machine import Pin
import time
import config


class DebouncedButton:
    """Detect individual button presses."""

    def __init__(self, pin_number):

        self.pin = Pin(
            pin_number,
            Pin.IN,
            Pin.PULL_UP
        )

        self.raw_state = self.pin.value()
        self.stable_state = self.raw_state
        self.last_change = time.ticks_ms()

    def pressed(self):
        """Return True once per confirmed press."""

        now = time.ticks_ms()
        current = self.pin.value()

        if current != self.raw_state:
            self.raw_state = current
            self.last_change = now

        if time.ticks_diff(
            now, self.last_change
        ) >= config.BUTTON_DEBOUNCE_MS:

            if self.raw_state != self.stable_state:

                self.stable_state = self.raw_state

                if self.stable_state == 0:
                    return True

        return False


class SecurityManager:
    """Manage security modes and alarm states."""

    def __init__(self):

        self.mode_button = DebouncedButton(
            config.MODE_BUTTON_PIN
        )

        self.ack_button = DebouncedButton(
            config.ACK_BUTTON_PIN
        )

        self.armed = config.START_ARMED

        self.security_alarm = False
        self.environment_alarm = False

        self.security_acknowledged = False
        self.environment_acknowledged = False

        self.system_status = "INITIALIZING"

    def toggle_mode(self):
        """Toggle armed and maintenance modes."""

        self.armed = not self.armed

    def acknowledge(self):
        """Silence currently active alarms."""

        if self.security_alarm:
            self.security_acknowledged = True

        if self.environment_alarm:
            self.environment_acknowledged = True

    def evaluate_alarms(self, sensor_status):
        """Evaluate current alarm conditions."""

        self.security_alarm = (
            self.armed
            and sensor_status["pir_ready"]
            and sensor_status["motion"]
        )

        self.environment_alarm = (
            sensor_status["environment_status"]
            == "CRITICAL"
        )

        # Reset acknowledgment when conditions clear.
        if not self.security_alarm:
            self.security_acknowledged = False

        if not self.environment_alarm:
            self.environment_acknowledged = False

    def evaluate_status(self, sensor_status):
        """Determine highest-priority system status."""

        environment = sensor_status[
            "environment_status"
        ]

        if self.environment_alarm:
            return "CRITICAL"

        if self.security_alarm:
            return "INTRUSION"

        if environment == "ERROR":
            return "ERROR"

        if environment == "WARNING":
            return "WARNING"

        if not self.armed:
            return "MAINTENANCE"

        if (
            environment == "INITIALIZING"
            or not sensor_status["pir_ready"]
        ):
            return "INITIALIZING"

        return "NORMAL"

    def get_alarm_pattern(self):
        """Select an unacknowledged audible alarm."""

        if (
            self.environment_alarm
            and not self.environment_acknowledged
        ):
            return "ENVIRONMENT"

        if (
            self.security_alarm
            and not self.security_acknowledged
        ):
            return "SECURITY"

        return None

    def get_alarm_label(self):
        """Return a compact OLED alarm label."""

        if self.environment_alarm and self.security_alarm:

            if (
                self.environment_acknowledged
                and self.security_acknowledged
            ):
                return "BOTH ACK"

            return "BOTH"

        if self.environment_alarm:

            if self.environment_acknowledged:
                return "TEMP ACK"

            return "TEMP"

        if self.security_alarm:

            if self.security_acknowledged:
                return "MOTION ACK"

            return "MOTION"

        return "NONE"

    def update(self, sensor_status):
        """Process buttons and evaluate system state."""

        if self.mode_button.pressed():
            self.toggle_mode()

        self.evaluate_alarms(sensor_status)

        if self.ack_button.pressed():
            self.acknowledge()

        self.system_status = self.evaluate_status(
            sensor_status
        )

    def get_status(self):
        """Return current security and alarm data."""

        return {
            "armed": self.armed,
            "mode": (
                "ARMED"
                if self.armed
                else "MAINTENANCE"
            ),
            "security_alarm": self.security_alarm,
            "environment_alarm": self.environment_alarm,
            "security_acknowledged":
                self.security_acknowledged,
            "environment_acknowledged":
                self.environment_acknowledged,
            "system_status": self.system_status,
            "alarm_pattern": self.get_alarm_pattern(),
            "alarm_label": self.get_alarm_label()
        }