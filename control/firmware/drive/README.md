# Teensy drive firmware

Firmware for M1 Core's Teensy 4.1: throttle, direction and FS1 to the Sevcon through M3, steering through M4, the brake through M5 (or the Cytron stand-in), and the heartbeat to M2. It replaces the Mega sketch in `github.com/zekekoch/loha-drive`, which stays as the archive and the way back.

**Status:** stage 0. `drive_logic.h` and its host tests are written and pass; nothing has run on a Teensy yet. Plan agreed with Zeke on 4 December 2026; the working copy of the plan is the Claude Doc "Teensy drive firmware plan".

## Files

| File | Holds |
|---|---|
| `drive_logic.h` | The drive state machine and the demand-to-DAC map. Pure C++, no Arduino calls |
| `test_host.cpp`, `Makefile` | Host tests: `make test` on the Mac or in a cloud session |

Still to come, in this folder: `drive.ino`, `config.h` (pins from `control/pcb/drive-board-wiring.md`, every limit), `input_usb.h` (USB host gamepad, filling one `Controls` struct that the control box will fill later), `sevcon.h`, `steering.h`, `brake.h`, `safety.h` (gated heartbeat, SAFE_OK, NEUTRAL) and `telemetry.h` (the Mega's serial line formats, so loha-drive's dashboard keeps working).

## What carries over from the Mega

The behaviours the Mega build proved on the car (loha-drive v2.4.37 plus the 100 ms release debounce flashed on 10 November 2026), rewritten rather than ported:

- Direction contact, then FS1 250 ms later, then throttle 200 ms after FS1. FS1 always closes with the throttle at neutral.
- An inhibit (link lost, SAFE_OK low, neutral, brake held, a fault, a failed DAC write) drops throttle, FS1 and direction on the same pass; the buttons must be released before they work again.
- A plain release takes effect after 100 ms.
- The opposite direction is refused while driving and for 1.2 s after; a refused press stays refused until released. This is a timer, not a speed check.

Changed: throttle demand starts at 20 % (about 0.86 V, DAC code 704 on M3 at 5.00 V) where the Mega sent about 93 % (Zeke, 4 December 2026). Drive input is a corded USB gamepad on the Teensy's USB host port (decision of 4 December 2026 in `project.html`). In neutral the firmware releases the brake, as M5 will in hardware.

## Gamepad connection

A corded USB pad with its cable cut and a 4-pin Molex SL housing crimped on, plugged into a 4-pin SL header soldered onto the Teensy 4.1's USB host pads (Zeke, 4 December 2026). The host pads are five: 5V, D−, D+, GND, GND. The header takes the first four; the second GND is left empty. Check the order against the labels on the Teensy before soldering, and the pad's wire colours with a meter before crimping: USB's usual colours are red 5V, white D−, green D+, black GND, but cheap pads don't always follow them. Keep the D+ and D− wires twisted together up to the housing.

`control/pcb/drive-core-m1/docs/usb_pad_test/usb_pad_test.ino` prints what a pad sends, to choose one and map its buttons.

**The pad: 8BitDo SN30 Pro USB, wired** (ordered 4 December 2026). 8BitDo lists two modes for it, X-input (Windows) and Switch ([product page](https://8bitdo.com/sn30-pro-usb-gamepad)); neither that page nor the manual says how it picks one. USBHost_t36 (checked against its `joystick.cpp`, 4 December 2026) knows both IDs: `045E:028E`, the Xbox 360 wired ID that X-input pads report, which it files under its SWITCH type but reads with the X-input report layout, and `057E:2009`, the Switch Pro controller, read through the HID parser. The pad test sketch prints which one the pad came up as. Not yet tried on the Teensy.

## Heartbeat

M3's bench sketch says drive firmware should toggle the heartbeat from the main loop; M2's README says a loop-made heartbeat was rejected intermittently. This firmware makes the 100 Hz edges from a timer, and the timer only toggles while the main loop has checked in within the last 20 ms. A hung loop stops the heartbeat; a slow print doesn't.

## Stages

Each stage ends with a test that must pass before the next.

0. **Drive logic and host tests.** Done when `make test` passes and the sketch builds for the Teensy 4.1.
1. **Bench: M1, M2 and M3 with the USB pad.** Traction off. The forward button closes FWD, then FS1 250 ms later, then the DAC leaves idle 200 ms after that. Release, the brake button, unplugging the pad and pulling the e-stop link each drop all three. A serial command that hangs the loop makes M2 open the contacts within about 45 ms.
2. **Throttle at the Sevcon.** M3 on the car, FS1 held open by the e-stop. Throttle (Sevcon pin 19) reads the idle and capped voltages against B−.
3. **Drive, wheels off the ground,** at 20 %. Wheels turn each way and stop on release, brake, e-stop, neutral and pad unplugged; no Sevcon faults on the CAN panel; reverse refused inside 1.2 s.
4. **Brake on the Cytron stand-in** (`control/pcb/drive-brake-m5/README.md`). Endpoints measured and saved; apply holds, release retracts; no drive into a stop for more than 2 s; an open wiper faults; SAFE_OK dropping applies the brake.
5. **Steering through M4** (bench sketch `control/pcb/drive-steering-m4/docs/m4_bench_test`). Zero straight ahead; steps and wheel angle at each lock; soft limit a few degrees inside the smaller; ALARM polarity recorded.
6. **First drive on the ground,** a second person on the e-stop. Raise demand 10 points at a time, timing speed, until about 5 mph; record demand against mph in `docs/vehicle-facts.md`.

After that: reverse waits for zero RPM read from the Sevcon over CAN (a plain transceiver on CAN High (Sevcon pin 8), CAN Low (Sevcon pin 15) and CAN Ground (Sevcon pin 22); M3's U3 stays unfitted), proportional throttle, the steering angle pot, the control box.

## Known gaps for the weekend

- With the Cytron stand-in, M2 cannot apply the brake in hardware. If the Teensy hangs, M2 opens FS1 and the car coasts (regen reported as 0 A, not verified). Low demand and a person on the e-stop cover this until M5 is built.
- Steering position is a step count from the zero set with the zero button; there is no angle sensor yet.

## Test log

Newest first.

- **4 December 2026.** `make test`: 28 checks, 0 failed (host g++). Not yet built for the Teensy.
