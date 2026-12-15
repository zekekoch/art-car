// M3 Sevcon (one board, rev B) bench test. Any Teensy 3.x or 4.x.
//
// For the bench: traction power off, and nothing from J63 or J64 connected to the
// car. It follows "Testing this board alone" on the M3 page (plan/control/m3-sevcon.html).
// Open the Serial Monitor (any baud rate) and type ? for the commands.
//
// Wiring, through M1: plug M1 J11 into J60, one to one. Nothing else to do.
//
// Wiring, a bare Teensy straight to J60:
//   J60 pin 1 GND   Teensy GND
//   J60 pin 2 SDA   Teensy pin 18, with 4.7 k to 3.3 V
//   J60 pin 3 SCL   Teensy pin 19, with 4.7 k to 3.3 V
//   J60 pin 4 FWD   Teensy pin 2
//   J60 pin 5 REV   Teensy pin 3
//   J60 pin 6 FS1   Teensy pin 4
//   J60 pin 7 +3V3  Teensy 3.3 V   (powers the logic side of U1, the I2C isolator)
//   J60 pin 8 +5V   Teensy VIN/VUSB, or the bench 5 V with grounds joined
// The two 4.7 k pull-ups stand in for M1's R9 and R10; M3 has none on this side.
//
// The contacts also need 5 V on J62 pin 1 (+5V_SAFE) and ground on J62 pin 2.
// "Battery ground" below is J64 pin 2. It must never be joined to Teensy GND.

#include <Wire.h>

const uint8_t PIN_SDA = 18, PIN_SCL = 19;
const uint8_t PIN_HEARTBEAT = 28;      // M1 J10 pin 2, for the test with M2
const uint8_t PIN_SAFE_OK = 32;        // M1 J10 pin 1: M2's +5V_SAFE, divided down on M1
const uint8_t PIN_NEUTRAL = 33;        // M1 J10 pin 5: neutral switch in neutral
const float   DAC_SUPPLY = 5.0;        // U2's output, the DAC's full scale

struct Out { char key; uint8_t pin; const char *name; const char *cmd; const char *contact; };
const Out OUTS[] = {
  {'1', 4, "FS1", "J60 pin 6", "J63 pin 1 to J63 pin 2"},
  {'r', 3, "REV", "J60 pin 5", "J63 pin 3 to J64 pin 2"},
  {'f', 2, "FWD", "J60 pin 4", "J63 pin 5 to J64 pin 2"},
};
const int N_OUT = sizeof(OUTS) / sizeof(OUTS[0]);

bool state[N_OUT];
uint8_t dacAddr = 0;                   // 0 = not found yet
int dacCode = 0;
bool heartbeatRun = false;
volatile bool hbLevel = false;
// The heartbeat runs from a timer here so that a slow command (the I2C scan, the EEPROM write)
// can't leave a gap and latch M2 off in the middle of a test. Drive firmware must do the opposite
// and toggle it from the main loop, so that a hung loop stops it.
IntervalTimer hbTimer;
void hbTick() { hbLevel = !hbLevel; digitalWriteFast(PIN_HEARTBEAT, hbLevel); }
void setHeartbeat(bool on) {
  heartbeatRun = on;
  if (on) hbTimer.begin(hbTick, 5000);   // 5 ms per half cycle = 100 Hz; M2 wants rising edges 4 to 30 ms apart
  else { hbTimer.end(); hbLevel = false; digitalWrite(PIN_HEARTBEAT, LOW); }
}
int walk = -1;                         // contact being walked, -1 = off
int ramp = 0;                          // +1 rising, -1 falling, 0 off
char numCmd = 0;                       // 't' or 'v' while a number is being typed
String numBuf;
elapsedMillis sinceWalk, sinceLed, sinceRamp, sinceKey;

void setOut(int i, bool on) {
  state[i] = on;
  digitalWrite(OUTS[i].pin, on);
}

void allOff() {
  setHeartbeat(false); walk = -1; ramp = 0;
  for (int i = 0; i < N_OUT; i++) setOut(i, false);
}

// ---- MCP4725 ----

