# Smart Indoor Fire & Safety Warning System

**UniKL MIIT · IoT Application Security · Group 1**

An ESP32 reads an MQ-2 module and an infrared sensor, controls three outputs locally and sends JSON over USB. A Windows Python publisher forwards physical readings to Mosquitto. Node-RED displays the readings and security events while a separate Ubuntu service stores telemetry in Mobius oneM2M.

![Fire dashboard showing an MQ-2 reading of 56 ADC, actuator commands and a one-hour trend](docs/fire.webp)   
<img width="1280" height="441" alt="image" src="https://github.com/user-attachments/assets/61b3143a-1f54-4908-b6ff-b10c2f74e475" />

> **Classroom prototype.** The ADC threshold is illustrative and uncalibrated. The dashboard reports commands, with no actuator feedback. Never rely on this project for life safety. Use the software test cases for warning scenarios. Keep the servo unloaded and do not use flames, smoke or released gas.

[Setup guide](docs/setup.md) · [Lab results and limitations](docs/validation.md) · [Node-RED flow](node-red/Lab7-FireSafety.json)

## How data moves

```mermaid
flowchart TD
  E[ESP32] -->|USB Serial| W[Windows publisher]
  W -->|MQTT with mutual TLS| M[Mosquitto]
  M -->|Telemetry| B[Ubuntu bridge]
  B -->|HTTP in the lab| C[Mobius oneM2M]
  M -->|Telemetry and security logs| N[Node-RED]
  T[Synthetic test buttons] --> N
  N --> F[Physical readings]
  N --> S[Security monitoring]
  N --> L[Separate JSONL logs]
```

The ESP32 uses USB without Wi-Fi. The publisher accepts only consistent physical frames for `fire-safety-esp32`. It publishes approximately every 10 seconds to `campus/fire-safety-esp32/telemetry` at QoS 1 with retention disabled. The Ubuntu bridge subscribes at QoS 0. Check Mobius independently of the MQTT acknowledgement.

## Quick start

Use PowerShell from the repository root after flashing the sketch and checking the hardware in the [setup guide](docs/setup.md). Close Arduino Serial Monitor before running Python. The USB check sends `R`, which enables physical mode and can activate outputs.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r windows\requirements.txt
.\.venv\Scripts\python.exe -m serial.tools.list_ports
.\.venv\Scripts\python.exe windows\serial_mqtt_bridge.py --port COM8
```

Replace COM8 with your port. Expect five valid frames. After configuring the broker and certificates, add `--publish --once` for one message or `--publish` for continuous operation.

## Security monitoring

![Security dashboard showing live events and synthetic tests in separate panels](docs/security.webp)

The security page distinguishes physical warnings from security alerts. It tracks unknown devices, publishing bursts, implausible values, statistical anomalies, invalid messages and authentication events. The dashboard marks a device stale after 30 seconds without fresh valid telemetry.

| Folder | Contents |
| --- | --- |
| [firmware](firmware/FireSafetyUSB/FireSafetyUSB.ino) | Arduino sketch for the ESP32 |
| [windows](windows) | USB diagnostic, MQTT publisher and Python dependencies |
| [ubuntu](ubuntu) | MQTT-to-Mobius bridge and example systemd service |
| [node-red](node-red) | Complete two-tab flow and offline checks |
| [config](config) | Mosquitto, topic ACL and oneM2M resource examples |
| [tests](tests) | Python validation tests and C++ hardware stubs |

## Offline checks

Run from the repository root with Python 3, Node.js 20+ and a C++ compiler. No certificates, broker or board are needed. The final two lines use a Linux shell.

```bash
python3 -B tests/test_frames.py
node node-red/check-flow.js
g++ -std=c++17 -Itests/mock -Ifirmware tests/firmware.cpp -o /tmp/fire-check
/tmp/fire-check
```

These checks exercise local logic. A real board build and live service tests are separate steps.

## Release scope

This source package assumes an existing Lab 7 environment. It excludes the VM, database, Docker volumes, private keys, certificates, credentials and raw logs. Configuration examples describe the integration points. Keep private material outside Git, including when using GitHub's browser uploader.

The packaged flow extends the 90-object export with two test buttons reconstructed from recorded ST10 and ST11 messages. It also corrects the test baseline reset wiring. Host addresses are configurable and the USB diagnostic is a recreated helper. See [validation notes](docs/validation.md) before comparing this release to the live installation.
