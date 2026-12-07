"""
Infrastructure Guardian
Production sensor module integration test.
"""

import time
import config
from sensors import SensorManager

sensors = SensorManager()

last_status = None
last_print = time.ticks_ms()

print("Infrastructure Guardian")
print("Sensor Module Integration Test")
print("PIR warming up...")

try:
    while True:
        sensors.update()

        status = sensors.get_status()
        now = time.ticks_ms()

        # Print state changes or periodic updates
        if (
            status != last_status
            or time.ticks_diff(now, last_print) >= 3000
        ):
            print("------------------------------")

            print(
                "Temperature C:",
                status["temperature_c"]
            )

            print(
                "Temperature F:",
                status["temperature_f"]
            )

            print("Humidity:", status["humidity"])

            print(
                "Environment:",
                status["environment_status"]
            )

            print("PIR ready:", status["pir_ready"])
            print("Motion:", status["motion"])
            print("Sensor error:", status["sensor_error"])

            last_status = status
            last_print = now

        time.sleep_ms(config.MAIN_LOOP_DELAY_MS)

except KeyboardInterrupt:
    print("Sensor module test stopped.")