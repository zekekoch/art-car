// USB gamepad test for M1's Teensy 4.1: which pads the USB host port can read, and how their buttons map.
//
// Plug a corded USB pad into the Teensy's USB host port (the 5-pin header: 5V, D-, D+, GND, GND, through
// the host adapter board or PJRC's USB host cable). Load this, open the Serial Monitor (any baud rate)
// and press each button and move each stick in turn. Nothing else on M1 is used; USB power alone is enough.
//
// What it prints:
//   - each device the port sees: vendor and product IDs, maker and product strings, and which driver took it
//   - for a pad: the controller type the library recognised, then every change to the buttons word and the axes
// If a pad appears under "HID" but never as a joystick, the library doesn't treat it as a gamepad;
// note its IDs. Copy the output of each pad into the M1 README's Test log.

#include <USBHost_t36.h>

USBHost usb;
USBHub hub1(usb);
USBHIDParser hid1(usb), hid2(usb);
JoystickController joy(usb);
// The hub and HID parsers are listed too, so a pad the joystick driver doesn't claim still shows up as a device.
USBDriver *drivers[] = {&hub1, &hid1, &hid2};
const char *driverNames[] = {"hub", "HID device", "HID device"};
const int N_DRIVERS = sizeof(drivers) / sizeof(drivers[0]);
bool wasActive[N_DRIVERS];
bool joyWasActive = false;

uint32_t lastButtons = 0;
int lastAxis[64];
const int AXIS_DEADBAND = 3;     // ignore stick jitter smaller than this

const char *typeName(JoystickController::joytype_t t) {
  switch (t) {
    case JoystickController::PS3: return "PS3";
    case JoystickController::PS4: return "PS4";
    case JoystickController::XBOXONE: return "Xbox One";
    case JoystickController::XBOX360: return "Xbox 360";
    case JoystickController::PS3_MOTION: return "PS3 Move";
    case JoystickController::SpaceNav: return "SpaceNavigator";
    // USBHost_t36 files wired X-input pads (045E:028E, the Xbox 360 wired ID that 8BitDo's X-input mode
    // uses) under SWITCH and reads them with the X-input report layout, so SWITCH here can mean either.
    case JoystickController::SWITCH:
      return (joy.idVendor() == 0x045E && joy.idProduct() == 0x028E) ? "X-input (Xbox 360 wired), read by the library's SWITCH path" : "Switch";
    default: return "generic HID joystick";
  }
}

void printDevice(const char *what, USBDriver *d) {
  Serial.printf("%s connected: %04X:%04X", what, d->idVendor(), d->idProduct());
  const uint8_t *s = d->manufacturer(); if (s && *s) Serial.printf("  maker \"%s\"", (const char *)s);
  s = d->product(); if (s && *s) Serial.printf("  product \"%s\"", (const char *)s);
  Serial.println();
}

void watchDevices() {
  for (int i = 0; i < N_DRIVERS; i++) {
    bool a = *drivers[i];
    if (a == wasActive[i]) continue;
    wasActive[i] = a;
    if (a) printDevice(driverNames[i], drivers[i]);
    else Serial.printf("%s disconnected\n", driverNames[i]);
  }
  bool a = joy;
  if (a != joyWasActive) {
    joyWasActive = a;
    if (a) {
      Serial.printf("Gamepad found: %04X:%04X, recognised as %s\n", joy.idVendor(), joy.idProduct(),
                    typeName(joy.joystickType()));
      lastButtons = 0;
      for (int i = 0; i < 64; i++) lastAxis[i] = -100000;
    } else Serial.println("Gamepad unplugged: drive firmware treats this as link lost");
  }
}

void watchPad() {
  if (!joy.available()) return;
  uint32_t b = joy.getButtons();
  if (b != lastButtons) {
    uint32_t pressed = b & ~lastButtons, released = lastButtons & ~b;
    for (int i = 0; i < 32; i++) {
      if (pressed & (1UL << i)) Serial.printf("button bit %d pressed   (buttons 0x%08lX)\n", i, (unsigned long)b);
      if (released & (1UL << i)) Serial.printf("button bit %d released  (buttons 0x%08lX)\n", i, (unsigned long)b);
    }
    lastButtons = b;
  }
  uint64_t mask = joy.axisMask();
  for (int i = 0; i < 64; i++) {
    if (!(mask & (1ULL << i))) continue;
    int v = joy.getAxis(i);
    if (abs(v - lastAxis[i]) > AXIS_DEADBAND) {
      Serial.printf("axis %d = %d\n", i, v);
      lastAxis[i] = v;
    }
  }
  joy.joystickDataClear();
}

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(115200);
  while (!Serial && millis() < 3000) {}
  Serial.println("USB pad test. Plug a pad into the USB host port, then press each button and move each stick.");
  usb.begin();
}

elapsedMillis sinceLed;

void loop() {
  if (sinceLed > 500) { sinceLed = 0; digitalWriteFast(LED_BUILTIN, !digitalReadFast(LED_BUILTIN)); }   // alive
  usb.Task();
  watchDevices();
  watchPad();
}
