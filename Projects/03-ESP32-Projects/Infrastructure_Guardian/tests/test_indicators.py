"""
Infrastructure Guardian
Production indicator module integration test.
"""

import time
import config

from sensors import SensorManager
from indicators import IndicatorManager

sensors = SensorManager()
indicators = IndicatorManager()

TEST_DURATION_MS = 5000

test_cases = [
    ("NORMAL", None, "ARMED", "NONE"),
    ("WARNING", None, "ARMED", "NONE"),
    ("CRITICAL", "ENVIRONMENT", "ARMED", "TEMP"),
    ("INTRUSION", "SECURITY", "ARMED", "MOTION"),
    ("ERROR", None, "ARMED", "NONE"),
    ("MAINTENANCE", None, "MAINTENANCE", "NONE")
]

print("Infrastructure Guardian")
print("Indicator Module Integration Test")

try:
    for status, pattern, mode, alarm in test_cases:

        print("------------------------------")
        print("Testing:", status)
        print("Alarm pattern:", pattern)

        indicators.set_status(status)

        start = time.ticks_ms()

        while time.ticks_diff(
            time.ticks_ms(), start
        ) < TEST_DURATION_MS:

            sensors.update()
            sensor_status = sensors.get_status()

            # Simulate environmental display states
            if status in (
                "NORMAL", "WARNING",
                "CRITICAL", "ERROR"
            ):
                sensor_status[
                    "environment_status"
                ] = status

            indicators.update_alarm(pattern)

            indicators.update_display(
                sensor_status,
                mode=mode,
                alarm=alarm,
                network="OFFLINE"
            )

            time.sleep_ms(
                config.MAIN_LOOP_DELAY_MS
            )

    print("Indicator test complete.")

except KeyboardInterrupt:
    print("Test interrupted.")

finally:
    indicators.shutdown()
    print("All indicators disabled.")