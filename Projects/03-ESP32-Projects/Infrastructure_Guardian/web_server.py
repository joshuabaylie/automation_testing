"""
Infrastructure Guardian
HTTP monitoring server.

Provides a read-only monitoring dashboard,
JSON status endpoint, bounded HTTP requests,
client timeouts, and socket cleanup.
"""

import socket
import time
import errno
import json
import config


class WebServer:
    """Manage the embedded HTTP monitoring server."""

    MAX_REQUEST_BYTES = 2048
    SEND_CHUNK_BYTES = 1024

    def __init__(self, logger):

        self.logger = logger

        self.server = None
        self.client = None

        self.running = False
        self.ip_address = None

        self.request = b""
        self.response = b""
        self.send_offset = 0

        self.client_start = 0
        self.last_client_activity = 0
        self.idle_connections_closed = 0
        self.last_error = None

        self.requests_served = 0
        self.client_timeouts = 0

        self.last_start_attempt = time.ticks_add(
            time.ticks_ms(), -5000
        )

    def would_block(self, error):
        """Identify a nonblocking socket condition."""

        return error.args[0] in (
            errno.EAGAIN,
            getattr(errno, "EWOULDBLOCK", errno.EAGAIN)
        )

    def start(self, ip_address):
        """Start listening for HTTP connections."""

        if self.running:
            return

        self.last_start_attempt = time.ticks_ms()

        try:
            self.server = socket.socket(
                socket.AF_INET,
                socket.SOCK_STREAM
            )

            self.server.setsockopt(
                socket.SOL_SOCKET,
                socket.SO_REUSEADDR,
                1
            )

            self.server.bind(
                ("0.0.0.0", config.HTTP_PORT)
            )

            self.server.listen(2)
            self.server.setblocking(False)

            self.running = True
            self.ip_address = ip_address
            self.last_error = None

            self.logger.info(
                "HTTP",
                "Server listening at http://%s:%d"
                % (ip_address, config.HTTP_PORT)
            )

        except OSError as error:

            self.last_error = str(error)

            self.logger.error(
                "HTTP",
                "Server startup failed: %s" % error
            )

            self.shutdown()

    def close_client(self):
        """Close the active client and reset state."""

        if self.client is not None:

            try:
                self.client.close()

            except OSError:
                pass

        self.client = None
        self.request = b""
        self.response = b""
        self.send_offset = 0

    def shutdown(self):
        """Close all HTTP sockets."""

        was_running = self.running

        self.close_client()

        if self.server is not None:

            try:
                self.server.close()

            except OSError:
                pass

        self.server = None
        self.running = False
        self.ip_address = None

        if was_running:
            self.logger.info(
                "HTTP", "Server stopped"
            )

    def escape_html(self, value):
        """Escape values before HTML rendering."""

        return (
            str(value)
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
            .replace("'", "&#39;")
        )

    def format_value(self, value, suffix=""):
        """Format unavailable sensor values safely."""

        if value is None:
            return "N/A"

        return self.escape_html(value) + suffix

    def build_response(
        self,
        body,
        content_type="text/html",
        status="200 OK"
    ):
        """Construct a complete HTTP response."""

        if isinstance(body, str):
            body = body.encode("utf-8")

        headers = (
            "HTTP/1.1 %s\r\n"
            "Content-Type: %s\r\n"
            "Content-Length: %d\r\n"
            "Connection: close\r\n"
            "Cache-Control: no-store\r\n"
            "X-Content-Type-Options: nosniff\r\n"
            "\r\n"
            % (status, content_type, len(body))
        )

        return headers.encode("utf-8") + body

    def build_dashboard(self, status):
        """Generate the monitoring dashboard."""

        sensors = status["sensors"]
        security = status["security"]
        network = status["network"]
        logging = status["logging"]

        system = security["system_status"]

        colors = {
            "NORMAL": "#22c55e",
            "WARNING": "#eab308",
            "CRITICAL": "#ef4444",
            "INTRUSION": "#ef4444",
            "ERROR": "#a855f7",
            "MAINTENANCE": "#3b82f6",
            "INITIALIZING": "#3b82f6"
        }

        color = colors.get(system, "#94a3b8")

        if not sensors["pir_ready"]:
            motion = "WARMUP"
        elif sensors["motion"]:
            motion = "DETECTED"
        else:
            motion = "CLEAR"

        temp_c = self.format_value(
            sensors["temperature_c"], " C"
        )

        temp_f = self.format_value(
            sensors["temperature_f"], " F"
        )

        humidity = self.format_value(
            sensors["humidity"], "%"
        )

        uptime = logging["uptime_seconds"]

        uptime_text = "%02d:%02d:%02d" % (
            uptime // 3600,
            (uptime % 3600) // 60,
            uptime % 60
        )

        cards = [
            ("Temperature", temp_c + " / " + temp_f),
            ("Humidity", humidity),
            ("Environment", sensors["environment_status"]),
            ("Security Mode", security["mode"]),
            ("Motion", motion),
            ("Active Alarms", security["alarm_label"]),
            ("Network", network["state"]),
            ("IP Address", network["ip_address"]),
            ("Signal Strength",
             self.format_value(network["rssi"], " dBm")),
            ("Uptime", uptime_text),
            ("Events Written", logging["events_written"]),
            ("Log Rotations", logging["rotation_count"]),
            ("Security Acknowledged",
             security["security_acknowledged"]),
            ("Environment Acknowledged",
             security["environment_acknowledged"]),
            ("Sensor Error", sensors["sensor_error"]),
            ("Logger Error", logging["last_error"]),
            ("Network Error", network["last_error"])
        ]

        card_html = []

        for label, value in cards:

            if value is None:
                value = "None"

            card_html.append(
                '<div class="card">'
                '<div class="label">%s</div>'
                '<div class="value">%s</div>'
                '</div>'
                % (
                    self.escape_html(label),
                    self.escape_html(value)
                )
            )

        recent_events = self.logger.get_recent(10)

        log_html = self.escape_html(
            "\n".join(recent_events)
        )

        if not log_html:
            log_html = "No events recorded."

        html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport"
      content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="5">
