// Gamepad mapping test. Teensy 4.1, a wired XInput gamepad on the USB host pads
// (5V, D-, D+, GND, GND). Written for the 8BitDo SN30 Pro USB.
//
// It drives no pins, so it is safe to run with the Teensy in M1.
//
// Open the Serial Monitor (any baud rate). Commands:
//   ?  help
//   l  live: print every button and axis change as it happens (the default)
//   m  map: asks for each control in turn and records what it changed
//   s  summary: each axis's rest, minimum and maximum, and the button bits seen
//   z  take the current position as rest (sticks centred, nothing pressed)
// In map mode, any key skips a control that does nothing; q abandons.

#include <USBHost_t36.h>
#include "xinput_pad.h"

USBHost myusb;
USBHub hub1(myusb);
XInputPad pad(myusb);

// Six real axes, then report bytes 14 to 19, watched in case a control shows up there.
const int N_AXIS = 12;
const char *AXIS[N_AXIS] = {"left X", "left Y", "right X", "right Y", "left trigger", "right trigger",
                            "byte 14", "byte 15", "byte 16", "byte 17", "byte 18", "byte 19"};
const int   MOVED[N_AXIS] = {8000, 8000, 8000, 8000, 50, 50, 1, 1, 1, 1, 1, 1};   // counts as moved
const int   STEP[N_AXIS]  = {2000, 2000, 2000, 2000, 8, 8, 1, 1, 1, 1, 1, 1};     // live-mode print step

// XInput's own names for the button bits. The SN30 Pro's printed A/B and X/Y are swapped against these.
const char *BUTTON[16] = {"DPAD_UP", "DPAD_DOWN", "DPAD_LEFT", "DPAD_RIGHT", "START", "BACK", "LEFT_THUMB", "RIGHT_THUMB",
                          "LEFT_SHOULDER", "RIGHT_SHOULDER", "GUIDE", "bit 11", "A", "B", "X", "Y"};

int  rest[N_AXIS], lo[N_AXIS], hi[N_AXIS], shown[N_AXIS], now[N_AXIS];
uint16_t buttons = 0, buttonsSeen = 0;
bool connected = false, haveRest = false;

const char *CONTROLS[] = {
  "D-pad UP", "D-pad DOWN", "D-pad LEFT", "D-pad RIGHT",
  "A", "B", "X", "Y",
  "L (left shoulder)", "R (right shoulder)",
  "L2 (left trigger)", "R2 (right trigger)",
  "SELECT (-)", "START (+)", "STAR", "HOME",
  "L3 (click left stick)", "R3 (click right stick)",
  "Left stick LEFT", "Left stick RIGHT", "Left stick UP", "Left stick DOWN",
  "Right stick LEFT", "Right stick RIGHT", "Right stick UP", "Right stick DOWN",
};
const int N_CONTROLS = sizeof(CONTROLS) / sizeof(CONTROLS[0]);

struct Found {
  uint16_t bits;              // button bits that went down
  int8_t  axis[4];            // axes that moved
  int     peak[4];            // furthest value each reached
  int     from[4];            // value before the press
  uint8_t nAxis;
  bool    skipped;
};
Found found[N_CONTROLS];

enum Mode { LIVE, MAP_WAIT_PRESS, MAP_WAIT_RELEASE };
Mode mode = LIVE;
int  step = 0;
uint16_t baseButtons;
int  baseAxis[N_AXIS];
elapsedMillis quiet;

void help() {
  Serial.println();
  Serial.println("? help   l live   m map each control   s summary   z set rest position");
}

void summary() {
  Serial.println();
  if (!connected) { Serial.println("No gamepad connected."); return; }
  Serial.printf("VID:PID %04X:%04X, %lu reports so far\n", pad.idVendor(), pad.idProduct(), pad.reports());
  Serial.println("axis             rest     min     max");
  for (int i = 0; i < N_AXIS; i++) {
    if (i >= 6 && lo[i] == hi[i]) continue;         // spare report bytes that never changed
    Serial.printf("%-14s %6d  %6d  %6d%s\n", AXIS[i], rest[i], lo[i], hi[i], lo[i] == hi[i] ? "   (never moved)" : "");
  }
  Serial.print("button bits seen:");
  for (int b = 0; b < 16; b++) if (buttonsSeen & (1u << b)) Serial.printf(" %d", b);
  Serial.println();
}

void printFound(int i) {
  const Found &f = found[i];
  Serial.printf("| %-24s | ", CONTROLS[i]);
  if (f.skipped) { Serial.println("nothing |"); return; }
  bool first = true;
  for (int b = 0; b < 16; b++) {
    if (!(f.bits & (1u << b))) continue;
    Serial.printf("%sbutton bit %d (0x%04X, XInput %s)", first ? "" : ", ", b, 1u << b, BUTTON[b]);
    first = false;
  }
  for (int k = 0; k < f.nAxis; k++) {
    Serial.printf("%s%s: %d -> %d", first ? "" : ", ", AXIS[f.axis[k]], f.from[k], f.peak[k]);
    first = false;
  }
  Serial.println(" |");
}

