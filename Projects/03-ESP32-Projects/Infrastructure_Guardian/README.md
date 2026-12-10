# Infrastructure Guardian

#Networked Physical Security and Environmental Monitoring Appliance

## Project Overview

Infrastructure Guardian is an ESP32-based monitoring appliance designed to demonstrate automated physical security and environmental monitoring for server rooms, network closets, and other infrastructure spaces.
It combines temperature and humidity monitoring, motion detection, local alarms, persistent event logging, and a browser-accessible dashboard in a single embedded system.
The appliance operates independently of a host computer. A computer or mobile device on the same network can view its status through an HTTP dashboard, while external scripts can retrieve structured JSON telemetry through its status API. Local monitoring continues when network connectivity is unavailable.
This project was developed as the final capstone for the Scripting and Automation course at Laramie County Community College (LCCC), applying concepts from information technology, cybersecurity, embedded programming, networking, and automation.

## Features

- DHT11 temperature and relative humidity monitoring.
- PIR motion detection with a startup stabilization period.
- Armed and maintenance security modes.
- Physical alarm acknowledgment without automatically clearing the underlying condition.
- Local SSD1306 OLED display, RGB status indicator, and audible buzzer.
- Configurable environmental warning and critical thresholds.
- Wi-Fi connection management with automatic retry and recovery.
- Read only HTTP dashboard with automatic five second refresh.
- JSON status API for host side automation and health monitoring.
- Persistent, severity based event logging with log rotation.
- Nonblocking socket handling, request size limits, and client timeouts.
- Protected application loop, diagnostic counters, and resource cleanup.
- Automatic startup when powered independently.

## Hardware Requirements

| Component | Quantity | Purpose |
| --- | --- | --- |
| ESP32 development board (30-pin) | 1 | Application controller and Wi-Fi interface |
| DHT11 sensor module | 1 | Temperature and humidity input |
| HC-SR501 PIR sensor | 1 | Motion input |
| SSD1306 128 × 64 I2C OLED | 1 | Local status display |
| RGB LED | 1 | Visual status indication |
| Active buzzer | 1 | Audible alarm |
| 2N2222A NPN transistor | 1 | Buzzer switching circuit |
| Momentary push buttons | 2 | Mode selection and acknowledgment |
| 220 Ω resistors | 3 | RGB LED current limiting |
| 1 kΩ and 10 kΩ resistors | 1 each | Buzzer transistor base drive and pull down |
| Breadboards and jumper wires | As needed | Circuit assembly |
| Suitable USB power supply and cable | 1 | Independent operation |

### GPIO Assignment

| Component | Signal | ESP32 GPIO |
| --- | --- | --- |
| DHT11 | Data | 14 |
| PIR | Motion output | 27 |
| RGB LED | Red | 25 |
| RGB LED | Green | 26 |
| RGB LED | Blue | 33 |
| Buzzer transistor | Control | 32 |
| Mode button | Active low input | 13 |
| Acknowledgment button | Active-low input | 23 |
| OLED | I2C SDA | 21 |
| OLED | I2C SCL | 22 |

The OLED uses I2C address `0x3C` and a configured bus frequency of 100 kHz. The buttons use internal pull-up resistors and connect to ground when pressed.

**Electrical precautions:** ESP32 GPIO pins are not 5 V tolerant. Verify module supply requirements and signal voltage before connecting hardware.
Use a common ground, individual current limiting resistors for the RGB channels, and a transistor driver for the buzzer.
Verify the transistor pinout against the actual component rather than assuming that all packages share the same pin arrangement.

The tested DHT11 module has DATA, VCC, and GND terminals from left to right in the orientation used during assembly; verify the orientation and markings of your own module before wiring.
The final circuit diagram should be consulted alongside this table once included in the repository.

## Software Architecture

The application uses modular MicroPython classes to separate hardware acquisition, security decisions, physical outputs, logging, and network services.

```
flowchart TD
    D[DHT11 and PIR] --> S[SensorManager]
    B[Physical buttons] --> Q[SecurityManager]
    S --> M[main.py application controller]
    M --> Q
    Q --> M
    M --> I[IndicatorManager]
    I --> O[OLED, RGB LED and buzzer]
    M --> L[EventLogger]
    L --> F[Flash log files]
    M --> N[NetworkManager]
    M --> W[WebServer]
    N --> W
    L --> W
    W --> H[Browser dashboard]
    W --> P[PowerShell JSON client]
    C[config.py] -. Shared settings .-> M
```