<title>Infrastructure Guardian</title>

<style>
* {
    box-sizing: border-box;
}

body {
    background: #111827;
    color: #f8fafc;
    font-family: Arial, sans-serif;
    margin: 0;
    padding: 24px;
}

.container {
    max-width: 1100px;
    margin: auto;
}

h1 {
    color: #38bdf8;
    margin-bottom: 6px;
}

.subtitle {
    color: #94a3b8;
    margin-bottom: 24px;
}

.status {
    background: #1e293b;
    border-left: 6px solid %s;
    padding: 20px;
    margin-bottom: 20px;
    font-size: 24px;
    font-weight: bold;
    color: %s;
}

.grid {
    display: grid;
    grid-template-columns:
        repeat(auto-fit, minmax(190px, 1fr));
    gap: 14px;
}

.card {
    background: #1e293b;
    border-radius: 8px;
    padding: 18px;
}

.label {
    color: #94a3b8;
    font-size: 13px;
    margin-bottom: 10px;
}

.value {
    font-size: 19px;
    font-weight: bold;
    overflow-wrap: anywhere;
}

pre {
    background: #020617;
    color: #cbd5e1;
    padding: 18px;
    border-radius: 8px;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    font-size: 12px;
}

a {
    color: #38bdf8;
}

footer {
    color: #94a3b8;
    text-align: center;
    margin-top: 25px;
    font-size: 12px;
}
</style>
</head>

<body>
<div class="container">

<h1>Infrastructure Guardian</h1>

<div class="subtitle">
Physical Security and Environmental Monitoring
</div>

<div class="status">
SYSTEM STATUS: %s
</div>

<div class="grid">
%s
</div>

<h2>Recent Event Log</h2>

<pre>%s</pre>

<p>
<a href="/api/status">View JSON Status API</a>
</p>

<footer>
Infrastructure Guardian v%s |
Read-only monitoring |
Refreshes every 5 seconds
</footer>

