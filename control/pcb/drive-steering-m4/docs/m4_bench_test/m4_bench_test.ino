// M4 Steering interface (rev A) bench test. Teensy 4.x on M1.
//
// Follows "Bench test" in M4's README. Open the Serial Monitor (any baud rate) and type ? for the commands.
//
// Wiring: M1's Steering connector (J12) to M4's From Core (J20), one to one. Power M1 from its
// Power in (J1): USB alone leaves +5V off, and M4's buffer and the driver's inputs run from +5V.
// M4's To CL86T (J3) to the driver as in M4's README (pin 1 to PUL+, DIR+ and ENA+ joined).
//
// On the car the CL86T turns the steering. Jack the front wheels or be ready for them to move, and keep
// hands off the linkage. The defaults are slow: 1,000 steps/s is about 7.5 degrees/s at the gearbox
// output, well under 1 degree/s at the wheels, and no move goes further than the soft limit (one output
// turn each side of zero, about 12 degrees at the wheels) unless you change it with L.
//
// Signals, from the M4 README:
//   STEP  Teensy pin 6   From Core (J20 pin 1)  LOW turns the driver's PUL optocoupler on
//   DIR   Teensy pin 7   From Core (J20 pin 2)  LOW turns the DIR optocoupler on
//   ENA   Teensy pin 8   From Core (J20 pin 3)  LOW turns the ENA optocoupler on (on most drivers: motor free)
//   ALARM Teensy pin 9   From Core (J20 pin 4)  LOW while the driver's alarm output conducts
//   INPOS Teensy pin 10  From Core (J20 pin 5)  LOW while the driver's in-position output conducts
//   STEER_POT  Teensy pin 27 (A13)  From Core (J20 pin 9); reads near 0 with no pot fitted (R11 pulls it down)
// M4 pulls STEP, DIR and ENA high, so with the Teensy in reset (or in its bootloader) all three
// optocouplers are off, no steps go out and the driver stays enabled.

const uint8_t PIN_STEP = 6, PIN_DIR = 7, PIN_ENA = 8, PIN_ALARM = 9, PIN_INPOS = 10, PIN_POT = 27;

const uint32_t RATE_MIN = 100;          // steps/s where a move starts and ends
const uint32_t RATE_CAP = 20000;        // the Mega's ceiling: 150 degrees/s at the gearbox output
const uint32_t STEPS_PER_OUTPUT_TURN = 1600UL * 30;   // driver 1600 pulses/rev x 30:1 gearbox (checked 7 Nov 2026)

// ---- step generator ----
// The timer runs at twice the step rate and toggles STEP: LOW (optocoupler on) then HIGH, so every
// pulse is 50 % duty. The position counts when STEP returns HIGH, and the timer stops itself at the target.

IntervalTimer stepTimer;
volatile int32_t pos = 0;               // steps from zero, + with DIR high
volatile int32_t target = 0;
volatile int8_t stepDir = 1;
volatile bool stepLow = false;
volatile bool running = false;
uint32_t rate = 0;                      // steps/s now
uint32_t maxRate = 1000;                // steps/s, set with v
uint32_t accel = 4000;                  // steps/s per s, set with a
int32_t softLimit = STEPS_PER_OUTPUT_TURN;   // each side of zero, set with L
bool dirInvert = false;                 // flips which DIR level is "+", set with r
bool enaOn = false;                     // ENA optocoupler on

void stepTick() {
  if (stepLow) {
    digitalWriteFast(PIN_STEP, HIGH);
    stepLow = false;
    pos += stepDir;
    if (pos == target) { running = false; stepTimer.end(); }
  } else if (running) {
    digitalWriteFast(PIN_STEP, LOW);
    stepLow = true;
  }
}

void reportMove();

int32_t getPos() { noInterrupts(); int32_t p = pos; interrupts(); return p; }

void setRate(uint32_t r) {
  rate = constrain(r, RATE_MIN, RATE_CAP);
  stepTimer.update(500000.0f / rate);   // half a step period, in microseconds
}

void stopNow() {
  stepTimer.end();
  noInterrupts(); running = false; target = pos; interrupts();
  digitalWriteFast(PIN_STEP, HIGH);
  stepLow = false;
  rate = 0;
}

