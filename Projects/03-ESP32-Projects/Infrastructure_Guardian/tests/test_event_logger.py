"""
Infrastructure Guardian
Persistent event logger integration test.
"""

import os
import time
import config

from event_logger import EventLogger


# Preserve production configuration.
original_log = config.LOG_FILE
original_backup = config.LOG_BACKUP_FILE
original_limit = config.LOG_MAX_BYTES

# Isolated test configuration.
config.LOG_FILE = "test_guardian.log"
config.LOG_BACKUP_FILE = "test_guardian.old.log"
config.LOG_MAX_BYTES = 512


def remove_if_exists(filename):
    """Remove an old test file if present."""

    try:
        os.remove(filename)

    except OSError as error:
        if error.args[0] != 2:
            raise


try:

    remove_if_exists(config.LOG_FILE)
    remove_if_exists(config.LOG_BACKUP_FILE)

    logger = EventLogger()

    print("==============================")
    print("Infrastructure Guardian")
    print("Event Logger Integration Test")
    print("==============================")

    # Test severity classifications.
    assert logger.info(
        "SYSTEM", "Application started"
    )

    assert logger.warning(
        "ENVIRONMENT", "Temperature warning"
    )

    assert logger.error(
        "SENSOR", "DHT11 communication failure"
    )

    assert logger.critical(
        "SECURITY", "Motion alarm triggered"
    )

    # Test message sanitization.
    assert logger.info(
        "TEST", "First line\nSecond line"
    )

    print("\n--- Initial records ---")

    for record in logger.get_recent(5):
        print(record)

    # Generate sufficient records for rotation.
    print("\n--- Rotation test ---")

    for number in range(15):

        assert logger.info(
            "TEST",
            "Rotation test event %d" % number
        )

        time.sleep_ms(100)

    print("\n--- Filesystem verification ---")

    active_size = os.stat(
        config.LOG_FILE
    )[6]

    backup_size = os.stat(
        config.LOG_BACKUP_FILE
    )[6]

    print("Active log size:", active_size)
    print("Backup log size:", backup_size)

    assert active_size <= config.LOG_MAX_BYTES
    assert backup_size <= config.LOG_MAX_BYTES
    assert logger.rotation_count > 0

    print("\n--- Recent events ---")

    for record in logger.get_recent(5):
        print(record)

    # Simulate a new application instance.
    print("\n--- Persistence test ---")

    new_logger = EventLogger()

    previous_records = new_logger.get_recent(5)

    assert len(previous_records) > 0

    for record in previous_records:
        print(record)

    # Simulate a filesystem write failure.
    print("\n--- Error handling test ---")

    valid_log = config.LOG_FILE

    try:
        config.LOG_FILE = "/missing_directory/test.log"

        result = logger.error(
            "TEST", "Simulated write failure"
        )

        assert result is False
        assert logger.last_error is not None

    finally:
        config.LOG_FILE = valid_log

    # Verify recovery after write failure.
    assert logger.info(
        "TEST", "Logger recovered successfully"
    )

    assert logger.last_error is None

    print("\n--- Logger statistics ---")
    print(logger.get_status())

    print("\nALL LOGGER TESTS PASSED")

finally:

    # Restore production configuration.
    config.LOG_FILE = original_log
    config.LOG_BACKUP_FILE = original_backup
    config.LOG_MAX_BYTES = original_limit

    print("Production configuration restored.")