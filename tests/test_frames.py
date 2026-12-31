"""Offline checks for the USB publisher's frame validation."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "windows"))
from serial_mqtt_bridge import parse_frame


def frame(**changes):
    data = dict(device="fire-safety-esp32", mode="PHYSICAL", test=False,
                sequence=4, uptimeMs=1869, gasValue=54, threshold=1000,
                gasDetected=False, flameDetected=False, ledState=False,
                buzzerState=False, servoState=False, status="NORMAL")
    data.update(changes)
    return json.dumps(data).encode() + b"\n"


class TestFrames(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(parse_frame(frame())["gasValue"], 54)
        self.assertTrue(parse_frame(frame(gasValue=1000, gasDetected=True,
                        buzzerState=True, ledState=True, status="GAS WARNING")))

    def test_reject(self):
        for data in (frame(test=True), frame(mode="DEMONSTRATION"), frame(device="unknown"),
                     frame(gasValue=4096), frame(flameDetected=True), frame(sequence=True),
                     frame()[:-1], b"invalid\n", b"x"*1024 + b"\n"):
            with self.subTest(data=data):
                self.assertIsNone(parse_frame(data))


if __name__ == "__main__":
    unittest.main()
