"""Read physical frames locally. This sends R and can activate outputs."""
import argparse
import time

import serial
from serial_mqtt_bridge import parse_frame


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default="COM8")
    parser.add_argument("--seconds", type=int, default=300)
    args = parser.parse_args()
    if args.seconds < 1:
        parser.error("--seconds must be positive")
    valid = rejected = timeouts = 0
    with serial.Serial(args.port, 115200, timeout=1, write_timeout=2) as port:
        time.sleep(2)
        port.reset_input_buffer()
        port.write(b"R\n")
        end = time.monotonic() + args.seconds
        report = 0
        while time.monotonic() < end:
            line = port.read_until(b"\n", size=1025)
            if not line:
                timeouts += 1
                continue
            frame = parse_frame(line)
            if frame is None:
                rejected += 1
                continue
            valid += 1
            if time.monotonic() >= report:
                print(time.strftime("%H:%M:%S"), "sequence", frame["sequence"],
                      "ADC", frame["gasValue"], "uptime", frame["uptimeMs"], frame["status"])
                report = time.monotonic() + 10
    print("Valid frames:", valid, "Rejected frames:", rejected, "Serial timeouts:", timeouts)
    if not valid or rejected or timeouts:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