| File | Responsibility |
| --- | --- |
| `main.py` | Application lifecycle, subsystem coordination, event tracking, diagnostics and protected loop |
| `config.py` | GPIO assignments, thresholds, timing and storage settings |
| `sensors.py` | Scheduled DHT11 acquisition, PIR warm up and motion monitoring |
| `security.py` | Button handling, security modes, alarm decisions and acknowledgment |
| `indicators.py` | OLED display, RGB status indication and buzzer patterns |
| `event_logger.py` | Persistent event records, rotation and recent event retrieval |
| `network_manager.py` | Wi-Fi connectivity, timeout handling and reconnection |
| `web_server.py` | HTTP dashboard, JSON API and incremental socket processing |
| `ssd1306.py` | OLED display driver |
| `wifi_credentials.py` | Local Wi-Fi configuration; excluded from version control |
| `tests/` | Component and subsystem validation scripts |

### Application Data Loop

1. Acquire current environmental and motion sensor states.
2. Evaluate security mode, button inputs, and alarm conditions.
3. Update the RGB indicator and audible alarm.
4. Record meaningful state transitions in persistent storage.
5. Maintain Wi-Fi connectivity and update the OLED display.
6. Build a shared status snapshot and service HTTP clients.
7. Report diagnostics, perform periodic memory cleanup, and repeat.

Local alarm decisions precede HTTP processing. The configured loop delay is 20 ms; actual cycle duration also depends on sensor, filesystem, display, and networking operations.

## Installation and Deployment

### Prerequisites

- ESP32 with compatible MicroPython firmware installed.
- Thonny or another MicroPython compatible development environment.
- Completed hardware circuit using the GPIO assignments above.
- Compatible 2.4 GHz Wi-Fi network or personal hotspot.
- Windows PowerShell or another HTTP capable client for optional API testing.

### 1. Obtain the project

```powershell
git clone https://github.com/joshuabaylie/automation_testing.git
cd automation_testing/Projects/03-ESP32-Projects/Infrastructure_Guardian
```

### 2. Configure the development environment

Connect the ESP32 through USB, select the MicroPython (ESP32) interpreter in Thonny, and select the appropriate serial port. Install compatible MicroPython firmware if it is not already present.

### 3. Configure Wi-Fi credentials

Create a file named `wifi_credentials.py` on the ESP32 filesystem:

```python
WIFI_SSID = "Your_Network_Name"
WIFI_PASSWORD = "Your_Network_Password"
```

Use your actual network credentials only in the private local file. Do not commit this file or include credentials in screenshots, logs, or documentation.

### 4. Review application configuration

The following settings describe the v1.0.0 production configuration:

| Setting | Value |
| --- | --- |
| `TEMP_WARNING` | 28.0 °C |
| `TEMP_CRITICAL` | 35.0 °C |
| `START_ARMED` | `True` |
| `DHT_READ_INTERVAL_MS` | 3000 |
| `PIR_WARMUP_MS` | 60000 |
| `BUTTON_DEBOUNCE_MS` | 50 |
| `HTTP_PORT` | 80 |
| `WIFI_TIMEOUT_MS` | 15000 |
| `WIFI_RETRY_INTERVAL_MS` | 30000 |
| `HTTP_IDLE_TIMEOUT_MS` | 1000 |
| `HTTP_CLIENT_TIMEOUT_MS` | 3000 |
| `HTTP_MAX_LIFETIME_MS` | 10000 |
| `LOG_MAX_BYTES` | 32768 |

Adjust the RGB common anode setting and buzzer polarity only as required by the installed hardware. Environmental thresholds are configurable prototype settings, not certified equipment operating limits.

### 5. Upload application files

Save the following files to the root of the ESP32 filesystem using Thonny:

```text
/
├── main.py
├── config.py
├── sensors.py
├── security.py
├── indicators.py
├── event_logger.py
├── network_manager.py
├── web_server.py
├── ssd1306.py
└── wifi_credentials.py
```

Run `main.py` and observe the startup diagnostics. After verifying operation, restart the ESP32. MicroPython automatically executes `main.py` on startup. The appliance can then be disconnected from the development computer and powered from an independent USB supply.

Allow approx. 60 seconds for PIR stabilization before testing motion alarms.

## Operation

### Security Modes

| Mode | Behavior |
| --- | --- |
| Armed | Motion detection can activate a security alarm. Environmental monitoring remains active. |
| Maintenance | Motion is still monitored, but security alarms are suppressed. Environmental monitoring remains active. |

