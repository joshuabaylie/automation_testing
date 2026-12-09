"""
Infrastructure Guardian
Network and local system integration test.
"""

import time
import config

from sensors import SensorManager
from indicators import IndicatorManager
from security import SecurityManager
from event_logger import EventLogger
from network_manager import NetworkManager


# Use isolated files during testing.
original_log = config.LOG_FILE
original_backup = config.LOG_BACKUP_FILE

config.LOG_FILE = "test_network.log"
config.LOG_BACKUP_FILE = "test_network.old.log"

logger = EventLogger()

sensors = SensorManager()
indicators = IndicatorManager()
security = SecurityManager()

net = None

last_network_status = None
last_print = time.ticks_ms()

try:

    logger.info(
        "SYSTEM",
        "Network integration test started"
    )

    net = NetworkManager(logger)

    while True:

        # Update environmental and motion sensors.
        sensors.update()
        sensor_status = sensors.get_status()

        # Evaluate security conditions.
        security.update(sensor_status)
        security_status = security.get_status()

        # Update physical outputs.
        indicators.set_status(
            security_status["system_status"]
        )

        indicators.update_alarm(
            security_status["alarm_pattern"]
        )

        # Update network connection state.
        net.update()
        network_status = net.get_status()

        # Update OLED display.
        indicators.update_display(
            sensor_status,
            mode=security_status["mode"],
            alarm=security_status["alarm_label"],
            network=network_status["state"]
        )

        # Maintain logger uptime.
        logger.update_uptime()

        # Print network state changes or periodic status.
        now = time.ticks_ms()

        if (
            network_status["state"]
            != last_network_status
            or time.ticks_diff(now, last_print)
            >= 5000
        ):

            print("------------------------------")

            print(
                "Network:",
                network_status["state"]
            )

            print(
                "IP address:",
                network_status["ip_address"]
            )

            print(
                "RSSI:",
                network_status["rssi"]
            )

            print(
                "Connection attempts:",
                network_status["connection_attempts"]
            )

            print(
                "Successful connections:",
                network_status["successful_connections"]
            )

            print(
                "Temperature:",
                sensor_status["temperature_c"]
            )

            print(
                "Mode:",
                security_status["mode"]
            )

            print(
                "System:",
                security_status["system_status"]
            )

            last_network_status = (
                network_status["state"]
            )

            last_print = now

        time.sleep_ms(
            config.MAIN_LOOP_DELAY_MS
        )

except KeyboardInterrupt:

    print("Network integration test stopped.")

finally:

    try:
        indicators.shutdown()

        if net is not None:
            net.shutdown()

        logger.info(
            "SYSTEM",
            "Network integration test ended"
        )

    finally:
        config.LOG_FILE = original_log
        config.LOG_BACKUP_FILE = original_backup

    print("All outputs disabled.")
    print("Production log configuration restored.")