void prompt() {
  if (step >= N_CONTROLS) {
    Serial.println();
    Serial.printf("Map of VID:PID %04X:%04X\n", pad.idVendor(), pad.idProduct());
    Serial.println("| Control | Reports |");
    Serial.println("|---|---|");
    for (int i = 0; i < N_CONTROLS; i++) printFound(i);
    summary();
    mode = LIVE;
    Serial.println("\nBack in live mode.");
    return;
  }
  baseButtons = buttons;
  for (int i = 0; i < N_AXIS; i++) baseAxis[i] = now[i];
  found[step] = Found();
  mode = MAP_WAIT_PRESS;
  Serial.printf("\n[%d/%d] Press and hold: %s   (any key to skip)\n", step + 1, N_CONTROLS, CONTROLS[step]);
}

// Record whatever differs from the baseline. Returns true while anything is held.
bool collect() {
  Found &f = found[step];
  bool held = false;
  uint16_t down = buttons & ~baseButtons;
  if (down) { f.bits |= down; held = true; }
  for (int i = 0; i < N_AXIS; i++) {
    int d = abs(now[i] - baseAxis[i]);
    if (d < MOVED[i]) continue;
    held = true;
    int k = 0;
    while (k < f.nAxis && f.axis[k] != i) k++;
    if (k == f.nAxis) {
      if (f.nAxis == 4) continue;
      f.axis[k] = i; f.from[k] = baseAxis[i]; f.peak[k] = now[i]; f.nAxis++;
    } else if (d > abs(f.peak[k] - baseAxis[i])) {
      f.peak[k] = now[i];
    }
  }
  return held;
}

void live(uint16_t was) {
  uint16_t changed = buttons ^ was;
  for (int b = 0; b < 16; b++) {
    if (!(changed & (1u << b))) continue;
    Serial.printf("button bit %2d %s   XInput %-14s (buttons = 0x%04X)\n", b, (buttons & (1u << b)) ? "DOWN" : "up  ", BUTTON[b], buttons);
  }
  for (int i = 0; i < N_AXIS; i++) {
    bool atRest = abs(now[i] - rest[i]) < STEP[i];
    if (abs(now[i] - shown[i]) >= STEP[i] || (atRest && abs(shown[i] - rest[i]) >= STEP[i])) {
      shown[i] = atRest ? rest[i] : now[i];
      Serial.printf("%-14s = %6d%s\n", AXIS[i], now[i], atRest ? "   (rest)" : "");
    }
  }
}

void setRest() {
  for (int i = 0; i < N_AXIS; i++) { rest[i] = lo[i] = hi[i] = shown[i] = now[i]; }
  haveRest = true;
}

void setup() {
  while (!Serial && millis() < 4000) ;
  Serial.println("\nGamepad mapping test. Waiting for a gamepad on the USB host port.");
  help();
  myusb.begin();
}

void loop() {
  myusb.Task();

  if (bool(pad) != connected) {
    connected = bool(pad);
    if (connected) {
      const uint8_t *m = pad.manufacturer(), *p = pad.product();
      Serial.printf("\nGamepad connected: VID:PID %04X:%04X, manufacturer \"%s\", product \"%s\"\n",
                    pad.idVendor(), pad.idProduct(), m ? (const char *)m : "", p ? (const char *)p : "");
      haveRest = false; buttons = 0; buttonsSeen = 0;
      memset(now, 0, sizeof(now));
      setRest(); haveRest = false;
    } else {
      Serial.println("\nGamepad disconnected.");
      mode = LIVE;
    }
  }

  if (Serial.available()) {
    int c = Serial.read();
    if (c == '\r' || c == '\n') {
      // line endings are not commands
    } else if (mode != LIVE) {
      if (c == 'q') { mode = LIVE; Serial.println("Map abandoned. Back in live mode."); }
      else { found[step].skipped = true; printFound(step); step++; prompt(); }
    } else if (c == '?') help();
    else if (c == 'l') Serial.println("Live mode.");
    else if (c == 's') summary();
    else if (c == 'z') { setRest(); Serial.println("Rest position taken."); }
    else if (c == 'm') {
      if (!connected) Serial.println("No gamepad connected.");
      else { Serial.println("\nMap mode. Let go of everything. q abandons."); step = 0; prompt(); }
    }
  }
  if (!connected) return;

  XInputPad::State s;
  uint16_t was = buttons;
  if (pad.read(s)) {
    buttons = s.buttons;
    buttonsSeen |= buttons;
    now[0] = s.lx; now[1] = s.ly; now[2] = s.rx; now[3] = s.ry; now[4] = s.lt; now[5] = s.rt;
    for (int i = 6; i < N_AXIS; i++) now[i] = s.raw[14 + i - 6];
    if (!haveRest) {
      setRest();
      Serial.println("  first report taken as rest; if a stick or trigger was off centre, let go and send z");
    }
    for (int i = 0; i < N_AXIS; i++) {
      if (now[i] < lo[i]) lo[i] = now[i];
      if (now[i] > hi[i]) hi[i] = now[i];
    }
    if (mode == LIVE) live(was);
  }

  // The gamepad only reports changes, so held and released are judged from the
  // current state on every pass, not from the arrival of a report.
  if (mode == MAP_WAIT_PRESS) {
    if (collect()) { mode = MAP_WAIT_RELEASE; quiet = 0; }
  } else if (mode == MAP_WAIT_RELEASE) {
    if (collect()) quiet = 0;
    else if (quiet > 200) { printFound(step); step++; prompt(); }
  }
}
