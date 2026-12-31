# Setup guide

[Back to README](../README.md)

## 1. Board and serial modes

Use an ESP32 DevKit with the Arduino ESP32 board package and ESP32Servo. Select **ESP32 Dev Module**, open [FireSafetyUSB.ino](../firmware/FireSafetyUSB/FireSafetyUSB.ino) and upload. The sketch starts in demonstration mode and emits a JSON line every 500 ms at 115200 baud.

| Module | GPIO | Firmware convention |
| --- | --- | --- |
| MQ-2 analog output | 34 | Raw 12-bit ADC, warning at 1000 or above |
| IR sensor digital output | 27 | Active low |
| Buzzer driver | 25 | Active low |
| LED with series resistor | 26 | Active high |
| Continuous servo signal | 18 | 1500 µs stop command, 1700 µs rotation command |

Use 3.3 V compatible signals at the ESP32. A 5 V sensor output requires appropriate voltage scaling before connection. Use suitable output drivers, a correctly rated supply for the servo and modules, and a common ground. Keep moving parts clear. The neutral pulse can vary between servos.

| Serial input | Scenario | LED and buzzer | Servo |
| --- | --- | --- | --- |
| D or 0 | Demo normal | Off | Stop |
| 1 | Demo gas | On | Stop |
| 2 | Demo infrared | On | Run |
| 3 | Demo combined | On | Run |
| R | Physical mode | Based on sensors | Based on IR |

Demo commands can operate real hardware. The Node-RED test buttons instead inject messages locally. The Windows publisher requests physical mode on opening the port.

## 2. MQTT identities

The examples assume an existing CA, valid client certificates, a current revocation list and a broker reachable as `gw.grp3.lab` on port 8883. The broker certificate must match the hostname or IP used. Compare [listener settings](../config/mosquitto.conf.example) and [topic permissions](../config/acl.example) with your lab. Avoid adding duplicate listeners. The global topic patterns apply to all authenticated users.

| Certificate CN | Files required on that machine |
| --- | --- |
| fire-safety-esp32 | windows/certs/ca.crt, fire-safety-esp32.crt and fire-safety-esp32.key in the same directory |
| bridge | /opt/bridge/pki/ca.crt, bridge.crt and bridge.key |
| dashboard | /pki/ca.crt, dashboard.crt and dashboard.key inside Node-RED |

Provision these privately. Restrict each key to its service account. The interactive publisher prompts for the key password. The unattended service requires a key it can load without an interactive prompt. Do not distribute the CA private key.

## 3. Mobius and Ubuntu bridge

Review the [resource examples](../config/mobius-resources.example.json) as three separate resource bodies. The AE fields are illustrative. Use the existing AE under /Mobius, its fireSafetyACP and telemetry container. The container references that policy. The owner has full access, Cbridge can create and Cdashboard can retrieve. Check your CSE supports the bridge's RVI 3 and the dashboard checks using 2a.

For a fresh lab service, use a dedicated bridge account and group. Place bridge.py and requirements.txt from ubuntu in /opt/bridge. Provision the keys above. From /opt/bridge run the following with appropriate installation permissions.

```bash
python3 -m venv venv
venv/bin/python -m pip install -r requirements.txt
```

Copy ubuntu/bridge.env.example to /etc/fire-safety-bridge.env. Set MOBIUS_BASE_URL to your actual CSE root including /Mobius. The example host is intentionally invalid. Use the existing lab HTTP endpoint only on an isolated network. MQTT TLS ends at the broker. Protect the Mobius hop independently, including authentication of the originator.

For a new instance, install ubuntu/bridge.service.example as /etc/systemd/system/bridge.service, run `sudo systemctl daemon-reload` and `sudo systemctl enable --now bridge.service`. Review `sudo journalctl -u bridge.service -f`. Preserve an existing service and avoid simultaneous clients using the same ID. The bridge accepts JSON objects on campus/+/telemetry and checks topic and device consistency. It has no persistent retry queue or independent physical-only filter.

## 4. Node-RED

Use a separate, empty Node-RED 4 instance for review with @flowfuse/node-red-dashboard and node-red-node-tail installed. Back up the current runtime privately. The JSON contains both tabs and configuration nodes. Import the entire file once into the empty editor. Do not append it to your active Lab 7 flow. Keep the review instance disconnected from the live broker until the client ID is unique.

- Ensure the configured broker and TLS server name match your certificate. Mount /pki read-only.
- Provide writable /data/security-evidence and a read-only /logs/nginx/onem2m.json for the existing log source. Gateway security messages require the lab log shipper.
- Restrict editor, dashboard and /onem2m/notify access to trusted lab clients. The export excludes runtime authentication settings.
- Open [Fire safety](http://127.0.0.1:1880/dashboard/page1) and [Security monitoring](http://127.0.0.1:1880/dashboard/security) on the lab host. Dashboard counters are session totals. The JSONL files can include earlier sessions.

## 5. Run and verify

After the README USB check, run one publisher at a time in PowerShell. Set FIRE_MQTT_HOST only when overriding gw.grp3.lab.

```powershell
.\.venv\Scripts\python.exe windows\serial_mqtt_bridge.py --port COM8 --publish --once
.\.venv\Scripts\python.exe -u windows\serial_mqtt_bridge.py --port COM8 --publish
```

Look for CONNACK and PUBACK, a recent physical reading on both pages and MOBIUS STORED with HTTP 201 and RSC 2001. Compare the sequence and ADC with the latest Mobius content. In a Linux shell with MOBIUS_BASE_URL set, run this read-only check.

```bash
curl -fsS --max-time 10 -H 'X-M2M-Origin: Cdashboard' \
  -H "X-M2M-RI: verify-$(date +%s%N)" -H 'X-M2M-RVI: 2a' \
  -H 'Accept: application/json' "${MOBIUS_BASE_URL%/}/fire-safety-esp32/telemetry/la" |
  python3 -m json.tool
```

Stop the publisher with Ctrl+C. If COM8 is busy, close other serial apps. If no fresh valid frame arrives for 12 seconds, the publisher exits. Run the following standalone check before restarting. It opens the port in physical mode with MQTT disabled.

```powershell
.\.venv\Scripts\python.exe -u windows\usb_diagnostic.py --port COM8 --seconds 300
```
