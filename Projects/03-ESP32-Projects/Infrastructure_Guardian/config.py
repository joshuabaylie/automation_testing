"""
Infrastructure Guardian
Central config.

Contains hardware assignments, environmental thresholds,
timing intervals, and application settings.

Network credentials are stored separately.
"""

# Application Information

APP_NAME = "Infrastructure Guardian"
APP_VERSION = "1.0.0"

# GPIO Assignments

DHT_PIN = 14
PIR_PIN = 27

RGB_RED_PIN = 25
RGB_GREEN_PIN = 26
RGB_BLUE_PIN = 33

BUZZER_PIN = 32

MODE_BUTTON_PIN = 13
ACK_BUTTON_PIN = 23

OLED_SDA_PIN = 21
OLED_SCL_PIN = 22


# OLED Configuration

OLED_WIDTH = 128
OLED_HEIGHT = 64
OLED_ADDRESS = 0x3C
I2C_FREQUENCY = 100000

# Hardware Configuration

RGB_COMMON_ANODE = False
BUZZER_ACTIVE_HIGH = True

# Environmental Thresholds (Celsius)

TEMP_WARNING = 28.0
TEMP_CRITICAL = 35.0

# Timing Configuration (Milliseconds)

DHT_READ_INTERVAL_MS = 3000
PIR_WARMUP_MS = 60000
BUTTON_DEBOUNCE_MS = 50
DISPLAY_REFRESH_MS = 500
MAIN_LOOP_DELAY_MS = 20

# Security Configuration

START_ARMED = True

# Alarm Patterns (Milliseconds)

ENV_ALARM_ON_MS = 500
ENV_ALARM_OFF_MS = 500

SEC_ALARM_ON_MS = 150
SEC_ALARM_OFF_MS = 150

# Network Configuration

HTTP_PORT = 80
WIFI_TIMEOUT_MS = 15000
WIFI_RETRY_INTERVAL_MS = 30000
HTTP_CLIENT_TIMEOUT_MS = 3000
HTTP_IDLE_TIMEOUT_MS = 1000
HTTP_MAX_LIFETIME_MS = 10000

# Persistent Logging

LOG_FILE = "guardian.log"
LOG_BACKUP_FILE = "guardian.old.log"
LOG_MAX_BYTES = 32768