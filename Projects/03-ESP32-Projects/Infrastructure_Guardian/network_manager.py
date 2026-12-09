"""
Infrastructure Guardian
Network connectivity management.

Provides scheduled Wi-Fi connection attempts,
connection monitoring, timeout handling,
automatic recovery, and network status reporting.
"""

import network
import time
import config


class NetworkManager:
    """Manage Wi-Fi connectivity independently."""

    def __init__(self, logger):

        self.logger = logger

        self.wlan = network.WLAN(network.STA_IF)

        self.state = "OFFLINE"
        self.ip_address = None
        self.last_error = None

        self.connection_attempts = 0
        self.successful_connections = 0

        self.connection_start = time.ticks_ms()
        self.last_retry = time.ticks_ms()

        self.ssid = None
        self.password = None

        self.credentials_available = False
        self.enabled = True

        # Load credentials without exposing them.
        try:
            from wifi_credentials import (
                WIFI_SSID,
                WIFI_PASSWORD
            )

            self.ssid = WIFI_SSID
            self.password = WIFI_PASSWORD

            if not self.ssid:
                raise ValueError("Missing Wi-Fi SSID")

            self.credentials_available = True

        except (ImportError, ValueError) as error:

            self.last_error = str(error)

            self.logger.error(
                "NETWORK",
                "Wi-Fi credentials unavailable"
            )

        # Initialize station interface.
        try:
            self.wlan.active(True)

        except OSError as error:

            self.last_error = str(error)

            self.logger.error(
                "NETWORK",
                "Interface initialization failed"
            )

            self.schedule_retry()

    def schedule_retry(self):
        """Schedule a future connection attempt."""

        self.state = "RETRY_WAIT"
        self.ip_address = None
        self.last_retry = time.ticks_ms()

    def disconnect(self):
        """Cancel the current Wi-Fi connection."""

        try:
            self.wlan.disconnect()

        except OSError:
            pass

    def start_connection(self):
        """Initiate a Wi-Fi connection attempt."""

        if not self.credentials_available:
            return

        self.connection_attempts += 1

        self.logger.info(
            "NETWORK",
            "Connection attempt %d"
            % self.connection_attempts
        )

        try:
            if not self.wlan.active():
                self.wlan.active(True)

            self.disconnect()

            self.wlan.connect(
                self.ssid,
                self.password
            )

            self.connection_start = time.ticks_ms()
            self.state = "CONNECTING"

        except OSError as error:

            self.last_error = str(error)

            self.logger.error(
                "NETWORK",
                "Connection initiation failed"
            )

            self.schedule_retry()

    def connection_established(self):
        """Record successful network connectivity."""

        self.ip_address = self.wlan.ifconfig()[0]

        self.state = "ONLINE"
        self.last_error = None

        self.successful_connections += 1

        self.logger.info(
            "NETWORK",
            "Wi-Fi connected; IP: %s"
            % self.ip_address
        )

    def update(self):
        """Monitor connectivity without waiting loops."""

        if not self.enabled:
            return

        if not self.credentials_available:
            return

        now = time.ticks_ms()

        try:

            # Monitor an established connection.
            if self.state == "ONLINE":

                if not self.wlan.isconnected():

                    self.logger.warning(
                        "NETWORK",
                        "Wi-Fi connection lost"
                    )

                    self.last_error = (
                        "Connection lost"
                    )

                    self.disconnect()
                    self.schedule_retry()

                else:
                    self.ip_address = (
                        self.wlan.ifconfig()[0]
                    )

                return

            # Monitor an active connection attempt.
            if self.state == "CONNECTING":

                if self.wlan.isconnected():

                    self.connection_established()
                    return

                if time.ticks_diff(
                    now, self.connection_start
                ) >= config.WIFI_TIMEOUT_MS:

                    self.last_error = (
                        "Connection timed out"
                    )

                    self.logger.error(
                        "NETWORK",
                        self.last_error
                    )

                    self.disconnect()
                    self.schedule_retry()

                return

            # Wait before retrying.
            if self.state == "RETRY_WAIT":

                if time.ticks_diff(
                    now, self.last_retry
                ) >= config.WIFI_RETRY_INTERVAL_MS:

                    self.start_connection()

                return

            # Initial connection attempt.
            if self.state == "OFFLINE":

                self.start_connection()

        except OSError as error:

            self.last_error = str(error)

            self.logger.error(
                "NETWORK",
                "Network operation failed"
            )

            self.disconnect()
            self.schedule_retry()

    def get_signal_strength(self):
        """Return Wi-Fi RSSI in dBm when available."""

        if self.state != "ONLINE":
            return None

        try:
            return self.wlan.status("rssi")

        except (OSError, ValueError):
            return None

    def get_status(self):
        """Return current network information."""

        return {
            "state": self.state,
            "connected": self.state == "ONLINE",
            "ip_address": self.ip_address,
            "rssi": self.get_signal_strength(),
            "connection_attempts":
                self.connection_attempts,
            "successful_connections":
                self.successful_connections,
            "last_error": self.last_error
        }

    def shutdown(self):
        """Disable network connectivity safely."""

        self.enabled = False

        self.disconnect()

        try:
            self.wlan.active(False)

        except OSError as error:
            self.last_error = str(error)

        self.state = "OFFLINE"
        self.ip_address = None

        self.logger.info(
            "NETWORK",
            "Network interface disabled"
        )