Press the mode button to switch between armed and maintenance modes. Press the acknowledgment button to silence an active audible alarm without treating the underlying condition as resolved. Repeat incidents can activate alarms again according to the security logic.

### Environmental Monitoring

| Temperature | State |
| --- | --- |
| Below 28 °C | Normal |
| 28 °C to below 35 °C | Warning |
| 35 °C or above | Critical |
| Reading unavailable | Sensor error |

Humidity is displayed and reported as telemetry; humidity-based alarm thresholds are not implemented.

### Visual and Audible Indicators

| RGB indication | Meaning |
| --- | --- |
| Green | Normal operation |
| Yellow | Environmental warning |
| Red | Critical environmental or security alarm |
| Blue | Maintenance or initialization |
| Purple | Error condition |

The displayed system state and alarm label provide additional context when multiple conditions occur.
Distinct buzzer patterns identify security and environmental alarms. Acknowledgment silences the applicable audible alarm while status information remains available.

## Network Dashboard and JSON API

After the ESP32 connects to Wi-Fi, locate its assigned IP address in the serial diagnostics. From a device on the same reachable network, open `http://<ESP32-IP>/` in a browser.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/` | Human-readable dashboard |
| GET | `/api/status` | Machine-readable JSON status |

The dashboard reports environmental measurements, security mode, motion state, active alarms, acknowledgment status, Wi-Fi health, uptime, and recent event records. It refreshes automatically every five seconds.

Unknown routes return HTTP 404, unsupported methods return HTTP 405, and oversized request headers return HTTP 431. The server handles one active client at a time and closes connections after serving a response.

### Host Integration with PowerShell

The following example retrieves and parses the JSON API using PowerShell. Replace the example address with the appliance's current IP address.

```powershell
$GuardianIP = "192.168.1.69"
$status = Invoke-RestMethod -Uri "http://$GuardianIP/api/status" -TimeoutSec 15

