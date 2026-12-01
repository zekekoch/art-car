// M1 Core bench test, Teensy 4.1.
//
// Open the Serial Monitor (any baud rate). The sketch prints every input twice a
// second and takes one-letter commands to drive the outputs. Nothing here needs
// U4 (CAN), D3 or C2, so it runs on a board that is waiting for those parts.
//
// Board power: USB alone runs the Teensy and its own 3.3 V. The sense inputs,
// +5V, +3V3_SENS and the lights LED test also need 12 V or 24 V on J1.
//
// Digital inputs have the Teensy's pull-down on, so an open pin reads 0.
//   SAFE_OK, NEUTRAL (J10 pins 1 and 5): touch to +5V (J10 pin 4). They are divided on the board.
//   ALARM, INPOS (J12 pins 4 and 5), BRAKE_FAULT (J13 pin 6): touch to +3V3 ONLY (J11 pin 7).
//   Never put 5 V on those three: they go straight to the Teensy.

#include <Wire.h>

struct Out { char key; uint8_t pin; const char *name; const char *where; };
const Out OUTS[] = {
  {'f',  2, "FWD",       "J11 pin 4"},
  {'r',  3, "REV",       "J11 pin 5"},
  {'1',  4, "FS1",       "J11 pin 6"},
  {'s',  6, "STEP",      "J12 pin 1"},
  {'d',  7, "DIR",       "J12 pin 2"},
  {'e',  8, "ENA",       "J12 pin 3"},
  {'p', 11, "BRAKE_PWM", "J13 pin 4"},
  {'b', 12, "BRAKE_DIR", "J13 pin 5"},
  {'h', 28, "HEARTBEAT", "J10 pin 2"},
  {'l', 29, "LIGHTS_TX", "LED across J8, anode on pin 1"},
};
const int N_OUT = sizeof(OUTS) / sizeof(OUTS[0]);

struct In { uint8_t pin; const char *name; };
const In INS[] = {
  {32, "SAFE_OK"}, {33, "NEUTRAL"}, {9, "ALARM"}, {10, "INPOS"}, {24, "BRAKE_FAULT"},
};
const int N_IN = sizeof(INS) / sizeof(INS[0]);

// Analog inputs. scale turns the pin voltage back into the voltage being sensed.
struct Ain { uint8_t pin; const char *name; float scale; const char *unit; };
const Ain AINS[] = {
  {A3,  "SENSE_24V", 110.0 / 10.0, "V at J1"},     // R1 100k over R2 10k
  {A6,  "SENSE_12V", 122.0 / 22.0, "V at J1"},     // R3 100k over R4 22k
  {A13, "STEER_POT", 1.0, "V  (J12 pin 9)"},
  {A1,  "BRAKE_POT", 1.0, "V  (J13 pin 3)"},
  {A0,  "BRAKE_CS",  1.0, "V  (J13 pin 2)"},
};
const int N_AIN = sizeof(AINS) / sizeof(AINS[0]);

bool state[N_OUT];
bool heartbeatRun = false, quiet = false;
int walk = -1;                       // output being walked, -1 = off
elapsedMillis sinceReport, sinceWalk, sinceLed;
elapsedMicros sinceBeat;   // heartbeat half-period timer; microseconds so 5 ms stays accurate

void setOut(int i, bool on) {
  state[i] = on;
  digitalWrite(OUTS[i].pin, on);
}

void help() {
  Serial.println();
  Serial.println("M1 Core bench test. Commands:");
  for (int i = 0; i < N_OUT; i++)
    Serial.printf("  %c  toggle %-10s Teensy pin %-2d  probe %s\n",
                  OUTS[i].key, OUTS[i].name, OUTS[i].pin, OUTS[i].where);
  Serial.println("  w  walk: each output high for 2 s in turn");
  Serial.println("  H  heartbeat: 100 Hz square wave on HEARTBEAT, what M2 expects (toggle)");
  Serial.println("  i  scan the I2C bus (also checks the SDA and SCL pull-ups)");
  Serial.println("  0  all outputs low");
  Serial.println("  q  pause or resume the input report");
  Serial.println("  ?  this list");
  Serial.println();
}

