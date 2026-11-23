
import network
import socket
import time
from machine import Pin
from wifi_credentials import WIFI_SSID, WIFI_PASSWORD

# ==========================================
# ESP32 IoT WEB GATEWAY
# ==========================================

# --- 1. Hardware Configuration ---

relay = Pin(14, Pin.OUT)
relay.value(0)  # Start with LED OFF


# --- 2. Network Configuration ---

wlan = network.WLAN(network.STA_IF)
wlan.active(True)

print("Booting IoT Gateway...")
print("Connecting to Wi-Fi...")

if not wlan.isconnected():
    wlan.connect(WIFI_SSID, WIFI_PASSWORD)

# Wait up to 15 seconds for Wi-Fi
timeout = 15

while not wlan.isconnected() and timeout > 0:
    print("Waiting for Wi-Fi...")
    time.sleep(1)
    timeout -= 1

if not wlan.isconnected():
    raise RuntimeError("Wi-Fi connection failed!")

gateway_ip = wlan.ifconfig()[0]

print("[SYSTEM ONLINE]")
print("Gateway IP:", gateway_ip)
print("Dashboard: http://{}".format(gateway_ip))


# --- 3. HTML Dashboard ---

def web_page():
    """Generate HTML based on current LED state."""

    if relay.value() == 1:
        relay_state = "ONLINE"
    else:
        relay_state = "OFFLINE"

    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>NOC IoT Gateway</title>
        <meta name="viewport"
              content="width=device-width, initial-scale=1">

        <style>
            body {{
                font-family: Arial;
                text-align: center;
                margin-top: 50px;
                background-color: #121212;
                color: white;
            }}

            .btn {{
                padding: 15px 40px;
                font-size: 24px;
                margin: 10px;
                cursor: pointer;
                border: none;
                border-radius: 5px;
            }}

            .btn-on {{
                background-color: #28a745;
                color: white;
            }}

            .btn-off {{
                background-color: #dc3545;
                color: white;
            }}

            .status {{
                font-size: 30px;
                font-weight: bold;
                margin-bottom: 30px;
            }}
        </style>
    </head>

    <body>
        <h1>Remote Hardware Override</h1>

        <div class="status">
            Current Status: {}
        </div>

        <a href="/?relay=on">
            <button class="btn btn-on">SYSTEM ON</button>
        </a>

        <a href="/?relay=off">
            <button class="btn btn-off">SYSTEM OFF</button>
        </a>
    </body>
    </html>
    """.format(relay_state)

    return html


# --- 4. Socket Server ---

server = socket.socket(
    socket.AF_INET,
    socket.SOCK_STREAM
)

server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("0.0.0.0", 80))
server.listen(5)

print("HTTP server listening on port 80...")


# --- 5. Main Server Loop ---

try:
    while True:
        conn = None

        try:
            conn, addr = server.accept()

            print("Incoming connection:", addr)

            conn.settimeout(3)

            request = conn.recv(1024).decode(
                "utf-8",
                "ignore"
            )

            if not request:
                continue

            # Extract the HTTP request line
            request_line = request.split("\r\n")[0]
            print("HTTP Request:", request_line)

            # Check the requested path
            if request_line.startswith("GET /?relay=on "):
                relay.value(1)
                print("Command: LED ON")

            elif request_line.startswith("GET /?relay=off "):
                relay.value(0)
                print("Command: LED OFF")

            # Generate updated dashboard
            html = web_page().encode("utf-8")

            headers = (
                "HTTP/1.1 200 OK\r\n"
                "Content-Type: text/html; charset=utf-8\r\n"
                "Content-Length: {}\r\n"
                "Connection: close\r\n"
                "Cache-Control: no-store\r\n"
                "\r\n"
            ).format(len(html))

            conn.write(headers.encode("utf-8"))
            conn.write(html)

        except OSError as e:
            print("Socket Error:", e)

        finally:
            if conn is not None:
                conn.close()

except KeyboardInterrupt:
    print("Gateway stopped by user.")

finally:
    server.close()
    relay.value(0)
    print("Server socket closed. LED OFF.")