[PSCustomObject]@{
    TemperatureC = $status.sensors.temperature_c
    Humidity     = $status.sensors.humidity
    Mode         = $status.security.mode
    System       = $status.security.system_status
    Motion       = $status.sensors.motion
    Network      = $status.network.state
    Uptime       = $status.logging.uptime_seconds
    Requests     = $status.http.requests_served
    IdleClosed   = $status.http.idle_connections_closed
    Timeouts     = $status.http.client_timeouts
    LoopErrors   = $status.health.loop_errors
    FreeMemory   = $status.health.free_memory_bytes
}
```

This demonstrates meaningful host interaction: the ESP32 acquires physical data, exposes it through HTTP, and the host parses the JSON into structured monitoring information. No external cloud API or internet connection is required.

## Persistent Event Logging

Events are recorded to `guardian.log` in the ESP32 flash filesystem. When the configured 32 KiB limit is reached, the active log is rotated to `guardian.old.log`. The previous backup is replaced, limiting retained log data to approximately 64 KiB across two generations.

| Severity | Example |
| --- | --- |
| INFO | Startup, successful Wi-Fi connection, alarm acknowledgment |
| WARNING | Elevated temperature, maintenance mode, network loss |
| ERROR | Sensor communication failure or filesystem error |
| CRITICAL | Critical temperature or motion alarm |

Illustrative record:

```text
UNSYNCED | UP:102s | CRITICAL | SECURITY | Motion alarm triggered
```

Events are logged primarily on state changes rather than every sensor reading to reduce unnecessary flash writes. Records survive normal restarts.
Absolute timestamps are explicitly marked `UNSYNCED` because NTP synchronization is not implemented in this release; uptime provides relative timing within a boot session.

## Reliability and Security

- Local monitoring does not require an active Wi-Fi connection.
- Wi-Fi failures trigger timed retries rather than a blocking connection wait loop.
- The HTTP server closes sockets when connectivity is lost and restarts when connectivity returns.
- Idle connections are counted separately from stalled HTTP transactions.
- Inactivity and maximum connection lifetime limits prevent indefinite client occupation.
- Incoming HTTP headers are bounded to 2 KiB, and responses are transmitted incrementally.
- HTML escaping and log message sanitization reduce basic injection risks.
- Application exceptions are tracked, and shutdown attempts to release resources independently.
- Remote monitoring is read only; mode switching and alarm acknowledgment require physical interaction.

**Deployment boundary:** The HTTP interface is unencrypted and unauthenticated. Use a trusted local test network. Do not expose port 80 to the public internet. Credentials are excluded from Git but are not encrypted on the device filesystem.

## Testing and Validation

Development followed an incremental approach: individual hardware testing, software module testing, subsystem integration, and final standalone functional testing.

| Test area | Reported result |
| --- | --- |
| DHT11, PIR, OLED, RGB LED, buzzer and buttons | Passed |
| Environmental and security integration | Passed |
| Persistent logging, rotation and recovery | Passed |
| Wi-Fi and HTTP subsystem checks | Passed |
| Browser dashboard and JSON API | Passed |
| HTTP timeout regression correction | Passed functional retest |
| Final integrated application on independent power | Passed |

Results reflect developer performed functional testing on the assembled prototype. They are not formal performance benchmarks, security certification, or long duration reliability guarantees.

### Troubleshooting Highlights

| Incident | Investigation and resolution |
| --- | --- |
| DHT11 communication timeout | Identified incorrect connections on an unlabeled sensor module, corrected wiring, and verified the original test script. |
| Continuously energized buzzer | Used diode testing, voltage measurements, and circuit isolation to identify transistor orientation and an unintended ground path. Corrected the circuit and retested. |
| HTTP client timeout warnings | Isolated browser related behavior using PowerShell API requests. Introduced separate idle, inactivity, and maximum lifetime limits. Corrected an indentation regression that prematurely closed connections, then verified dashboard operation. |

The initial browser timeout cause was suspected to involve unused browser connections; the subsequent indentation defect was confirmed. The corrected application passed functional retesting.

### AI-Assisted Development

ChatGPT was used as a development and troubleshooting aid for architecture planning, code generation, debugging, and documentation. Prompts included specific symptoms, screenshots, code excerpts, electrical measurements, and test results. 
Suggestions were evaluated through physical measurements, isolated component tests, and integration testing before being accepted into the working application. AI-generated code was not treated as inherently correct; the HTTP regression illustrates the importance of inspecting and testing proposed changes.

## Troubleshooting Guide

| Symptom | Suggested checks |
| --- | --- |
| DHT11 timeout | Verify data pin, supply, ground, and actual module pinout. |
| OLED blank | Check power, SDA/SCL wiring, I2C address, and driver availability. |
| PIR not responding | Allow warm-up to finish; verify supply, output voltage and sensor settings. |
| Buzzer continuously active | Check transistor pinout, GPIO polarity, and unintended ground paths. |
| Wi-Fi remains offline | Verify credentials, 2.4 GHz compatibility and access point availability. |
| Dashboard unavailable | Verify current IP, network reachability, port 80, and HTTP server state. |
| HTTP timeout warnings | Inspect API timeout counters and distinguish idle connections from stalled transactions. |
| Repeated application errors | Review serial diagnostics and persistent logs; inspect module interfaces and configuration. |

## Version Control

The project is maintained in the [Automation Testing repository](https://github.com/joshuabaylie/automation_testing). Source code, tests, and project documentation are tracked using Git and backed up to GitHub.

Recommended `.gitignore` entries:

```gitignore
wifi_credentials.py
guardian.log
guardian.old.log
test_*.log
__pycache__/
*.pyc
```

Verify staged files before every commit. Runtime logs and private credentials should not be published.

## Known Limitations

- This is an educational prototype, not a certified security, fire detection, or environmental safety system.
- PIR motion detection does not establish identity or authorization.
- The DHT11 has limited measurement accuracy and resolution.
- HTTP traffic is not encrypted or authenticated.
- Persistent logs are not tamper resistant; rotation removes older records, and sudden power loss may interrupt a write.
- Absolute timestamps are not synchronized.
- Some hardware, filesystem, and firmware operations are synchronous; the application does not guarantee hard real time behavior.
- Recovery from every possible hardware or software failure is not guaranteed.

## Future Development

With an additional three months and a dedicated budget, the project could be expanded in three stages:

1. **Security hardening:** authenticated monitoring, encrypted transport, NTP synchronization, and improved audit integrity.
2. **Hardware expansion:** RFID access control, enclosure tamper detection, automated cooling, and a dedicated enclosure.
3. **Infrastructure integration:** MQTT telemetry, centralized logging, remote notifications, and multi-device monitoring.

These features are proposed enhancements and are not implemented in v1.0.0.

## Author and Acknowledgments

Developed by Joshua Baylie as a Scripting and Automation capstone at Laramie County Community College.

The project brings together embedded systems, network services, automation, and cybersecurity principles. Development was supported by course instruction, incremental testing, and AI-assisted troubleshooting.