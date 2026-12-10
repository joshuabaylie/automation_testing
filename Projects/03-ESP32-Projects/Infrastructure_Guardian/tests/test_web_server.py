"""
Infrastructure Guardian
HTTP server and full subsystem integration test.
"""

import time
import config

from sensors import SensorManager
from indicators import IndicatorManager
from security import SecurityManager
from event_logger import EventLogger
from network_manager import NetworkManager
from web_server import WebServer


original_log = config.LOG_FILE
original_backup = config.LOG_BACKUP_FILE

config.LOG_FILE = "test_web.log"
config.LOG_BACKUP_FILE = "test_web.old.log"

logger = EventLogger()

indicators = None
net = None
web = None

last_print = time.ticks_ms()
last_system = None

try:

    logger.info(
        "SYSTEM",
        "Web server integration test started"
    )

    sensors = SensorManager()
    indicators = IndicatorManager()
    security = SecurityManager()
    net = NetworkManager(logger)
    web = WebServer(logger)

    while True:

        # Environmental and motion monitoring.
        sensors.update()
        sensor_status = sensors.get_status()

        # Security and alarm evaluation.
        security.update(sensor_status)
        security_status = security.get_status()

        # Physical outputs.
        indicators.set_status(
            security_status["system_status"]
        )

        indicators.update_alarm(
            security_status["alarm_pattern"]
        )

        # Network management.
        net.update()
        network_status = net.get_status()

        # OLED display.
        indicators.update_display(
            sensor_status,
            mode=security_status["mode"],
            alarm=security_status["alarm_label"],
            network=network_status["state"]
        )

        # Record system state transitions.
        current_system = (
            security_status["system_status"]
        )

        if current_system != last_system:

            message = "System state: %s" % current_system

            if current_system in (
                "CRITICAL", "INTRUSION"
            ):
                logger.critical("SYSTEM", message)

            elif current_system == "ERROR":
                logger.error("SYSTEM", message)

            elif current_system == "WARNING":
                logger.warning("SYSTEM", message)

            else:
                logger.info("SYSTEM", message)

            last_system = current_system

        # Construct shared status snapshot.
        status = {
            "application": config.APP_NAME,
            "version": config.APP_VERSION,
            "sensors": sensor_status,
            "security": security_status,
            "network": network_status,
            "logging": logger.get_status(),
            "http": web.get_status()
        }

        # Service HTTP clients.
        web.update(network_status, status)

        # Periodic console diagnostics.
        now = time.ticks_ms()

        if time.ticks_diff(
            now, last_print
        ) >= 5000:

            print("------------------------------")

            print(
                "System:",
                security_status["system_status"]
            )

            print(
                "Network:",
                network_status["state"]
            )

            print(
                "IP:",
                network_status["ip_address"]
            )

            print(
                "HTTP:",
                web.get_status()
            )

            if web.running:

                print(
                    "Dashboard: http://%s"
                    % network_status["ip_address"]
                )

            last_print = now

        time.sleep_ms(
            config.MAIN_LOOP_DELAY_MS
        )

except KeyboardInterrupt:

    print("Web integration test stopped.")

finally:

    try:

        if indicators is not None:
            indicators.shutdown()

        if web is not None:
            web.shutdown()

        if net is not None:
            net.shutdown()

        logger.info(
            "SYSTEM",
            "Web integration test ended"
        )

    finally:

        config.LOG_FILE = original_log
        config.LOG_BACKUP_FILE = original_backup

    print("All subsystems shut down.")
    print("Production configuration restored.")