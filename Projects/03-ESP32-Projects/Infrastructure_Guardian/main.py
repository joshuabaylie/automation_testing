"""
Infrastructure Guardian
Networked Physical Security and Environmental
Monitoring Appliance.

Main application controller.

Coordinates hardware monitoring, security decisions,
physical indicators, persistent event logging,
Wi-Fi connectivity, and HTTP monitoring services.
"""

import time
import gc
import config

from sensors import SensorManager
from indicators import IndicatorManager
from security import SecurityManager
from event_logger import EventLogger
from network_manager import NetworkManager
from web_server import WebServer


class InfrastructureGuardian:
    """Central application controller."""

    def __init__(self):

        self.logger = EventLogger()

        self.sensors = None
        self.indicators = None
        self.security = None
        self.net = None
        self.web = None

        self.previous_sensors = {}
        self.previous_security = {}

        self.previous_display_error = None
        self.previous_loop_error = None

        self.loop_error_count = 0

        self.last_print = time.ticks_ms()
        self.last_gc = time.ticks_ms()

    def initialize(self):
        """Initialize all production subsystems."""

        print("=" * 40)
        print(config.APP_NAME)
        print("Version:", config.APP_VERSION)
        print("=" * 40)

        self.logger.info(
            "SYSTEM",
            "%s v%s starting"
            % (
                config.APP_NAME,
                config.APP_VERSION
            )
        )

        self.sensors = SensorManager()

        self.logger.info(
            "SYSTEM",
            "Sensor module initialized"
        )

        self.indicators = IndicatorManager()

        self.logger.info(
            "SYSTEM",
            "Indicator module initialized"
        )

        self.security = SecurityManager()

        self.logger.info(
            "SYSTEM",
            "Security module initialized"
        )

        self.net = NetworkManager(self.logger)
        self.web = WebServer(self.logger)

        self.logger.info(
            "SYSTEM",
            "Application initialization complete"
        )

        self.logger.info(
            "SECURITY",
            "PIR warm-up started"
        )

    def track_sensor_events(self, current):
        """Record environmental and motion changes."""

        previous = self.previous_sensors

        # PIR initialization.
        if (
            current["pir_ready"]
            and not previous.get("pir_ready", False)
        ):

            self.logger.info(
                "SECURITY",
                "PIR initialization complete"
            )

        # Environmental state transitions.
        environment = current["environment_status"]

        old_environment = previous.get(
            "environment_status"
        )

        if environment != old_environment:

            temperature = current["temperature_c"]

            if environment == "NORMAL":

                self.logger.info(
                    "ENVIRONMENT",
                    "Temperature normal: %s C"
                    % temperature
                )

            elif environment == "WARNING":

                self.logger.warning(
                    "ENVIRONMENT",
                    "Elevated temperature: %s C"
                    % temperature
                )

            elif environment == "CRITICAL":

                self.logger.critical(
                    "ENVIRONMENT",
                    "Critical temperature: %s C"
                    % temperature
                )

            elif environment == "ERROR":

                self.logger.error(
                    "SENSOR",
                    "DHT11 communication failure: %s"
                    % current["sensor_error"]
                )

            if (
                old_environment == "ERROR"
                and environment != "ERROR"
            ):

                self.logger.info(
                    "SENSOR",
                    "DHT11 communication restored"
                )

        # Independent physical motion tracking.
        if current["pir_ready"]:

            motion = current["motion"]

            old_motion = previous.get(
                "motion", False
            )

            if motion != old_motion:

                if motion:

                    self.logger.info(
                        "MOTION",
                        "Physical motion detected"
                    )

                else:

                    self.logger.info(
                        "MOTION",
                        "Physical motion cleared"
                    )

        self.previous_sensors = current.copy()

    def track_security_events(self, current):
        """Record security and alarm state changes."""

        previous = self.previous_security

        # Security mode changes.
        if current["armed"] != previous.get("armed"):

            if current["armed"]:

                self.logger.info(
                    "SECURITY",
                    "Security monitoring armed"
                )

            else:

                self.logger.warning(
                    "SECURITY",
                    "Maintenance mode enabled"
                )

        # Security alarm transitions.
        if current["security_alarm"] != previous.get(
            "security_alarm", False
        ):

            if current["security_alarm"]:

                self.logger.critical(
                    "SECURITY",
                    "Motion alarm triggered"
                )

            else:

                self.logger.info(
                    "SECURITY",
                    "Motion alarm cleared"
                )

        # Environmental alarm transitions.
        if current["environment_alarm"] != previous.get(
            "environment_alarm", False
        ):

            if current["environment_alarm"]:

                self.logger.critical(
                    "ENVIRONMENT",
                    "Environmental alarm activated"
                )

            else:

                self.logger.info(
                    "ENVIRONMENT",
                    "Environmental alarm cleared"
                )

        # Security acknowledgment.
        if (
            current["security_acknowledged"]
            and not previous.get(
                "security_acknowledged", False
            )
        ):

            self.logger.info(
                "SECURITY",
                "Security alarm acknowledged"
            )

        # Environmental acknowledgment.
        if (
            current["environment_acknowledged"]
            and not previous.get(
                "environment_acknowledged", False
            )
        ):

            self.logger.info(
                "ENVIRONMENT",
                "Environmental alarm acknowledged"
            )

        self.previous_security = current.copy()

    def track_indicator_events(self):
        """Record OLED failures and recovery."""

        error = self.indicators.display_error

        if error != self.previous_display_error:

            if error is not None:

                self.logger.error(
                    "DISPLAY",
                    "OLED communication failure: %s"
                    % error
                )

            elif self.previous_display_error is not None:

                self.logger.info(
                    "DISPLAY",
                    "OLED communication restored"
                )

            self.previous_display_error = error

    def build_status(
        self,
        sensor_status,
        security_status,
        network_status
    ):
        """Construct shared application status."""

        return {
            "application": config.APP_NAME,
            "version": config.APP_VERSION,

            "sensors": sensor_status,
            "security": security_status,
            "network": network_status,

            "logging": self.logger.get_status(),
            "http": self.web.get_status(),

            "health": {
                "loop_errors": self.loop_error_count,
                "last_loop_error":
                    self.previous_loop_error,
                "display_error":
                    self.indicators.display_error,
                "free_memory_bytes": gc.mem_free()
            }
        }

    def print_diagnostics(self, status):
        """Provide periodic serial diagnostics."""

        now = time.ticks_ms()

        if time.ticks_diff(
            now, self.last_print
        ) < 10000:

            return

        self.last_print = now

        print("-" * 40)

        print(
            "System:",
            status["security"]["system_status"]
        )

        print(
            "Mode:",
            status["security"]["mode"]
        )

        print(
            "Temperature:",
            status["sensors"]["temperature_c"],
            "C"
        )

        print(
            "Humidity:",
            status["sensors"]["humidity"],
            "%"
        )

        print(
            "Alarm:",
            status["security"]["alarm_label"]
        )

        print(
            "Network:",
            status["network"]["state"]
        )

        print(
            "Uptime:",
            status["logging"]["uptime_seconds"],
            "seconds"
        )

        print(
            "Free memory:",
            status["health"]["free_memory_bytes"],
            "bytes"
        )

        print(
            "HTTP requests:",
            status["http"]["requests_served"]
        )

        if self.web.running:

            print(
                "Dashboard: http://%s"
                % status["network"]["ip_address"]
            )

    def update(self):
        """Execute one application cycle."""

        # 1. Read physical sensors.
        self.sensors.update()

        sensor_status = self.sensors.get_status()

        # 2. Evaluate security conditions.
        self.security.update(sensor_status)

        security_status = self.security.get_status()

        # 3. Update critical physical outputs first.
        self.indicators.set_status(
            security_status["system_status"]
        )

        self.indicators.update_alarm(
            security_status["alarm_pattern"]
        )

        # 4. Track persistent audit events.
        self.track_sensor_events(sensor_status)
        self.track_security_events(security_status)

        # 5. Maintain network connectivity.
        self.net.update()

        network_status = self.net.get_status()

        # 6. Refresh OLED display.
        self.indicators.update_display(
            sensor_status,
            mode=security_status["mode"],
            alarm=security_status["alarm_label"],
            network=network_status["state"]
        )

        self.track_indicator_events()

        # 7. Maintain application uptime.
        self.logger.update_uptime()

        # 8. Construct shared application status.
        status = self.build_status(
            sensor_status,
            security_status,
            network_status
        )

        # 9. Service HTTP connections.
        self.web.update(network_status, status)

        # 10. Provide serial diagnostics.
        self.print_diagnostics(status)

        # 11. Periodic memory cleanup.
        now = time.ticks_ms()

        if time.ticks_diff(
            now, self.last_gc
        ) >= 30000:

            gc.collect()
            self.last_gc = now

    def run(self):
        """Run the protected application loop."""

        try:

            self.initialize()

            self.logger.info(
                "SYSTEM",
                "Main application loop started"
            )

            while True:

                try:

                    self.update()

                    # Record recovery from a loop error.
                    if self.previous_loop_error is not None:

                        self.logger.info(
                            "SYSTEM",
                            "Application loop recovered"
                        )

                        self.previous_loop_error = None

                except Exception as error:

                    self.loop_error_count += 1

                    message = str(error)

                    # Avoid repeatedly logging
                    # identical consecutive failures.
                    if message != self.previous_loop_error:

                        self.logger.error(
                            "SYSTEM",
                            "Application loop error: %s"
                            % message
                        )

                        self.previous_loop_error = message

                    # Prevent an indefinitely energized
                    # buzzer after an unexpected failure.
                    if self.indicators is not None:

                        self.indicators.update_alarm(None)
                        self.indicators.set_status("ERROR")

                    gc.collect()

                    # Prevent a rapid exception loop.
                    time.sleep_ms(100)

                time.sleep_ms(
                    config.MAIN_LOOP_DELAY_MS
                )

        except KeyboardInterrupt:

            print("Application stopped by operator.")

        except Exception as error:

            self.logger.critical(
                "SYSTEM",
                "Application startup failure: %s"
                % error
            )

        finally:

            self.shutdown()

    def shutdown(self):
        """Safely release application resources."""

        self.logger.info(
            "SYSTEM",
            "Application shutdown initiated"
        )

        # Shut down each subsystem independently
        # so one cleanup failure does not prevent
        # the remaining cleanup operations.

        subsystems = (
            ("INDICATORS", self.indicators),
            ("HTTP", self.web),
            ("NETWORK", self.net)
        )

        for name, subsystem in subsystems:

            if subsystem is not None:

                try:

                    subsystem.shutdown()

                except Exception as error:

                    self.logger.error(
                        "SYSTEM",
                        "%s shutdown failure: %s"
                        % (name, error)
                    )

        self.logger.info(
            "SYSTEM",
            "Application shutdown complete"
        )

        gc.collect()

        print("Infrastructure Guardian stopped.")


# Application entry point.
if __name__ == "__main__":

    guardian = InfrastructureGuardian()
    guardian.run()