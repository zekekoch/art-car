// First test of the real Sevcon from M1, M2 and M3 rev B. Teensy 4.1 on M1.
// REAR WHEELS OFF THE GROUND. Written for one numbered test sheet; not drive firmware.
//
// Why not m3_bench_test: that one has single keys for 5 V throttle, an endless ramp and
// FWD and REV together, and it keeps going if nobody is at the keyboard. This one:
//   - closes only one direction at a time;
//   - runs the motor for 5 s at most, then stops by itself;
//   - never sends more than 1.00 V to a run (the Sevcon reads 0.62 V as zero and 1.50 V as full);
//   - stops on any key, on M2 dropping out, or if the DAC stops answering.
// The heartbeat to M2 starts by itself and stops if the main loop hangs, so M2 then opens every contact.
//
// Serial Monitor, any line ending. ? lists the commands.

#include <Wire.h>

const uint8_t PIN_FWD = 2, PIN_REV = 3, PIN_FS1 = 4;      // M1's To Sevcon (J11), high = contact closed
const uint8_t PIN_BRAKE_PWM = 11, PIN_BRAKE_DIR = 12;     // held low: M5 leaves the brake where it is
const uint8_t PIN_HEARTBEAT = 28, PIN_SAFE_OK = 32, PIN_NEUTRAL = 33;

const float DAC_SUPPLY = 5.0;
const float V_IDLE = 0.50;             // what Byron's DAC idled at, below the Sevcon's 0.62 V start
const float V_RUN_MIN = 0.60, V_RUN_MAX = 1.00;
const float V_METER_MAX = 1.50;        // v command, allowed only with every contact open

// Direction, then FS1, then throttle: the Sevcon refuses any other order.
const uint32_t T_FS1 = 300, T_RAMP = 600, T_FULL = 1600, T_DOWN = 4500, T_END = 5000;   // ms from the start

uint8_t dacAddr = 0;
float volts = 0;
bool running = false;
float target = 0;
uint32_t t0 = 0, lastStep = 0, safeLowSince = 0;
String line;
uint32_t lastChar = 0;

volatile uint32_t loopSeen = 0;
volatile bool hbLevel = false;
IntervalTimer hbTimer;
void hbTick() {                        // 5 ms per half cycle; M2 wants rising edges 4 to 30 ms apart
  if (millis() - loopSeen > 100) return;
  hbLevel = !hbLevel;
  digitalWriteFast(PIN_HEARTBEAT, hbLevel);
}

bool setVolts(float v) {               // DAC output only; its power-up value is not touched
  volts = v;
  if (!dacAddr) return false;
  int code = (int)(v / DAC_SUPPLY * 4095.0 + 0.5);
  Wire.beginTransmission(dacAddr);
  Wire.write((code >> 8) & 0x0F);
  Wire.write(code & 0xFF);
  return Wire.endTransmission() == 0;
}

void contactsOpen() {
  digitalWrite(PIN_FS1, LOW);          // FS1 first: it is what stops the Sevcon driving
  digitalWrite(PIN_FWD, LOW);
  digitalWrite(PIN_REV, LOW);
}

void allOff() {
  contactsOpen();
  running = false;
  if (!setVolts(0)) Serial.println("The DAC did not answer. Contacts are open; turn the key off.");
}

void stopRun(const char *why) {
  uint32_t ms = millis() - t0;
  allOff();
  Serial.printf("STOPPED after %.1f s: %s. Contacts open, throttle 0 V.\n", ms / 1000.0, why);
}

void status() {
  Serial.printf("FWD=%d REV=%d FS1=%d  throttle %.2f V  DAC %s  SAFE_OK=%d NEUTRAL=%d\n",
                digitalRead(PIN_FWD), digitalRead(PIN_REV), digitalRead(PIN_FS1), volts,
                dacAddr ? "found" : "NOT FOUND", digitalRead(PIN_SAFE_OK), digitalRead(PIN_NEUTRAL));
  if (!digitalRead(PIN_SAFE_OK))
    Serial.println("  SAFE_OK=0: M2 is holding every contact open. Press and release M2's stop button.");
}

void findDac() {
  dacAddr = 0;
  for (uint8_t a = 0x60; a <= 0x67 && !dacAddr; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) dacAddr = a;
  }
  if (!dacAddr) { Serial.println("No DAC found at 0x60 to 0x67. No runs until i finds it."); return; }
  int ee = -1;
  if (Wire.requestFrom(dacAddr, (uint8_t)5) == 5) {
    uint8_t b[5];
    for (int i = 0; i < 5; i++) b[i] = Wire.read();
    ee = ((b[3] & 0x0F) << 8) | b[4];
  }
  Serial.printf("DAC at 0x%02X, power-up value %d%s\n", dacAddr, ee,
                ee == 0 ? "" : "  <- should be 0. Do not connect the Sevcon.");
}

void help() {
  Serial.println();
  Serial.println("M3 with the real Sevcon. REAR WHEELS OFF THE GROUND.");
  Serial.println("  f0.75  forward for 5 s at 0.75 V, then stop by itself (0.60 to 1.00)");
  Serial.println("  r0.75  the same in reverse");
  Serial.println("  Enter, or anything else, during a run: stop now");
  Serial.println("  1 / 2 / 3  close only FWD / only REV / only FS1, throttle 0 V (again to open)");
  Serial.println("  v0.75  throttle voltage for the meter, contacts open (0 to 1.50)");
  Serial.println("  0  all contacts open, throttle 0 V     s  status     i  look for the DAC     ?  this list");
  Serial.println();
}