void scanI2C() {
  // With nothing connected, both lines must idle high through R9 and R10.
  pinMode(18, INPUT); pinMode(19, INPUT);
  delay(2);
  bool sda = digitalRead(18), scl = digitalRead(19);
  Serial.printf("I2C idle levels: SDA %d, SCL %d  (%s)\n", sda, scl,
                (sda && scl) ? "pull-ups OK" : "LOW: check R9, R10 and +3V3");
  Wire.begin();
  Wire.setClock(100000);
  int found = 0;
  for (uint8_t a = 8; a < 120; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) { Serial.printf("  device at 0x%02X\n", a); found++; }
  }
  Serial.printf("I2C scan done, %d device(s). None is normal with M3 unplugged.\n", found);
}

void report() {
  Serial.print("IN  ");
  for (int i = 0; i < N_IN; i++) Serial.printf("%s=%d  ", INS[i].name, digitalRead(INS[i].pin));
  Serial.println();
  for (int i = 0; i < N_AIN; i++) {
    float pin = analogRead(AINS[i].pin) * 3.3 / 4095.0;
    if (AINS[i].scale == 1.0)
      Serial.printf("    %-10s %5.2f %s\n", AINS[i].name, pin, AINS[i].unit);
    else
      Serial.printf("    %-10s %5.2f V at the pin = %5.1f %s\n",
                    AINS[i].name, pin, pin * AINS[i].scale, AINS[i].unit);
  }
  Serial.print("OUT ");
  for (int i = 0; i < N_OUT; i++) if (state[i]) Serial.printf("%s ", OUTS[i].name);
  if (heartbeatRun) Serial.print("(heartbeat running)");
  Serial.println();
  Serial.println();
}

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  for (int i = 0; i < N_OUT; i++) { pinMode(OUTS[i].pin, OUTPUT); setOut(i, false); }
  for (int i = 0; i < N_IN; i++) pinMode(INS[i].pin, INPUT_PULLDOWN);
  analogReadResolution(12);
  analogReadAveraging(16);
  Serial.begin(115200);
  while (!Serial && millis() < 3000) {}
  help();
}

void loop() {
  if (sinceLed > 500) { sinceLed = 0; digitalToggle(LED_BUILTIN); }   // alive

  if (heartbeatRun && sinceBeat >= 5000) {   // 5 ms per half cycle = 100 Hz; M2 needs rising edges 4-30 ms apart
    sinceBeat = 0;
    for (int i = 0; i < N_OUT; i++) if (OUTS[i].key == 'h') setOut(i, !state[i]);
  }

  if (walk >= 0 && sinceWalk >= 2000) {
    sinceWalk = 0;
    setOut(walk, false);
    if (++walk >= N_OUT) { walk = -1; Serial.println("walk done"); }
    else { setOut(walk, true); Serial.printf("HIGH: %-10s probe %s\n", OUTS[walk].name, OUTS[walk].where); }
  }

  if (Serial.available()) {
    char c = Serial.read();
    if (c == '?') help();
    else if (c == 'q') quiet = !quiet;
    else if (c == 'i') scanI2C();
    else if (c == 'H') { heartbeatRun = !heartbeatRun; Serial.printf("heartbeat %s\n", heartbeatRun ? "on" : "off"); }
    else if (c == '0') { heartbeatRun = false; walk = -1; for (int i = 0; i < N_OUT; i++) setOut(i, false); Serial.println("all outputs low"); }
    else if (c == 'w') {
      for (int i = 0; i < N_OUT; i++) setOut(i, false);
      heartbeatRun = false; walk = 0; sinceWalk = 0; setOut(0, true);
      Serial.printf("HIGH: %-10s probe %s\n", OUTS[0].name, OUTS[0].where);
    } else {
      for (int i = 0; i < N_OUT; i++) if (OUTS[i].key == c) {
        setOut(i, !state[i]);
        Serial.printf("%s %s  (probe %s)\n", OUTS[i].name, state[i] ? "HIGH" : "low", OUTS[i].where);
      }
    }
  }

  if (!quiet && walk < 0 && sinceReport >= 500) { sinceReport = 0; report(); }
}