// Ramped stop: aim for the nearest position the deceleration allows.
void stopRamped() {
  if (!running) return;
  int32_t stopDist = (int32_t)((uint64_t)rate * rate / (2 * accel)) + 1;
  noInterrupts();
  int32_t t = pos + stepDir * stopDist;
  if ((t - target) * stepDir < 0) target = t;   // only ever shorten a move
  interrupts();
}

void moveTo(int32_t t) {
  if (running) { Serial.println("Still moving: x to stop first."); return; }
  if (t > softLimit || t < -softLimit) {
    Serial.printf("Refused: %ld is past the soft limit of +/-%ld steps (L to change it).\n", (long)t, (long)softLimit);
    return;
  }
  int32_t p = getPos();
  if (t == p) { Serial.println("Already there."); return; }
  if (enaOn) Serial.println("Note: ENA optocoupler is on; on most drivers the motor is free and won't step.");
  stepDir = (t > p) ? 1 : -1;
  bool dirHigh = (stepDir > 0) != dirInvert;
  digitalWriteFast(PIN_DIR, dirHigh ? HIGH : LOW);
  delayMicroseconds(20);                // DIR set-up before the first pulse
  noInterrupts(); target = t; running = true; stepLow = false; interrupts();
  rate = RATE_MIN;
  stepTimer.begin(stepTick, 500000.0f / rate);
  Serial.printf("Moving %+ld steps to %ld at up to %lu steps/s (%.1f deg/s at the gearbox output)\n",
                (long)(t - p), (long)t, (unsigned long)maxRate, maxRate * 360.0 / STEPS_PER_OUTPUT_TURN);
}

void moveBy(int32_t d) { moveTo(getPos() + d); }

// Called every millisecond: trapezoidal speed profile toward the target.
void updateRamp() {
  if (!running) { if (rate) { rate = 0; reportMove(); } return; }
  int32_t remaining = abs(target - getPos());
  uint32_t stopDist = (uint32_t)((uint64_t)rate * rate / (2 * accel));
  uint32_t dv = accel / 1000; if (dv == 0) dv = 1;
  uint32_t r = rate;
  if ((uint32_t)remaining <= stopDist) r = (r > RATE_MIN + dv) ? r - dv : RATE_MIN;
  else if (r < maxRate) r = min(r + dv, maxRate);
  else if (r > maxRate) r = max(r - dv, maxRate);
  if (r != rate) setRate(r);
}

// ---- inputs ----

struct Watched { uint8_t pin; const char *name; const char *led; bool level; uint32_t changes; };
Watched ins[] = {
  {PIN_ALARM, "ALARM", "alarm LED (D1)", true, 0},
  {PIN_INPOS, "INPOS", "in-position LED (D2)", true, 0},
};
elapsedMillis sinceLed, sinceRamp, sinceLive, sinceKey, sinceInposPrint;
bool live = false;
bool stopOnAlarm = true;
char numCmd = 0;
String numBuf;

void reportMove() {
  int32_t p = getPos();
  Serial.printf("Stopped at %ld steps = %.1f deg at the gearbox output.  ALARM=%d INPOS=%d\n",
                (long)p, p * 360.0 / STEPS_PER_OUTPUT_TURN, digitalRead(PIN_ALARM), digitalRead(PIN_INPOS));
}

void watchInputs() {
  for (auto &w : ins) {
    bool l = digitalReadFast(w.pin);
    if (l == w.level) continue;
    w.level = l; w.changes++;
    bool isAlarm = (w.pin == PIN_ALARM);
    // INPOS changes with every move; print those at most every 200 ms so a long move doesn't flood the monitor.
    if (!isAlarm && running && sinceInposPrint < 200) continue;
    if (!isAlarm) sinceInposPrint = 0;
    Serial.printf("[%lu ms] %s went %s (%s %s), position %ld\n", millis(), w.name, l ? "HIGH" : "LOW",
                  w.led, l ? "off" : "on", (long)getPos());
    if (isAlarm && stopOnAlarm && running) {
      stopNow();
      Serial.println("  Step output stopped because ALARM changed. Position may now be wrong.");
    }
  }
}

