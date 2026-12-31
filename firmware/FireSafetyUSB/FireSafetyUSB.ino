// Group 3 | Smart Indoor Fire & Safety Warning System | USB v2.0
// Classroom demonstration only. Use an unloaded continuous servo.
// USB Serial 115200: 0 normal, 1 gas, 2 IR, 3 both, D reset demo, R physical.
// No networking or credentials. Each reading is one JSON line.
// Output states are commands. Gas is raw ADC, without calibration.
#include <Arduino.h>
#include <ESP32Servo.h>

constexpr int MQ2_PIN = 34, FLAME_PIN = 27, BUZZER_PIN = 25;
constexpr int LED_PIN = 26, SERVO_PIN = 18;
constexpr int GAS_THRESHOLD = 1000; // Illustrative only, including in physical mode
constexpr int SERVO_STOP = 1500, SERVO_RUN = 1700;
constexpr unsigned long SAMPLE_MS = 500;
Servo ventilationServo;
bool demoMode = true;
int scenario = 0;
int previousPulse = -1;
unsigned long lastSample = 0, sequenceNumber = 0;

const char *jsonBool(bool value) {
  return value ? "true" : "false";
}

void setup() {
  Serial.begin(115200);
  pinMode(MQ2_PIN, INPUT);
  pinMode(FLAME_PIN, INPUT);
  analogReadResolution(12);
  digitalWrite(BUZZER_PIN, HIGH);
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, HIGH);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  ventilationServo.setPeriodHertz(50);
  ventilationServo.attach(SERVO_PIN, 1000, 2000);
  ventilationServo.writeMicroseconds(SERVO_STOP);
  previousPulse = SERVO_STOP;
}

bool readCommands() {
  bool changed = false;
  while (Serial.available() > 0) {
    int c = Serial.read();
    if (c >= '0' && c <= '3') {
      demoMode = true;
      scenario = c - '0';
    } else if (c == 'd' || c == 'D') {
      demoMode = true;
      scenario = 0;
    } else if (c == 'r' || c == 'R') {
      demoMode = false;
    } else {
      continue; // Ignore line endings and unsupported characters
    }
    changed = true;
  }
  return changed;
}

int readGas() {
  if (demoMode) return (scenario & 1) ? 2500 : 500;
  long sum = 0;
  for (int i = 0; i < 10; ++i) {
    sum += analogRead(MQ2_PIN);
    delay(5);
  }
  return sum / 10;
}

void loop() {
  const bool changed = readCommands();
  const unsigned long now = millis();
  if (!changed && now - lastSample < SAMPLE_MS) return;
  lastSample = now;
  const int gasValue = readGas();
  const bool gas = gasValue >= GAS_THRESHOLD;
  const bool flame = demoMode ? (scenario & 2) != 0 : digitalRead(FLAME_PIN) == LOW;
  const bool alarm = gas || flame;
  const int pulse = flame ? SERVO_RUN : SERVO_STOP;
  digitalWrite(LED_PIN, alarm ? HIGH : LOW);
  digitalWrite(BUZZER_PIN, alarm ? LOW : HIGH);
  if (pulse != previousPulse) {
    ventilationServo.writeMicroseconds(pulse);
    previousPulse = pulse;
  }
  const char *status = flame ? (gas ? "COMBINED WARNING" : "INFRARED WARNING")
                             : (gas ? "GAS WARNING" : "NORMAL");
  // The Windows bridge must filter demo frames before publishing live data.
  Serial.printf(
    "{\"device\":\"fire-safety-esp32\",\"mode\":\"%s\",\"test\":%s,"
    "\"sequence\":%lu,\"uptimeMs\":%lu,\"gasValue\":%d,\"threshold\":%d,"
    "\"gasDetected\":%s,\"flameDetected\":%s,\"ledState\":%s,"
    "\"buzzerState\":%s,\"servoState\":%s,\"status\":\"%s\"}\n",
    demoMode ? "DEMONSTRATION" : "PHYSICAL", jsonBool(demoMode),
    ++sequenceNumber, now, gasValue, GAS_THRESHOLD, jsonBool(gas),
    jsonBool(flame), jsonBool(alarm), jsonBool(alarm), jsonBool(flame), status);
}
