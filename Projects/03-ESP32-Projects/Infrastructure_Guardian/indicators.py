"""
Infrastructure Guardian
Physical output management.

Controls the OLED display, RGB status
indicator, and nonblocking audible alarm patterns.
"""

from machine import Pin, I2C
import time
import ssd1306
import config


class IndicatorManager:
    """Manage physical system indicators."""

    COLORS = {
        "NORMAL": (1, 0, 0),
        "WARNING": (1, 1, 0),
        "CRITICAL": (1, 0, 0),
        "INTRUSION": (1, 0, 0),
        "ERROR": (1, 0, 1),
        "MAINTENANCE": (0, 0, 1),
        "INITIALIZING": (0, 0, 1),
        "OFF": (0, 0, 0)
    }

    # Normal operation uses green.
    COLORS["NORMAL"] = (0, 1, 0)

    def __init__(self):

        # RGB LED configuration
        rgb_off = int(config.RGB_COMMON_ANODE)

        self.red = Pin(
            config.RGB_RED_PIN,
            Pin.OUT,
            value=rgb_off
        )

        self.green = Pin(
            config.RGB_GREEN_PIN,
            Pin.OUT,
            value=rgb_off
        )

        self.blue = Pin(
            config.RGB_BLUE_PIN,
            Pin.OUT,
            value=rgb_off
        )

        # Buzzer configuration
        self.buzzer = Pin(
            config.BUZZER_PIN,
            Pin.OUT,
            value=int(not config.BUZZER_ACTIVE_HIGH)
        )

        self.buzzer_state = False
        self.alarm_pattern = None
        self.last_buzzer_change = time.ticks_ms()

        # OLED configuration
        self.oled = None
        self.display_error = None

        try:
            self.i2c = I2C(
                0,
                scl=Pin(config.OLED_SCL_PIN),
                sda=Pin(config.OLED_SDA_PIN),
                freq=config.I2C_FREQUENCY
            )

            self.oled = ssd1306.SSD1306_I2C(
                config.OLED_WIDTH,
                config.OLED_HEIGHT,
                self.i2c,
                addr=config.OLED_ADDRESS
            )

        except OSError as error:
            self.display_error = str(error)

        self.last_display_update = time.ticks_add(
            time.ticks_ms(),
            -config.DISPLAY_REFRESH_MS
        )

        self.set_status("INITIALIZING")

    def set_color(self, red, green, blue):
        """Set RGB LED color."""

        if config.RGB_COMMON_ANODE:
            red = 1 - red
            green = 1 - green
            blue = 1 - blue

        self.red.value(red)
        self.green.value(green)
        self.blue.value(blue)

    def set_status(self, status):
        """Set RGB color from system status."""

        color = self.COLORS.get(
            status, self.COLORS["ERROR"]
        )

        self.set_color(*color)

    def set_buzzer(self, enabled):
        """Set physical buzzer output."""

        self.buzzer_state = bool(enabled)

        if config.BUZZER_ACTIVE_HIGH:
            self.buzzer.value(int(enabled))
        else:
            self.buzzer.value(int(not enabled))

    def update_alarm(self, pattern=None):
        """Update audible alarm without blocking."""

        now = time.ticks_ms()

        patterns = {
            "ENVIRONMENT": (
                config.ENV_ALARM_ON_MS,
                config.ENV_ALARM_OFF_MS
            ),
            "SECURITY": (
                config.SEC_ALARM_ON_MS,
                config.SEC_ALARM_OFF_MS
            )
        }

        # No active audible alarm
        if pattern not in patterns:
            self.alarm_pattern = None
            self.set_buzzer(False)
            return

        # Start a new alarm pattern
        if pattern != self.alarm_pattern:
            self.alarm_pattern = pattern
            self.last_buzzer_change = now
            self.set_buzzer(True)
            return

        on_ms, off_ms = patterns[pattern]

        if self.buzzer_state:
            interval = on_ms
        else:
            interval = off_ms

        if time.ticks_diff(
            now, self.last_buzzer_change
        ) >= interval:

            self.set_buzzer(not self.buzzer_state)
            self.last_buzzer_change = now

    def update_display(
        self,
        sensor_status,
        mode="ARMED",
        alarm="NONE",
        network="OFFLINE"
    ):
        """Refresh OLED at the configured interval."""

        if self.oled is None:
            return

        now = time.ticks_ms()

        if time.ticks_diff(
            now, self.last_display_update
        ) < config.DISPLAY_REFRESH_MS:
            return

        self.last_display_update = now

        temp_c = sensor_status["temperature_c"]
        temp_f = sensor_status["temperature_f"]
        humidity = sensor_status["humidity"]

        environment = sensor_status[
            "environment_status"
        ]

        if not sensor_status["pir_ready"]:
            motion = "WARMUP"
        elif sensor_status["motion"]:
            motion = "YES"
        else:
            motion = "NO"

        try:
            self.oled.fill(0)

            self.oled.text("INFRA GUARDIAN", 0, 0)

            if temp_c is not None:
                self.oled.text(
                    "T:%dC %.1fF" % (temp_c, temp_f),
                    0, 8
                )
            else:
                self.oled.text("TEMP: ERROR", 0, 8)

            if humidity is not None:
                self.oled.text(
                    "Humidity: %d%%" % humidity,
                    0, 16
                )
            else:
                self.oled.text("Humidity: ERR", 0, 16)

            self.oled.text(
                "ENV:" + environment, 0, 24
            )

            self.oled.text(
                "MODE:" + mode, 0, 32
            )

            self.oled.text(
                "MOTION:" + motion, 0, 40
            )

            self.oled.text(
                "ALARM:" + alarm, 0, 48
            )

            self.oled.text(
                "NET:" + network, 0, 56
            )

            self.oled.show()
            self.display_error = None

        except OSError as error:
            self.display_error = str(error)

    def shutdown(self):
        """Return outputs to a safe state."""

        self.set_buzzer(False)
        self.alarm_pattern = None
        self.set_status("OFF")

        if self.oled is not None:
            try:
                self.oled.fill(0)
                self.oled.show()
            except OSError as error:
                self.display_error = str(error)