void status() {
  int32_t p = getPos();
  int pot = analogRead(PIN_POT);
  Serial.printf("pos %ld (%.1f deg out)  target %ld  %s %lu/s  max %lu/s  accel %lu/s2  limit +/-%ld  "
                "DIR%s  ENA opto %s  ALARM=%d INPOS=%d  pot %d (%.2f V)\n",
                (long)p, p * 360.0 / STEPS_PER_OUTPUT_TURN, (long)target, running ? "MOVING" : "stopped",
                (unsigned long)rate, (unsigned long)maxRate, (unsigned long)accel, (long)softLimit,
                dirInvert ? " inverted" : "", enaOn ? "ON" : "off",
                digitalRead(PIN_ALARM), digitalRead(PIN_INPOS), pot, pot * 3.3 / 4095.0);
}

void help() {
  Serial.println();
  Serial.println("M4 Steering bench test. 1600 pulses per motor turn x 30:1 = 48,000 steps per gearbox output turn.");
  Serial.println("Moves (ramped, never past the soft limit):");
  Serial.println("  ] / [   +/- 1,600 steps (one motor turn, 12 deg at the output)");
  Serial.println("  } / {   +/- 100 steps");
  Serial.println("  m       then signed steps and Enter: move by that many, e.g. m-4800");
  Serial.println("  g       then a position and Enter: go to it, e.g. g0");
  Serial.println("  x       ramped stop      space  stop at once (no ramp)");
  Serial.println("  z       call this position zero");
  Serial.println("Settings:");
  Serial.println("  v       then steps/s and Enter: top speed, 100 to 20000 (default 1000)");
  Serial.println("  a       then steps/s per s and Enter: acceleration (default 4000)");
  Serial.println("  L       then steps and Enter: soft limit each side of zero (default 48000 = one output turn)");
  Serial.println("  r       swap which DIR level counts as +");
  Serial.println("  A       stop stepping when ALARM changes: on/off (default on)");
  Serial.println("Static levels, for the meter tests (steps 1 and 2 of the README) and the enable check:");
  Serial.println("  1 2 3   toggle STEP, DIR, ENA (LOW = that optocoupler on)");
  Serial.println("  e       ENA optocoupler on/off: watch whether the motor goes free");
  Serial.println("  p       pulse train: 10 single steps 0.5 s apart, for a meter or the driver's LED");
  Serial.println("Readouts:");
  Serial.println("  s       status once      l  live status every 250 ms (toggle)");
  Serial.println("  ALARM and INPOS changes always print as they happen.");
  Serial.println("  ?       this list");
  Serial.println();
}

void finishNumber() {
  char cmd = numCmd; numCmd = 0;
  if (numBuf.length() == 0 || numBuf == "-") { Serial.println("No number given."); return; }
  long n = numBuf.toInt();
  switch (cmd) {
    case 'm': moveBy(n); break;
    case 'g': moveTo(n); break;
    case 'v': maxRate = constrain(n, (long)RATE_MIN, (long)RATE_CAP);
              Serial.printf("top speed %lu steps/s = %.1f deg/s at the gearbox output\n",
                            (unsigned long)maxRate, maxRate * 360.0 / STEPS_PER_OUTPUT_TURN); break;
    case 'a': accel = constrain(n, 500L, 100000L); Serial.printf("acceleration %lu steps/s2\n", (unsigned long)accel); break;
    case 'L': softLimit = constrain(n, 100L, 400000L);
              Serial.printf("soft limit +/-%ld steps = +/-%.1f deg at the gearbox output\n",
                            (long)softLimit, softLimit * 360.0 / STEPS_PER_OUTPUT_TURN); break;
  }
}

void pulseTrain() {
  if (running) { Serial.println("Still moving: x to stop first."); return; }
  // Steps go whichever way DIR is set now (2 toggles it).
  int8_t d = ((digitalRead(PIN_DIR) == HIGH) != dirInvert) ? 1 : -1;
  int32_t t = getPos() + 10 * d;
  if (t > softLimit || t < -softLimit) { Serial.println("Refused: past the soft limit."); return; }
  Serial.printf("10 steps toward %s, 0.5 s apart: STEP_N (J3 pin 2) dips low for 50 ms each time.\n", d > 0 ? "+" : "-");
  for (int i = 0; i < 10; i++) {
    digitalWriteFast(PIN_STEP, LOW); delay(50);
    digitalWriteFast(PIN_STEP, HIGH); pos += d;
    delay(450);
    watchInputs();
  }
  reportMove();
}