</div>
</body>
</html>
""" % (
            color,
            color,
            self.escape_html(system),
            "".join(card_html),
            log_html,
            self.escape_html(config.APP_VERSION)
        )

        return html

    def process_request(self, status):
        """Route a completed HTTP request."""

        try:
            first_line = self.request.split(
                b"\r\n", 1
            )[0]

            parts = first_line.decode().split()

            if len(parts) != 3:
                raise ValueError("Invalid request")

            method, path, version = parts

            path = path.split("?", 1)[0]

        except (ValueError, UnicodeError):

            return self.build_response(
                "Bad Request",
                "text/plain",
                "400 Bad Request"
            )

        if method != "GET":

            return self.build_response(
                "Method Not Allowed",
                "text/plain",
                "405 Method Not Allowed"
            )

        if path == "/":

            return self.build_response(
                self.build_dashboard(status)
            )

        if path == "/api/status":

            return self.build_response(
                json.dumps(status),
                "application/json"
            )

        return self.build_response(
            "Not Found",
            "text/plain",
            "404 Not Found"
        )

    def update(self, network_status, status):
        """Service HTTP connections incrementally."""

        if not network_status["connected"]:

            if self.server is not None:
                self.shutdown()

            return

        ip_address = network_status["ip_address"]

        # Restart if the network address changes.
        if (
            self.running
            and ip_address != self.ip_address
        ):
            self.shutdown()

        # Start or retry server initialization.
        if not self.running:

            if time.ticks_diff(
                time.ticks_ms(),
                self.last_start_attempt
            ) >= 5000:

                self.start(ip_address)

            return

        try:

            # Accept one client without blocking.
            if self.client is None:

                try:
                    self.client, address = (
                        self.server.accept()
                    )

                    self.client.setblocking(False)
                    self.client_start = time.ticks_ms()
                    self.last_client_activity = self.client_start

                except OSError as error:

                    if self.would_block(error):
                        return

                    raise

            # Evaluate client lifetime and inactivity.
            now = time.ticks_ms()

            lifetime = time.ticks_diff(
                now, self.client_start
            )

            inactivity = time.ticks_diff(
                now, self.last_client_activity
            )

            # Close unused connections without treating
            # them as failed HTTP transactions.
            if not self.request and not self.response:

                if inactivity >= config.HTTP_IDLE_TIMEOUT_MS:

                    self.idle_connections_closed += 1

                    self.close_client()
                    return

            # Enforce maximum connection lifetime.
            if lifetime >= config.HTTP_MAX_LIFETIME_MS:

                self.client_timeouts += 1

                self.logger.warning(
                    "HTTP",
                    "Maximum client lifetime exceeded"
                )

                self.close_client()
                return

            # Detect stalled HTTP transactions.
            if inactivity >= config.HTTP_CLIENT_TIMEOUT_MS:

                self.client_timeouts += 1

                if self.response:
                    stage = "response transmission"
                else:
                    stage = "request reception"

                self.logger.warning(
                    "HTTP",
                    "Client timed out during %s" % stage
                )

                self.close_client()
                return

            # Receive the request incrementally.
            if not self.response:

                try:
                    data = self.client.recv(512)

                except OSError as error:

                    if self.would_block(error):
                        return

                    raise

                if not data:
                    self.close_client()
                    return

                self.request += data
                self.last_client_activity = time.ticks_ms()

                if len(self.request) > self.MAX_REQUEST_BYTES:

                    self.response = self.build_response(
                        "Request Too Large",
                        "text/plain",
                        "431 Request Header Fields Too Large"
                    )

                elif b"\r\n\r\n" in self.request:

                    self.response = (
                        self.process_request(status)
                    )

                else:
                    return

            # Send only a bounded chunk per update.
            end = (
                self.send_offset
                + self.SEND_CHUNK_BYTES
            )

            chunk = self.response[
                self.send_offset:end
            ]

            try:
                sent = self.client.send(chunk)

            except OSError as error:

                if self.would_block(error):
                    return

                raise

            if not sent:
                self.close_client()
                return

            self.send_offset += sent
            self.last_client_activity = time.ticks_ms()

            if self.send_offset >= len(self.response):

                self.requests_served += 1
                self.close_client()

        except (OSError, ValueError, MemoryError) as error:

            self.last_error = str(error)

            self.logger.error(
                "HTTP",
                "Client operation failed: %s" % error
            )

            self.close_client()

    def get_status(self):
        """Return HTTP server statistics."""

        return {
            "running": self.running,
            "requests_served": self.requests_served,
            "client_timeouts": self.client_timeouts,
            "idle_connections_closed":
                self.idle_connections_closed,
            "last_error": self.last_error
        }