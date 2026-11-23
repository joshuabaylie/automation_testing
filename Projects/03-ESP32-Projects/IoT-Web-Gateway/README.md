\# ESP32 IoT Web Gateway



\## Project Overview



This project transforms an ESP32 microcontroller into a standalone, Wi-Fi-enabled IoT web gateway using MicroPython. The ESP32 hosts an HTTP server on TCP port 80 and provides an interactive HTML dashboard that allows users on the local network to remotely control a physical LED.



The project demonstrates network communication, socket programming, HTTP request handling, dynamic web page generation, and GPIO hardware control.



\## Hardware Requirements



\- ESP32 development board running MicroPython

\- Green LED

\- 220-ohm resistor

\- Breadboard and jumper wires

\- USB cable for programming and debugging

\- Wi-Fi network



\### Hardware Connections



| Component | Connection |

|---|---|

| ESP32 GPIO 14 | 220-ohm resistor |

| Resistor | LED anode (positive/long leg) |

| LED cathode (negative/short leg) | ESP32 GND |



The LED uses active-high logic. GPIO 14 HIGH turns the LED on, while GPIO 14 LOW turns it off.



\## Software Requirements



\- MicroPython installed on the ESP32

\- Thonny IDE or another compatible MicroPython editor

\- Access to a local Wi-Fi network

\- Web browser on a computer, smartphone, or tablet



\## System Architecture



The ESP32 operates as both the hardware controller and HTTP web server.



\*\*Communication flow:\*\*



1\. The ESP32 connects to the local Wi-Fi network and obtains an IP address.

2\. A TCP socket binds to port 80 and listens for incoming HTTP connections.

3\. A user opens the ESP32's IP address in a web browser.

4\. The ESP32 generates and returns an HTML dashboard.

5\. Clicking SYSTEM ON sends `GET /?relay=on`.

6\. Clicking SYSTEM OFF sends `GET /?relay=off`.

7\. The ESP32 parses the request and updates GPIO 14.

8\. The server returns an updated HTML page displaying the current LED status.



\## Dynamic HTML Dashboard



The web interface is generated directly in MicroPython using a multiline HTML string.



The `web\_page()` function reads the current GPIO state and displays either ONLINE or OFFLINE.



Python's `.format()` method inserts the current status into the HTML response. CSS styling is included in the generated page, with doubled curly braces used to prevent conflicts with Python's string formatting.



The dashboard includes two buttons:



\- \*\*SYSTEM ON:\*\* Sets GPIO 14 HIGH and illuminates the LED.

\- \*\*SYSTEM OFF:\*\* Sets GPIO 14 LOW and turns off the LED.



\## Installation and Execution



1\. Connect the ESP32 to the computer using USB.

2\. Open Thonny and select the MicroPython ESP32 interpreter.

3\. Save `main.py` to the ESP32.

4\. Create a separate `wifi\_credentials.py` file on the ESP32 containing the following variables:



&#x20;  ```python

&#x20;  WIFI\_SSID = "YOUR\_WIFI\_NETWORK"

&#x20;  WIFI\_PASSWORD = "YOUR\_WIFI\_PASSWORD"

&#x20;  ```



5\. Replace the placeholder values with the correct Wi-Fi credentials.

6\. Run `main.py` or restart the ESP32.

7\. Monitor the terminal for the assigned IP address and confirmation that the HTTP server is listening on port 80.

8\. Connect a computer or smartphone to the same local network.

9\. Navigate to `http://<ESP32\_IP\_ADDRESS>` in a browser.

10\. Use the SYSTEM ON and SYSTEM OFF buttons to control the LED.



\## Error Handling



The firmware incorporates several reliability features:



\- Wi-Fi connection timeout to detect connection failures.

\- HTTP request validation before processing commands.

\- Socket timeouts to prevent stalled client connections.

\- Exception handling for socket communication errors.

\- Connection cleanup after each HTTP request.

\- Graceful server shutdown when interrupted.

\- Explicit initialization and shutdown of the LED in the OFF state.



\## Security Considerations



The web gateway is intended for a trusted local network.



The HTTP interface does not implement authentication or encryption. It should not be exposed directly to the public internet.



Wi-Fi credentials are stored separately from the main program and excluded from the public Git repository.



\## Technologies Demonstrated



\- Python and MicroPython

\- ESP32 GPIO control

\- TCP/IP socket programming

\- HTTP GET requests and responses

\- HTML and CSS

\- Wi-Fi networking

\- Error handling and resource management

\- Git and GitHub version control



\## Project Purpose



Developed as Project 3 for a Scripting and Automation course, this project demonstrates the integration of network services, embedded programming, and physical hardware control.



The resulting gateway provides a foundation for more advanced IoT monitoring, remote administration, and automated hardware control applications.