bool dacWrite(int code) {              // fast write: output only, EEPROM untouched
  if (!dacAddr) return false;
  code = constrain(code, 0, 4095);
  Wire.beginTransmission(dacAddr);
  Wire.write((code >> 8) & 0x0F);
  Wire.write(code & 0xFF);
  if (Wire.endTransmission() != 0) return false;
  dacCode = code;
  return true;
}

// Reads the output register and the EEPROM. Returns false if the DAC doesn't answer.
bool dacRead(int &out, int &eeprom, bool &eepromBusy) {
  if (!dacAddr) return false;
  if (Wire.requestFrom(dacAddr, (uint8_t)5) != 5) return false;
  uint8_t b[5];
  for (int i = 0; i < 5; i++) b[i] = Wire.read();
  eepromBusy = !(b[0] & 0x80);
  out = (b[1] << 4) | (b[2] >> 4);
  eeprom = ((b[3] & 0x0F) << 8) | b[4];
  return true;
}

void setThrottle(int code) {
  code = constrain(code, 0, 4095);
  if (!dacAddr) { Serial.println("No DAC found yet. Send i to scan."); return; }
  if (!dacWrite(code)) { Serial.println("DAC did not answer. Is J60 pin 8 (+5V) powered and D1 lit?"); return; }
  Serial.printf("DAC = %d: expect %.2f V on J64 pin 1 (THROTTLE) against J64 pin 2\n",
                code, code * DAC_SUPPLY / 4095.0);
}

void dacReport() {
  int out, ee; bool busy;
  if (!dacRead(out, ee, busy)) { Serial.println("DAC did not answer."); return; }
  Serial.printf("DAC at 0x%02X: output %d (%.2f V), power-up value in EEPROM %d (%.2f V)%s\n",
                dacAddr, out, out * DAC_SUPPLY / 4095.0, ee, ee * DAC_SUPPLY / 4095.0,
                ee == 0 ? "" : "  <- not zero: send E");
}

void eepromZero() {
  if (!dacAddr) { Serial.println("No DAC found yet. Send i to scan."); return; }
  ramp = 0;
  Wire.beginTransmission(dacAddr);
  Wire.write(0x60);                    // write DAC register and EEPROM, normal power mode
  Wire.write(0); Wire.write(0);
  if (Wire.endTransmission() != 0) { Serial.println("DAC did not answer."); return; }
  dacCode = 0;
  int out = -1, ee = -1; bool busy = true;
  for (int i = 0; i < 20 && busy; i++) { delay(10); if (!dacRead(out, ee, busy)) break; }
  if (!busy && out == 0 && ee == 0)
    Serial.println("EEPROM written: the DAC now powers up at 0. Check: pull the 5 V, restore it, send d.");
  else
    Serial.printf("EEPROM write NOT confirmed (output %d, EEPROM %d, busy %d).\n", out, ee, busy);
}

void scanI2C() {
  // With the pull-downs on, each line reads high only if a real pull-up is there.
  Wire.end();
  pinMode(PIN_SDA, INPUT_PULLDOWN); pinMode(PIN_SCL, INPUT_PULLDOWN);
  delay(2);
  bool sda = digitalRead(PIN_SDA), scl = digitalRead(PIN_SCL);
  Serial.printf("I2C idle levels: SDA %d, SCL %d  (%s)\n", sda, scl,
                (sda && scl) ? "pull-ups OK" : "a line is LOW");
  if (!(sda && scl)) {
    Serial.println("  On M1: that line is shorted to GND or held low. Unplug J60 and scan again;");
    Serial.println("  if it is still low the fault is on M1 or the cable (meter J11 pins 1 to 2 and 1 to 3).");
    Serial.println("  Bare Teensy: it needs 4.7 k from SDA and SCL to 3.3 V, and 3.3 V on J60 pin 7.");
  }
  Wire.begin();
  Wire.setClock(100000);
  dacAddr = 0;
  int found = 0;
  for (uint8_t a = 8; a < 120; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() != 0) continue;
    found++;
    bool isDac = (a >= 0x60 && a <= 0x67);
    Serial.printf("  device at 0x%02X%s\n", a, isDac ? "  <- MCP4725" : "");
    if (isDac && !dacAddr) dacAddr = a;
  }
  if (dacAddr) {
    Serial.printf("Using the DAC at 0x%02X. Record this address in the README.\n", dacAddr);
    dacReport();
    int out, ee; bool busy;
    if (dacRead(out, ee, busy)) dacCode = out;
  } else {
    Serial.printf("%d device(s), no MCP4725 (0x60 to 0x67).\n", found);
    Serial.println("  Check: D1 lit, 4.95 to 5.05 V on A1's VDD pad against J64 pin 2,");
    Serial.println("  and the SparkFun breakout's SCL/SDA and VCC/GND crossovers.");
  }
}

