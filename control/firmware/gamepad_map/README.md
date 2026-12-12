# Gamepad mapping test

A Teensy 4.1 sketch that reads a wired XInput gamepad on the Teensy's USB host pads and reports what each control does. It drives no pins.

- `gamepad_map.ino`: the test. Serial commands: `?` help, `l` live, `m` map each control in turn, `s` summary, `z` set rest position.
- `xinput_pad.h`: the USB host driver, `XInputPad`. The drive firmware can include it as it is.

Build for "Teensy 4.1" with Teensyduino (compiled here with Teensy package 1.62.0). It needs only the bundled `USBHost_t36` library.

## The gamepad

8BitDo SN30 Pro USB, the wired one, with its USB-A plug cut off and a Molex SL housing crimped on (5 December 2026).

| Teensy 4.1 USB host pad | Wire | Checked by |
|---|---|---|
| 5V | Red | continuity to the cut-off plug |
| D− | White | continuity to the cut-off plug |
| D+ | Green | continuity to the cut-off plug |
| GND | Black | continuity to the cut-off plug |
| GND | Blue, the cable shield | continuity to the plug's shell; open to black |

It enumerates as VID:PID 045E:028E, manufacturer and product strings both "Controller". That is the Xbox 360 wired identity: the gamepad is in its X-input mode.

## Why not USBHost_t36's JoystickController

`JoystickController` claims 045E:028E but treats it as a Switch controller (tried 5 December 2026, Teensy package 1.62.0):

- It runs Switch Pro stick calibration over the stick values, so all four stick axes read 0 whatever the sticks do.
- It stores the left trigger in axis 6 while reporting axes 0 to 5 only.
- Its button bits are the two report bytes swapped.

`XInputPad` claims the XInput interface (class 0xFF, subclass 0x5D, protocol 0x01) and reads the 20-byte report from its interrupt IN endpoint as it is. The report layout is in the header of `xinput_pad.h`.

## Test log

### 5 December 2026: map of every control

Taken with map mode, Zeke pressing each control in turn. The gamepad's printed A/B and X/Y follow the Nintendo layout, so each is the opposite XInput bit from its label.

| Control, as printed on the gamepad | `XInputPad::State` | Value |
|---|---|---|
| D-pad up | `buttons` bit 0, 0x0001 (XInput DPAD_UP) | set while held |
| D-pad down | `buttons` bit 1, 0x0002 (XInput DPAD_DOWN) | set while held |
| D-pad left | `buttons` bit 2, 0x0004 (XInput DPAD_LEFT) | set while held |
| D-pad right | `buttons` bit 3, 0x0008 (XInput DPAD_RIGHT) | set while held |
| Start (+) | `buttons` bit 4, 0x0010 (XInput START) | set while held |
| Select (−) | `buttons` bit 5, 0x0020 (XInput BACK) | set while held |
| L3, left stick click | `buttons` bit 6, 0x0040 (XInput LEFT_THUMB) | set while held |
| R3, right stick click | `buttons` bit 7, 0x0080 (XInput RIGHT_THUMB) | set while held |
| L, left shoulder | `buttons` bit 8, 0x0100 (XInput LEFT_SHOULDER) | set while held |
| R, right shoulder | `buttons` bit 9, 0x0200 (XInput RIGHT_SHOULDER) | set while held |
| Home | `buttons` bit 10, 0x0400 (XInput GUIDE) | set while held |
| B | `buttons` bit 12, 0x1000 (XInput A) | set while held |
| A | `buttons` bit 13, 0x2000 (XInput B) | set while held |
| Y | `buttons` bit 14, 0x4000 (XInput X) | set while held |
| X | `buttons` bit 15, 0x8000 (XInput Y) | set while held |
| L2, left trigger | `lt` | 0 released, 255 pressed, nothing between |
| R2, right trigger | `rt` | 0 released, 255 pressed, nothing between |
| Left stick, left to right | `lx` | −32768 to 32767, 0 at rest |
| Left stick, down to up | `ly` | −32768 to 32767, 0 at rest |
| Right stick, left to right | `rx` | −32768 to 32767, 0 at rest |
| Right stick, down to up | `ry` | −32768 to 32767, 0 at rest |
| Star | nothing | no change in any of the 20 report bytes |

Button bit 11 was never set. The gamepad reports only when something changes: 46,392 reports over the session, nearly all from stick movement.

### 5 December 2026: triggers in live mode

After the map, Zeke pressed L2 twice and R2 once in live mode, which prints a trigger whenever it moves by 8 or more. Each press printed 255 and each release 0, with nothing between. So L2 and R2 are on/off on this gamepad, on the evidence of three presses; whether they were squeezed slowly was not noted.

## Not yet known

- How far the sticks sit from 0 when released. Every rest reading in this run was exactly 0, which suggests the gamepad applies its own dead zone; not tested on purpose.
- What Star does. It sends nothing to the host; on 8BitDo gamepads it usually sets turbo inside the gamepad.
- Whether the gamepad comes up in X-input mode every time it is powered, without a button held.
