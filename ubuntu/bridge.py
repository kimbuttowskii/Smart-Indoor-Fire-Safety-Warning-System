import json
import os
import logging
import re
import uuid

import requests
import paho.mqtt.client as mqtt


# ==========================================
# Group 3 - Secure MQTT to oneM2M Bridge
# Lab 7 and Fire Safety Mini Project
# Version 2.0
# ==========================================

MQTT_HOST = os.environ.get("FIRE_MQTT_HOST", "gw.grp3.lab")
MQTT_PORT = 8883
MQTT_TOPIC = "campus/+/telemetry"
MQTT_CLIENT_ID = "bridge"

CSE = os.environ["MOBIUS_BASE_URL"].rstrip("/")

CA_CERT = "/opt/bridge/pki/ca.crt"
CLIENT_CERT = "/opt/bridge/pki/bridge.crt"
CLIENT_KEY = "/opt/bridge/pki/bridge.key"

HTTP_TIMEOUT = 5

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

log = logging.getLogger("mqtt-mobius-bridge")


# ==========================================
# Forward telemetry to Mobius
# ==========================================

def post_cin(device, payload):

    request_id = "rq-" + uuid.uuid4().hex

    headers = {
        "X-M2M-Origin": "Cbridge",
        "X-M2M-RI": request_id,
        "X-M2M-RVI": "3",
        "Content-Type": "application/json;ty=4",
        "Accept": "application/json"
    }

    url = f"{CSE}/{device}/telemetry"

    body = {
        "m2m:cin": {
            "con": payload
        }
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=body,
            timeout=HTTP_TIMEOUT,
            allow_redirects=False
        )

        rsc = response.headers.get("X-M2M-RSC", "unknown")

        if response.status_code == 201 and rsc == "2001":

            log.info(
                "MOBIUS STORED | device=%s | HTTP=%s | RSC=%s | RI=%s",
                device,
                response.status_code,
                rsc,
                request_id
            )

        else:

            log.warning(
                "MOBIUS WRITE UNCONFIRMED | device=%s | HTTP=%s | RSC=%s",
                device,
                response.status_code,
                rsc
            )

    except requests.exceptions.Timeout:

        log.error(
            "MOBIUS TIMEOUT | device=%s | RI=%s",
            device,
            request_id
        )

    except requests.exceptions.RequestException as error:

        log.error(
            "MOBIUS REQUEST ERROR | device=%s | error=%s",
            device,
            type(error).__name__
        )


# ==========================================
# MQTT connection callback
# ==========================================

def on_connect(client, userdata, flags, reason_code, properties):

    if reason_code.is_failure:

        log.error(
            "MQTT CONNECTION FAILED | reason=%s",
            reason_code
        )
        return

    log.info(
        "MQTT CONNECTED | broker=%s | port=%s",
        MQTT_HOST,
        MQTT_PORT
    )

    result, mid = client.subscribe(
        MQTT_TOPIC,
        qos=0
    )

    if result == mqtt.MQTT_ERR_SUCCESS:

        log.info(
            "SUBSCRIPTION REQUESTED | topic=%s | mid=%s",
            MQTT_TOPIC,
            mid
        )

    else:

        log.error(
            "SUBSCRIPTION REQUEST FAILED | result=%s",
            result
        )


# ==========================================
# MQTT subscription confirmation
# ==========================================

def on_subscribe(
    client, userdata, mid, reason_codes, properties
):

    if not reason_codes or any(
        code.is_failure for code in reason_codes
    ):

        log.error(
            "MQTT SUBSCRIPTION DENIED | topic=%s",
            MQTT_TOPIC
        )
        return

    log.info(
        "MQTT SUBSCRIBED | topic=%s | QoS=%s",
        MQTT_TOPIC,
        reason_codes[0].value
    )


# ==========================================
# MQTT disconnection callback
# ==========================================

def on_disconnect(
    client, userdata, disconnect_flags,
    reason_code, properties
):

    if reason_code.is_failure:

        log.warning(
            "MQTT DISCONNECTED | reason=%s | reconnecting",
            reason_code
        )

    else:

        log.info("MQTT DISCONNECTED")


# ==========================================
# Process incoming telemetry
# ==========================================

def on_message(client, userdata, msg):

    topic_parts = msg.topic.split("/")

    if (
        len(topic_parts) != 3
        or topic_parts[0] != "campus"
        or topic_parts[2] != "telemetry"
    ):
        log.warning("INVALID MQTT TOPIC")
        return

    device = topic_parts[1]

    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", device):
        log.warning("INVALID DEVICE IDENTIFIER")
        return

    try:

        payload = json.loads(
            msg.payload.decode("utf-8")
        )

        if not isinstance(payload, dict):

            log.warning(
                "INVALID PAYLOAD FORMAT | device=%s",
                device
            )
            return

        if (
            "device" in payload
            and payload["device"] != device
        ):

            log.warning(
                "DEVICE ID MISMATCH | topic_device=%s",
                device
            )
            return

        log.info(
            "MQTT RECEIVED | device=%s | bytes=%s",
            device,
            len(msg.payload)
        )

        post_cin(device, payload)

    except (UnicodeDecodeError, ValueError, RecursionError):

        log.warning(
            "INVALID JSON PAYLOAD | device=%s",
            device
        )


# ==========================================
# Main bridge service
# ==========================================

def main():

    log.info("Starting Group 3 MQTT-to-Mobius Bridge")

    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id=MQTT_CLIENT_ID,
        protocol=mqtt.MQTTv311
    )

    client.tls_set(
        ca_certs=CA_CERT,
        certfile=CLIENT_CERT,
        keyfile=CLIENT_KEY
    )

    client.on_connect = on_connect
    client.on_subscribe = on_subscribe
    client.on_disconnect = on_disconnect
    client.on_message = on_message

    client.reconnect_delay_set(
        min_delay=1,
        max_delay=60
    )

    client.connect_async(
        MQTT_HOST,
        MQTT_PORT,
        keepalive=60
    )

    client.loop_forever(
        retry_first_connection=True
    )


if __name__ == "__main__":
    main()