void status() {
  Serial.print("Commands high:");
  bool any = false;
  for (int i = 0; i < N_OUT; i++) if (state[i]) { Serial.printf(" %s", OUTS[i].name); any = true; }
  if (!any) Serial.print(" none");
  if (dacAddr) Serial.printf("   DAC %d (%.2f V)", dacCode, dacCode * DAC_SUPPLY / 4095.0);
  else Serial.print("   DAC not found");
  Serial.printf("   heartbeat %s", heartbeatRun ? "running" : "off");
  Serial.printf("   M2: SAFE_OK=%d NEUTRAL=%d", digitalRead(PIN_SAFE_OK), digitalRead(PIN_NEUTRAL));
  Serial.println();
}

void help() {
  Serial.println();
  Serial.println("M3 Sevcon bench test. Traction power off; J63 and J64 not on the car.");
  Serial.println("Contacts (need 5 V on J62 pin 1). High = contact closed, 25 ohm or less:");
  for (int i = 0; i < N_OUT; i++)
    Serial.printf("  %c  toggle %s  (Teensy pin %d, %s)  closes %s\n",
                  OUTS[i].key, OUTS[i].name, OUTS[i].pin, OUTS[i].cmd, OUTS[i].contact);
  Serial.println("  REV and FWD close to battery ground (J64 pin 2), NOT to the FS1 return (J63 pin 2).");
  Serial.println("  w  walk: FS1, REV, FWD closed for 3 s each, one at a time");
  Serial.println("  a  all three high, for the safe-supply-off test (pull J62 pin 1: all open)");
  Serial.println("Throttle (J64 pin 1 against J64 pin 2):");
  Serial.println("  i  scan I2C and find the DAC");
  Serial.println("  z  DAC 0      about 0 V");
  Serial.println("  m  DAC 2048   about 2.5 V");
  Serial.println("  x  DAC 4095   about 5.0 V");
  Serial.println("  t  then a number 0 to 4095 and Enter: that DAC code, e.g. t1200");
  Serial.println("  v  then volts and Enter: e.g. v1.45");
  Serial.println("  R  ramp 0 V to 5 V and back over 16 s (toggle)");
  Serial.println("  d  read back the DAC output and its power-up (EEPROM) value");
  Serial.println("  E  write 0 to the DAC's EEPROM so it powers up at zero throttle");
  Serial.println("With M2:");
  Serial.println("  H  heartbeat: 100 Hz on Teensy pin 28 (M1 J10 pin 2), what M2 expects (toggle)");
  Serial.println("     Stopping it latches M2 off (red fault LED) until the e-stop or neutral loop is opened and closed.");
  Serial.println("  s  status: commands, DAC, heartbeat, and SAFE_OK and NEUTRAL as M2 reports them");
  Serial.println("  0  everything off: commands low, DAC 0, heartbeat and ramp stopped");
  Serial.println("  ?  this list");
  Serial.println();
}

void finishNumber() {
  char cmd = numCmd; numCmd = 0;
  if (numBuf.length() == 0) { Serial.println("No number given."); return; }
  ramp = 0;
  if (cmd == 't') setThrottle(numBuf.toInt());
  else {
    float v = numBuf.toFloat();
    if (v < 0 || v > DAC_SUPPLY) { Serial.printf("Volts must be 0 to %.1f.\n", DAC_SUPPLY); return; }
    setThrottle((int)(v / DAC_SUPPLY * 4095.0 + 0.5));
  }
}

