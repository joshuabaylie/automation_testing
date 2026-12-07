"""
Infrastructure Guardian
Security module and local system integration test.
"""

import time
import config

from sensors import SensorManager
from indicators import IndicatorManager
from security import SecurityManager


sensors = SensorManager()
indicators = IndicatorManager()
security = SecurityManager()

last_security_status = None

print("Infrastructure Guardian")
print("Security Module Integration Test")
print("Waiting for PIR warm-up...")

try:
    while True:

        # Update physical sensors.
        sensors.update()
        sensor_status = sensors.get_status()

        # Evaluate security and alarm states.
        security.update(sensor_status)
        security_status = security.get_status()

        # Update RGB status indicator.
        indicators.set_status(
            security_status["system_status"]
        )

        # Update audible alarm.
        indicators.update_alarm(
            security_status["alarm_pattern"]
        )

        # Update OLED display.
        indicators.update_display(
            sensor_status,
            mode=security_status["mode"],
            alarm=security_status["alarm_label"],
            network="OFFLINE"
        )

        # Report security state changes.
        if security_status != last_security_status:

            print("------------------------------")

            print(
                "Mode:",
                security_status["mode"]
            )

            print(
                "System:",
                security_status["system_status"]
            )

            print(
                "Security alarm:",
                security_status["security_alarm"]
            )

            print(
                "Environmental alarm:",
                security_status["environment_alarm"]
            )

            print(
                "Security acknowledged:",
                security_status[
                    "security_acknowledged"
                ]
            )

            print(
                "Environment acknowledged:",
                security_status[
                    "environment_acknowledged"
                ]
            )

            print(
                "Alarm:",
                security_status["alarm_label"]
            )

            last_security_status = security_status

        time.sleep_ms(
            config.MAIN_LOOP_DELAY_MS
        )

except KeyboardInterrupt:
    print("Security test interrupted.")

finally:
    indicators.shutdown()
    print("All indicators disabled.")