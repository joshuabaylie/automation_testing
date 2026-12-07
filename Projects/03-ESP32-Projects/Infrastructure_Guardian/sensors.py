"""
Infrastructure Guardian
Environmental and motion sensor management.

Provides scheduled environmental sampling,
temperature evaluation, PIR warm-up, motion
detection, and sensor error handling.
"""

from machine import Pin
import dht
import time
import config


class SensorManager:
    """Manage environmental and motion sensors."""

    def __init__(self):
        self.dht_sensor = dht.DHT11(
            Pin(config.DHT_PIN)
        )

        self.pir_sensor = Pin(
            config.PIR_PIN, Pin.IN
        )

        self.temperature = None
        self.humidity = None
        self.environment_status = "INITIALIZING"
        self.sensor_error = None

        self.motion = False
        self.pir_ready = False

        now = time.ticks_ms()

        self.pir_start_time = now
        self.last_dht_read = time.ticks_add(
            now, -config.DHT_READ_INTERVAL_MS
        )

    def evaluate_temperature(self):
        """Determine environmental severity."""

        if self.temperature is None:
            return "ERROR"

        if self.temperature >= config.TEMP_CRITICAL:
            return "CRITICAL"

        if self.temperature >= config.TEMP_WARNING:
            return "WARNING"

        return "NORMAL"

    def read_environment(self):
        """Read the DHT11 and handle sensor errors."""

        try:
            self.dht_sensor.measure()

            self.temperature = (
                self.dht_sensor.temperature()
            )

            self.humidity = (
                self.dht_sensor.humidity()
            )

            self.environment_status = (
                self.evaluate_temperature()
            )

            self.sensor_error = None

        except OSError as error:
            self.temperature = None
            self.humidity = None
            self.environment_status = "ERROR"
            self.sensor_error = str(error)

    def update(self):
        """Update sensors without scheduled blocking delays."""

        now = time.ticks_ms()

        # Scheduled environmental sampling
        if time.ticks_diff(
            now, self.last_dht_read
        ) >= config.DHT_READ_INTERVAL_MS:

            self.last_dht_read = now
            self.read_environment()

        # PIR warm-up management
        if not self.pir_ready:
            if time.ticks_diff(
                now, self.pir_start_time
            ) >= config.PIR_WARMUP_MS:

                self.pir_ready = True

        # Motion detection
        if self.pir_ready:
            self.motion = bool(
                self.pir_sensor.value()
            )
        else:
            self.motion = False

    def get_status(self):
        """Return current sensor data."""

        temperature_f = None

        if self.temperature is not None:
            temperature_f = (
                self.temperature * 9 / 5 + 32
            )

        return {
            "temperature_c": self.temperature,
            "temperature_f": temperature_f,
            "humidity": self.humidity,
            "environment_status": self.environment_status,
            "sensor_error": self.sensor_error,
            "pir_ready": self.pir_ready,
            "motion": self.motion
        }