void command(char c) {
  if (c == '\r' || c == '\n' || c == ' ') return;
  if (c == '?') { help(); return; }
  if (c == 'i') { scanI2C(); return; }
  if (c == 'd') { dacReport(); return; }
  if (c == 'E') { eepromZero(); return; }
  if (c == 't' || c == 'v') { numCmd = c; numBuf = ""; sinceKey = 0; return; }
  if (c == 'z') { ramp = 0; setThrottle(0); }
  else if (c == 'm') { ramp = 0; setThrottle(2048); }
  else if (c == 'x') { ramp = 0; setThrottle(4095); }
  else if (c == 'R') {
    if (ramp) { ramp = 0; Serial.println("ramp stopped"); }
    else if (!dacAddr) Serial.println("No DAC found yet. Send i to scan.");
    else { ramp = 1; Serial.println("ramping; R again to stop where it is, z for 0 V"); }
  }
  else if (c == 'H') setHeartbeat(!heartbeatRun);
  else if (c == 's') { }
  else if (c == '0') { allOff(); if (dacAddr && !dacWrite(0)) Serial.println("DAC did not answer."); }
  else if (c == 'a') { walk = -1; for (int i = 0; i < N_OUT; i++) setOut(i, true); }
  else if (c == 'w') {
    for (int i = 0; i < N_OUT; i++) setOut(i, false);
    walk = 0; sinceWalk = 0; setOut(0, true);
    Serial.printf("HIGH: %s  closed: %s\n", OUTS[0].name, OUTS[0].contact);
    return;
  }
  else {
    bool hit = false;
    for (int i = 0; i < N_OUT; i++) if (OUTS[i].key == c) {
      walk = -1; hit = true;
      setOut(i, !state[i]);
      Serial.printf("%s %s: %s should read %s\n", OUTS[i].name, state[i] ? "HIGH" : "low",
                    OUTS[i].contact, state[i] ? "closed" : "open");
    }
    if (!hit) { Serial.printf("'%c' is not a command; ? lists them.\n", c); return; }
  }
  status();
}

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  for (int i = 0; i < N_OUT; i++) { pinMode(OUTS[i].pin, OUTPUT); setOut(i, false); }
  pinMode(PIN_HEARTBEAT, OUTPUT); digitalWrite(PIN_HEARTBEAT, LOW);
  pinMode(PIN_SAFE_OK, INPUT_PULLDOWN); pinMode(PIN_NEUTRAL, INPUT_PULLDOWN);
  Serial.begin(115200);
  while (!Serial && millis() < 3000) {}
  help();
  scanI2C();
  status();
}

void loop() {
  if (sinceLed > 500) { sinceLed = 0; digitalWrite(LED_BUILTIN, !digitalRead(LED_BUILTIN)); }   // alive

  if (walk >= 0 && sinceWalk >= 3000) {
    sinceWalk = 0;
    setOut(walk, false);
    if (++walk >= N_OUT) { walk = -1; Serial.println("walk done, all commands low"); }
    else { setOut(walk, true); Serial.printf("HIGH: %s  closed: %s\n", OUTS[walk].name, OUTS[walk].contact); }
  }

  if (ramp && sinceRamp >= 20) {             // 10 codes per 20 ms: 0 to 4095 in about 8 s
    sinceRamp = 0;
    int next = dacCode + ramp * 10;
    if (next >= 4095) { next = 4095; ramp = -1; }
    if (next <= 0)    { next = 0;    ramp = 1; }
    if (!dacWrite(next)) { ramp = 0; Serial.println("DAC did not answer; ramp stopped."); }
  }

  // A number after t or v ends at Enter, or 1.5 s after the last key if the
  // Serial Monitor is set to send no line ending.
  if (numCmd && sinceKey > 1500) finishNumber();

  while (Serial.available()) {
    char c = Serial.read();
    if (numCmd) {
      sinceKey = 0;
      if (isDigit(c) || c == '.') numBuf += c;
      else { finishNumber(); command(c); }
    } else command(c);
  }
}