void startRun(bool forward, float v) {
  if (!dacAddr) { Serial.println("No DAC, no run. Send i."); return; }
  if (v < V_RUN_MIN || v > V_RUN_MAX) { Serial.println("A run takes 0.60 to 1.00 V, for example f0.75"); return; }
  if (!digitalRead(PIN_SAFE_OK)) { status(); return; }
  contactsOpen();
  if (!setVolts(V_IDLE)) { allOff(); return; }
  digitalWrite(forward ? PIN_FWD : PIN_REV, HIGH);
  target = v; t0 = millis(); lastStep = t0; safeLowSince = 0; running = true;
  Serial.printf("%s at %.2f V for 5 s. Enter stops it.\n", forward ? "FORWARD" : "REVERSE", v);
}

void runStep() {
  uint32_t now = millis(), t = now - t0;
  if (digitalRead(PIN_SAFE_OK)) safeLowSince = 0;
  else if (!safeLowSince) safeLowSince = now ? now : 1;
  else if (now - safeLowSince >= 10) { stopRun("M2 dropped out (SAFE_OK=0)"); return; }
  if (t >= T_END) { stopRun("run finished"); return; }
  if (t >= T_FS1) digitalWrite(PIN_FS1, HIGH);
  if (now - lastStep < 20) return;
  lastStep = now;
  float k = t < T_RAMP ? 0 : t < T_FULL ? (t - T_RAMP) / float(T_FULL - T_RAMP)
          : t < T_DOWN ? 1 : 1 - (t - T_DOWN) / float(T_END - T_DOWN);
  if (!setVolts(V_IDLE + k * (target - V_IDLE))) stopRun("the DAC did not answer");
}

void closeOnly(uint8_t pin, const char *name) {
  bool on = !digitalRead(pin);
  allOff();
  if (on) digitalWrite(pin, HIGH);
  Serial.printf("%s %s, throttle 0 V\n", name, on ? "closed, the others open" : "open");
  status();
}

bool number(const String &s, float &v) {        // digits and one point, nothing else
  int dots = 0, digits = 0;
  for (unsigned i = 1; i < s.length(); i++) {
    if (s[i] == '.') dots++;
    else if (isDigit(s[i])) digits++;
    else return false;
  }
  if (!digits || dots > 1) return false;
  v = s.substring(1).toFloat();
  return true;
}

void command(const String &s) {
  float v;
  char c = s[0];
  if ((c == 'f' || c == 'r') && number(s, v)) { startRun(c == 'f', v); return; }
  if (c == 'v' && number(s, v)) {
    if (v > V_METER_MAX) { Serial.println("v takes 0 to 1.50"); return; }
    allOff();
    if (setVolts(v)) Serial.printf("Throttle %.2f V, all contacts open\n", v);
    return;
  }
  if (s.length() == 1) {
    if (c == '1') { closeOnly(PIN_FWD, "FWD"); return; }
    if (c == '2') { closeOnly(PIN_REV, "REV"); return; }
    if (c == '3') { closeOnly(PIN_FS1, "FS1"); return; }
    if (c == '0') { allOff(); status(); return; }
    if (c == 's') { status(); return; }
    if (c == 'i') { allOff(); findDac(); allOff(); return; }
    if (c == '?') { help(); return; }
  }
  Serial.println("Not a command. ? lists them.");
}

void setup() {
  const uint8_t outs[] = {PIN_FWD, PIN_REV, PIN_FS1, PIN_BRAKE_PWM, PIN_BRAKE_DIR, PIN_HEARTBEAT};
  for (uint8_t p : outs) { digitalWrite(p, LOW); pinMode(p, OUTPUT); }
  pinMode(PIN_SAFE_OK, INPUT_PULLDOWN);
  pinMode(PIN_NEUTRAL, INPUT_PULLDOWN);
  Wire.begin();
  Wire.setClock(100000);
  Serial.begin(115200);
  while (!Serial && millis() < 3000) {}
  help();
  findDac();
  if (dacAddr) allOff();
  loopSeen = millis();
  hbTimer.begin(hbTick, 5000);
  delay(90);                           // M2 needs about 60 ms of heartbeat before it answers
  status();
}

void loop() {
  loopSeen = millis();
  if (running) runStep();

  while (Serial.available()) {
    char c = Serial.read();
    if (running) {                     // any key stops, except the tail of the command that started it
      if ((c == '\r' || c == '\n') && millis() - t0 < 100) continue;
      while (Serial.available()) Serial.read();
      line = "";
      stopRun("key pressed");
      return;
    }
    lastChar = millis();
    if (c == '\r' || c == '\n') {
      if (line.length()) { String s = line; line = ""; command(s); }
    } else if (c != ' ') line += c;
  }
  // With the monitor on "No Line Ending" a command ends 1 s after its last character.
  if (!running && line.length() && millis() - lastChar > 1000) { String s = line; line = ""; command(s); }
}
