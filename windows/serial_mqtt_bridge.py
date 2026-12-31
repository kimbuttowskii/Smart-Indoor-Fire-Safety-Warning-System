"""Group 3 / FireSafetyUSB v2.0. Run with no arguments for five USB samples.
Close Arduino Serial Monitor first. Opening USB may reset the board.
This program requests physical mode (R), which can activate real outputs.
After provisioning Mobius and Node-RED: --publish --once, or --publish.
Requires pyserial and paho-mqtt 2.x. No credentials in this file.
"""
import argparse
import getpass
import json
import os
import ssl
import sys
import time
from pathlib import Path

DEVICE = "fire-safety-esp32"
TOPIC = f"campus/{DEVICE}/telemetry"
CERTS = Path(__file__).resolve().parent / "certs"
HOST = os.environ.get("FIRE_MQTT_HOST", "gw.grp3.lab")
FLAGS = ("gasDetected", "flameDetected", "ledState", "buzzerState", "servoState")


def parse_frame(line):
    if not line.endswith(b"\n") or len(line) > 1024:
        return None
    try:
        d = json.loads(line.decode("utf-8"))
    except (ValueError, RecursionError):
        return None
    if not isinstance(d, dict) or d.get("device") != DEVICE:
        return None
    if d.get("mode") != "PHYSICAL" or d.get("test") is not False:
        return None
    for field, limit in (("sequence", 0xffffffff), ("uptimeMs", 0xffffffff),
                         ("gasValue", 4095), ("threshold", 4095)):
        if type(d.get(field)) is not int or not 0 <= d[field] <= limit:
            return None
    if any(type(d.get(field)) is not bool for field in FLAGS):
        return None
    if d["threshold"] != 1000:
        return None
    gas, ir = d["gasValue"] >= d["threshold"], d["flameDetected"]
    if tuple(d[k] for k in FLAGS) != (gas, ir, gas or ir, gas or ir, ir):
        return None
    status = ("NORMAL", "GAS WARNING", "INFRARED WARNING", "COMBINED WARNING")[gas + 2*ir]
    if d.get("status") != status:
        return None
    return {k: d[k] for k in ("device", "mode", "test", "sequence", "uptimeMs",
                              "gasValue", "threshold", *FLAGS, "status")}


def start_mqtt():
    import paho.mqtt.client as mqtt
    context = ssl.create_default_context(cafile=str(CERTS / "ca.crt"))
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(str(CERTS / (DEVICE + ".crt")),
                            str(CERTS / (DEVICE + ".key")),
                            password=lambda: getpass.getpass("Private key password: "))
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=DEVICE,
                         protocol=mqtt.MQTTv5, reconnect_on_failure=False)
    client.tls_set_context(context)
    client.connect_timeout = 8
    replies = {}

    def connected(c, userdata, flags, reason, properties):
        replies["connect"] = reason

    def published(c, userdata, mid, reason, properties):
        replies[mid] = reason

    client.on_connect = connected
    client.on_publish = published

    def pump():
        rc = client.loop(timeout=0.05)
        if rc != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError(f"MQTT connection lost ({rc}). Check broker and restart.")

    def wait_for(key):
        deadline = time.monotonic() + 10
        while key not in replies:
            if time.monotonic() > deadline:
                raise TimeoutError("MQTT acknowledgement timed out")
            pump()
        reason = replies.pop(key)
        if reason.is_failure:
            raise RuntimeError(f"Broker rejected request: {reason}")
        return reason

    client.connect(HOST, 8883, keepalive=60)
    print("MQTT CONNACK:", wait_for("connect"))

    def send(d):
        info = client.publish(TOPIC, json.dumps(d, separators=(",", ":")), qos=1, retain=False)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError(f"Publish failed ({info.rc})")
        print("PUBACK:", wait_for(info.mid), TOPIC, "sequence", d["sequence"])

    return client, pump, send


def run(args):
    import serial
    client = None
    if args.publish:
        client, pump, send = start_mqtt()
    else:
        print("USB ONLY | MQTT disabled | requesting five physical readings")
    try:
        with serial.Serial(args.port, 115200, timeout=0.8, write_timeout=2) as port:
            time.sleep(2)
            port.reset_input_buffer()
            port.write(b"R\n")
            print(args.port, "115200 | R sent")
            count = 0
            previous = None
            next_publish = 0
            deadline = time.monotonic() + 12
            while True:
                if client:
                    pump()
                if time.monotonic() > deadline:
                    raise TimeoutError("No fresh valid physical JSON for 12 s. Check port and firmware.")
                line = port.read_until(b"\n", size=1025)
                frame = parse_frame(line)
                if frame is None or frame["sequence"] == previous:
                    continue
                previous = frame["sequence"]
                deadline = time.monotonic() + 12
                if not args.publish:
                    print(json.dumps(frame))
                    count += 1
                    if count == 5:
                        print("PASS | 5 physical frames | 0 MQTT messages")
                        return
                elif time.monotonic() >= next_publish:
                    send(frame)
                    if args.once:
                        return
                    next_publish = time.monotonic() + 10
                    port.reset_input_buffer()
    finally:
        if client is not None:
            client.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default="COM8")
    parser.add_argument("--publish", action="store_true", help="Enable physical MQTT publishing")
    parser.add_argument("--once", action="store_true", help="Stop after one MQTT acknowledgement")
    args = parser.parse_args()
    if args.once and not args.publish:
        parser.error("--once requires --publish")
    try:
        run(args)
    except KeyboardInterrupt:
        print("Bridge stopped")
    except Exception as exc:
        sys.exit(f"ERROR: {type(exc).__name__}: {exc}")