void toggleLevel(uint8_t pin, const char *name, const char *conn) {
  if (running) { Serial.println("Still moving: x to stop first."); return; }
  bool l = !digitalRead(pin);
  digitalWriteFast(pin, l);
  if (pin == PIN_ENA) enaOn = !l;
  Serial.printf("%s %s: %s should read %s against GND (driver unplugged, 1 k to 5 V)\n",
                name, l ? "HIGH" : "LOW", conn, l ? "about 5 V" : "near 0 V");
}

void command(char c) {
  if (c == '\r' || c == '\n') return;
  if (c == ' ') { stopNow(); Serial.println("Stopped at once."); reportMove(); return; }
  if (strchr("mgvaL", c)) { numCmd = c; numBuf = ""; sinceKey = 0; return; }
  switch (c) {
    case '?': help(); break;
    case ']': moveBy(1600); break;
    case '[': moveBy(-1600); break;
    case '}': moveBy(100); break;
    case '{': moveBy(-100); break;
    case 'x': stopRamped(); Serial.println("Stopping."); break;
    case 'z':
      if (running) { Serial.println("Still moving: x to stop first."); break; }
      noInterrupts(); pos = 0; target = 0; interrupts();
      Serial.println("This position is now zero."); break;
    case 'r': dirInvert = !dirInvert; Serial.printf("DIR %s\n", dirInvert ? "inverted" : "normal"); break;
    case 'A': stopOnAlarm = !stopOnAlarm; Serial.printf("stop on ALARM change: %s\n", stopOnAlarm ? "on" : "off"); break;
    case '1': toggleLevel(PIN_STEP, "STEP", "STEP_N (J3 pin 2)"); break;
    case '2': toggleLevel(PIN_DIR, "DIR", "DIR_N (J3 pin 3)"); break;
    case '3': case 'e': toggleLevel(PIN_ENA, "ENA", "ENA_N (J3 pin 4)"); break;
    case 'p': pulseTrain(); break;
    case 's': status(); break;
    case 'l': live = !live; break;
    default: Serial.printf("'%c' is not a command; ? lists them.\n", c);
  }
}

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  digitalWriteFast(PIN_STEP, HIGH); pinMode(PIN_STEP, OUTPUT);
  digitalWriteFast(PIN_DIR, HIGH);  pinMode(PIN_DIR, OUTPUT);
  digitalWriteFast(PIN_ENA, HIGH);  pinMode(PIN_ENA, OUTPUT);
  pinMode(PIN_ALARM, INPUT);        // M4 has 4.7 k pull-ups to 3.3 V
  pinMode(PIN_INPOS, INPUT);
  analogReadResolution(12);
  stepTimer.priority(64);
  Serial.begin(115200);
  while (!Serial && millis() < 3000) {}
  for (auto &w : ins) w.level = digitalRead(w.pin);
  help();
  Serial.printf("At start: ALARM=%d (%s), INPOS=%d (%s). LOW means the driver's output is conducting.\n",
                ins[0].level, ins[0].level ? "D1 off" : "D1 on", ins[1].level, ins[1].level ? "D2 off" : "D2 on");
  status();
}

void loop() {
  if (sinceLed > 500) { sinceLed = 0; digitalWriteFast(LED_BUILTIN, !digitalReadFast(LED_BUILTIN)); }   // alive
  if (sinceRamp >= 1) { sinceRamp = 0; updateRamp(); }
  watchInputs();
  if (live && sinceLive >= 250) { sinceLive = 0; status(); }

  // A number ends at Enter, or 1.5 s after the last key if the Serial Monitor sends no line ending.
  if (numCmd && sinceKey > 1500) finishNumber();

  while (Serial.available()) {
    char c = Serial.read();
    if (numCmd) {
      sinceKey = 0;
      if (isDigit(c) || (c == '-' && numBuf.length() == 0)) numBuf += c;
      else { finishNumber(); if (c != '\r' && c != '\n') command(c); }
    } else command(c);
  }
}
