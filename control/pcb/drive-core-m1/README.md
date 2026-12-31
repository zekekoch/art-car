# Drive controller M1 Core, rev A

Module 1 of 5 for the Loha Dragon drive controller: the Teensy 4.1, its power, the CAN link to the control box and the one-way serial link to the lights board. The other modules plug into it through J10 to J15.

**Status:** schematic and board laid out in KiCad 10.0.8; the board is milled, soldered and tested. U4, the CAN transceiver, was fitted on 4 December 2026 and removed untested on 30 December 2026, when it shorted the main +3V3 (Test log); U4 is now empty (Bench test: CAN, below). ERC: 0 errors, 1 warning (the 2N3904 symbol differs from the copy in the installed library). DRC with schematic parity: 0 violations, 0 unconnected, 0 parity issues. The reports are in `docs/`.

## Files

| Path | What |
|---|---|
| `drive-core-m1.kicad_pro` | Open this in KiCad. Holds the Othermill design rules. |
| `drive-core-m1.kicad_sch`, `.kicad_pcb` | Schematic and board |
| `drive_core.kicad_sym`, `drive_core.pretty/` | Project library: Teensy 4.1 symbol and socket footprint, and through-hole footprints with pads enlarged for unplated holes |
| `fab/` | Bottom copper and outline Gerbers, drill files (Excellon, mm) for Bantam |
| `docs/board.svg` | The board, top view: copper blue, wire links red |
| `docs/populate-top.svg`, `docs/populate-bottom.svg` | Placement diagrams for soldering: reference and value on each part, copper faint. The bottom is drawn as seen from the copper side |
| `docs/board-bottom-labeled.svg` | The copper side seen from below, with every track, part and connector pin named and a table of the Teensy pins, for probing. Made by `../tools/make_bottom_labeled.py` from the board and `tools/bottom_labels.json` |
| `docs/board-top-labeled.svg` | The part side seen from above, for probing with the board the right way up: each Teensy pin carries the number printed on the Teensy and its net, connector pins are named, the copper is drawn faint and the wire links solid. Same tool with `--top` |
| `docs/m1_can_test/` | CAN bench test: `m1_can_test.ino` for the Teensy and `m1_can_peer.py`, the second node on the Mac through the CANable. Steps under Bench test: CAN |
| `docs/assembly-top.pdf`, `docs/assembly-bottom.pdf` | Assembly drawings. The bottom one is mirrored, as seen from the copper side. |
| `docs/schematic.pdf`, `docs/netlist.net` | Schematic (A3) and netlist |
| `docs/circuit.svg`, `docs/breadboard.svg`, `docs/breadboard.md` | Hand-drawn circuit and the breadboard layout |
| `docs/usb_pad_test/usb_pad_test.ino` | Reads a corded USB gamepad on the Teensy's USB host port and prints its IDs, every button bit and every axis, through USBHost_t36's `JoystickController`. Useful for identifying a pad; it misreads the 8BitDo SN30 Pro USB, which `control/firmware/gamepad_map` reads instead (5 December 2026) |
| `tools/` | Scripts that generated the project |

Nets in the schematic are joined by name: every pin has a short stub and a label, so there are few drawn wires.

## Circuit

- **Supply:** J1 takes 12 V and 24 V, each through its own inline fuse. Schottky diodes D1 and D2 join them into VM. D3 clamps surges; C1 is the bulk capacitor.
- **5 V:** U2 (Traco TSR 1-2450, 36 V max in, 1 A) makes +5V from VM. D4 feeds the Teensy's VIN so a USB cable can't power the 5 V rail.
- **Sensor 3.3 V:** U3 supplies the brake and steering pots on M4 and M5, so a shorted sensor cable can't pull down the Teensy's own 3.3 V.
- **Supply sense:** R1/R2 and R3/R4 let the firmware see each input separately: about 2.2 V at 24 V and 2.3 V at 12.8 V.
- **Control-box CAN:** U4 (SN65HVD230) on Teensy CAN1, pins 22 and 23. JP1 adds the 120 ohm terminator. F1 protects the 5 V feed to the box.
- **Lights link:** Q1 sinks an optocoupler LED on the lights board through J8. No ground is shared.
- **Inputs from M2:** SAFE_OK and NEUTRAL arrive at 5 V and are divided to 3.2 V.

## Connectors

J1 and J15 are WAGO 2601 horizontal lever blocks (2601-1104 and 2601-1102, 3.5 mm pitch) because they carry the brake actuator's current. The rest are Molex SL vertical headers, 2.54 mm pitch (171971 or 70543 series). Pin 1 is the square pad.

J11, J12 and J13 are each two shorter headers in line, because 7, 8 and 10 pin headers were not in stock: J11 is 4 + 4 (2 x 70543-0003), J12 is 5 + 5 (2 x 70543-0004) and J13 is 4 + 3 (70543-0003 and 70543-0002). An SL header body runs 2.5 mm past its end pins, so the second half starts 5.3 mm after the first half's last pin instead of 2.54 mm, and each half has its own square pad. The pin numbers in the table below run straight through both halves. `SPLIT` in `tools/make_sch.py` turns this off per connector; the placements and waypoints then need their old values. Pin order follows the Teensy's pin order so the board routes on one copper side.

| Ref | To | Pins, 1 first |
|---|---|---|
| J1 | Power (WAGO 2601-1104, wires enter from the top edge) | GND, GND, +24V_IN, +12V_IN |
| J6 | Control box | +5V_CTRL, GND, CTRL_CANH, CTRL_CANL |
| J8 | Lights board | LIGHTS_TX_P, LIGHTS_TX_N |
| J10 | M2 Safety | SAFE_OK, HEARTBEAT, GND, +5V, NEUTRAL |
| J11 | M3 Sevcon | GND, SDA, SCL, FWD, REV, FS1, +3V3, +5V |
| J14 | M3 Sevcon CAN: not used. The Sevcon's CAN port is isolated (measured 3 December 2026), so M3's transceiver is not fitted; see `docs/vehicle-facts.md` | SEV_CAN_RX, SEV_CAN_TX |
| J12 | M4 Steering | STEP, DIR, ENA, ALARM, INPOS, +5V, GND, +3V3, STEER_POT, +3V3_SENS |
| J15 | M5 Brake power (WAGO 2601-1102, wires enter from the right edge) | VM, GND |
| J13 | M5 Brake signals | +5V, BRAKE_CS, BRAKE_POT, BRAKE_PWM, BRAKE_DIR, BRAKE_FAULT, +3V3_SENS |

J10 to J15 exist only while the modules are separate boards. J12's +3V3 comes from the Teensy's second 3V3 pin on its own net (`+3V3_B`); the two pins are joined on the Teensy.

**SL contacts are rated 3 A and take 22 AWG wire at most**, so the brake actuator's current stays off them: it enters on J1 and leaves on J15, both WAGO 2601 lever blocks wired in 16 AWG, the largest wire the 2601 takes. WAGO's derating curve holds 17.5 A up to about 45 C for the 2 and 4 pole parts.

**Each WAGO pole has two solder pins 5 mm apart**, and the footprint joins them with one copper island (2.6 x 7.8 mm, 1.2 mm holes), so both pins share the lever force on an unplated board. The rear pin row is 5 mm in from the front row; the body overhangs the front row by 5.35 mm and the closed lever tips by another 2.1 mm, and an open lever stands 20.9 mm above the board. J15's pin order changed from GND, VM to VM, GND with the WAGO footprint, so each track runs straight to its pole; this matches the VM, GND order on M5's J30.

## Board

- **Size:** 110 x 92 mm, single-sided FR-1, copper on the bottom. The Teensy sits on two 1x24 socket strips with its USB connector toward the left edge.
- **Sides:** through-hole parts go in from the plain side. The 1206 parts, D3 and U4 (SOIC-8) sit on the copper side.
- **Rules:** 0.4 mm clearance everywhere, so a 1/64" end mill fits every gap. Signal tracks are 0.4 mm, +5V and GND 0.8 mm, VM and the two supply inputs 1.4 mm. The brake current path is 1.4 mm end to end: J1 to the diodes, VM to J15, and the ground return from J15 through C2 and C1 back to J1. By the IPC-2221 chart a 1.4 mm track in 1 oz copper rises about 30 C at a continuous 5 A; the actuator runs for seconds at a time. Tin those tracks or solder a wire along them if the measured stall current is higher. Smallest hole 0.9 mm. Rule floor is Bantam's 0.254 mm for the Othermill.
- **Wire links:** 10, shown red in `docs/board.svg` and drawn on F.Cu in KiCad. Each is a wire on the plain side soldered into two 0.9 mm holes with 2 mm pads. Where two links meet they share one hole, and that hole is 1.3 mm with a 2.3 mm pad so both wires fit (three holes, all on the 5 V chain). All but the 5 V links are straight preformed breadboard jumpers (24 AWG, 0.51 mm): their holes sit a whole number of 0.1 in apart, within 0.1 mm. The 5 V links are hand-cut insulated wire that bends around parts. Coordinates are mm from the board's top-left corner, seen from the plain side.

| Net | From | To | Wire |
|---|---|---|---|
| CAN_RX | 17.6, 33.2 | 21.2, 36.8 | 2-pitch jumper (5 mm) |
| GND | 24.6, 7.8 | 22.0, 12.2 | 2-pitch jumper (5 mm) |
| GND | 11.0, 42.4 | 14.2, 52.0 | 4-pitch jumper (10 mm) |
| +3V3 | 15.8, 29.4 | 33.0, 34.0 | 7-pitch jumper (17 mm) |
| +3V3_SENS | 63.8, 70.8 | 84.2, 60.4 | 9-pitch jumper (23 mm) |
| STEER_POT | 61.2, 68.4 | 63.2, 75.8 | 3-pitch jumper (8 mm) |
| +5V | 72.2, 19.6 | 75.8, 23.2 | hand-cut, 5 mm |
| +5V | 72.2, 19.6 | 89.2, 67.8 | hand-cut, 52 mm, shares the 1.3 mm hole above |
| +5V | 89.2, 67.8 | 97.2, 74.2 | hand-cut, 10 mm |
| +5V | 97.2, 74.2 | 97.2, 85.4 | hand-cut, 11 mm |

  `LINK_PITCHES` and `BENDY` near the top of `tools/make_pcb.py` set the jumper lengths on hand and which nets may use hand-cut wire.

  **Link pads sit too close to other tracks to solder by hand. Found 3 December 2026.** The lower pad of the 4-pitch GND link (14.2, 52.0; L6 on `docs/populate-top.svg`) is 0.75 mm from the SDA track where it runs under J11. Its solder bridged to SDA, which read 0.3 Ω to GND at J11 pins 1 and 2. The I2C scan showed SDA held low and found nothing on the bus, so M3's DAC could not be reached until the bridge was cleared. The board passes DRC: 0.4 mm suits the end mill, but not a 2 mm pad with a wire soldered into it. Other link pads with less than 0.8 mm to another net's track, worth a look under a magnifier: GND (11.0, 42.4) to +3V3, CAN_RX (17.6, 33.2) to GND, +5V (89.2, 67.8) to LIGHTS_TX, +5V (97.2, 74.2) to LIGHTS_B, +5V (72.2, 19.6) and (75.8, 23.2) to VM, +3V3 (15.8, 29.4) to GND. For the next revision, give link pads their own clearance in `tools/make_pcb.py`, 1.2 mm or more to any other net, and fail the build below it. The same kind of flaw is on M3 rev B (a link hole inside a surface-mount pad).

- **Pins chosen for the layout:** STEER_POT is on pin 27 (A13) and HEARTBEAT on pin 28, both on the lower pin row above their connectors. The wiring doc's first pin map had them on 16 (A2) and 5; that cost two more jumpers.
- **Resistors used as bridges:** R7 sits across the 5 V track to J13 and R5 across the SAFE_OK divider's ground, so those crossings need no jumper. The 5 V track to J13 and that ground are 0.4 mm where they pass between the pads; both carry signal-level current.
- **Right edge:** NEUTRAL runs from R7 down the right edge outside J13 and J8, inside the ground lane, and along the bottom to J10.
- **How the signals get out:** the brake signals and lights TX run between the Teensy's two pin rows and out the right-hand end to J13. VM and GND reach J15, just above J13, on 1.4 mm and 0.8 mm tracks. SDA, SCL and +3V3 run between the rows, out the left-hand end, down the left edge and under J11. J11, J12 and J14 sit below the Teensy pins they serve.

## Before milling

- **Print `docs/assembly-bottom.pdf` at 100 % and lay the parts on it.** The WAGO 2601 islands (drawn from KiCad's 2601 footprint and checked against WAGO's dimension drawing, not against a part), the enlarged pads on the SL headers, TO-220s, TO-92s, TSR 1-2450 and polyfuse have not been checked against physical parts.
- **Check orientation in Bantam.** This is a bottom-copper job; compare the preview with `docs/assembly-bottom.pdf`.
- **F1 is a Bourns MF-R050** (500 mA hold). The earlier schematic named MF-RG500, a 5 A part.
- **D1 and D2 may need a heatsink** at brake stall current.
- **The layout is machine-routed** from the order, waypoints and keep-outs in `tools/route_*.txt`. It passes DRC, but nobody has looked at it for noise or current sharing, and a hand pass in KiCad could remove some links.

## Bench test: CAN (U4)

U4 (SN65HVD230) sits on the copper side and joins Teensy CAN1 (pin 22 TX, pin 23 RX) to To Control box (J6): +5V_CTRL (J6 pin 1), GND (J6 pin 2), CTRL_CANH (J6 pin 3), CTRL_CANL (J6 pin 4). The CAN terminator link (JP1) puts R12 (120 Ω) across the pair. R11 (10 k) holds U4's RS pin (U4 pin 8) low for slope control; if RS is high, U4 is in standby and does not transmit. U4 runs from the Teensy's 3.3 V, so USB alone powers it.

Needs: a meter and USB. For step 5, the CANable on the Mac (`docs/bench.md`, CAN on the bench) and `pip install python-can pyserial`. The car is not needed; nothing here connects to the Sevcon.

`docs/m1_can_test/m1_can_test.ino` starts in pin mode, with pins 22 and 23 as plain GPIO so U4 can be checked one level at a time, then `c` switches it to CAN at 500 kbit/s, the Sevcon's rate (`docs/vehicle-facts.md`). It needs FlexCAN_T4, which comes with Teensyduino. Results go in the Test log below.

1. **Before power** (Teensy unplugged from USB, J1 unpowered). Look at U4's pins under a magnifier for bridges, then meter:
   - +3V3 (U4 pin 3) to GND (U4 pin 2): not a short. Pins 2 and 3 are next to each other.
   - CTRL_CANH (J6 pin 3) and CTRL_CANL (J6 pin 4) each to GND (J6 pin 2) and to +5V_CTRL (J6 pin 1): open or many kΩ, never near 0.
   - CTRL_CANH to CTRL_CANL (J6 pins 3 and 4), CAN terminator link (JP1) open: tens of kΩ or more (U4's own input resistance). JP1 closed: 120 Ω. Near 0 means U4 pins 6 and 7 are bridged.
   - CAN_RX (Teensy pin 23) to GND: not a short. The lower pad of the CAN_RX wire link (L5, at 17.6, 33.2) is one of the pads close to a GND track (Board, Wire links).
   - RS (U4 pin 8) to GND: 10 k (R11).
2. **Power.** USB on the Teensy, load `m1_can_test.ino`, open the Serial Monitor. It reports `TX high` and `RX reads 1` once a second. Meter against GND:
   - U4 pin 3 (VCC): 3.3 V. U4 pin 5 (Vref): about 1.65 V, half of VCC. U4 pin 8 (RS): near 0 V, well under 2 V.
   - Recessive bus, JP1 closed: CTRL_CANH (J6 pin 3) and CTRL_CANL (J6 pin 4) each about 2.3 V to GND, and within a few mV of each other (CANH to CANL about 0 V).
   - With 12 V or 24 V on Power in (J1): +5V_CTRL (J6 pin 1) 5 V, through F1.
3. **Dominant.** Send `d` (TX low). The sketch must report `RX reads 0`. CTRL_CANH rises to about 3 V, CTRL_CANL falls to about 1 V; CANH to CANL reads 1.5 V or more with JP1 closed. Send `r`: back to step 2's readings and `RX reads 1`. This proves both directions through U4 before any CAN timing is involved.
4. **CAN alone.** JP1 closed, nothing on J6. Send `c`; the LED blinks fast. With no other node to acknowledge, the once-a-second report must show TX errors climbing to about 128 and stopping there, state `passive`, flag `ACK` and nothing else; `refused` climbs once the transmit queue is full. That is a good result. `BIT0` or `BIT1`, or `BUS OFF`, means what U4 drives does not come back on RX: go back to step 3.
5. **With a second node.** Reset the Teensy to clear the counters and send `c` again.
   - First meter CAN High to CAN Low on the CANable cable's free end. On 3 December 2026 the cable and adapter side carried two terminators (`docs/bench.md`). If it reads 60 Ω, leave JP1 open; if 120 Ω, close JP1. The bus should read 60 Ω once joined.
   - Join the CANable's CAN High to CTRL_CANH (J6 pin 3), CAN Low to CTRL_CANL (J6 pin 4) and its ground to GND (J6 pin 2). On a D9 in the usual CiA order that is D9 pin 7, D9 pin 2 and D9 pin 3; check against the breakout's labels.
   - On the Mac run `python3 control/pcb/drive-core-m1/docs/m1_can_test/m1_can_peer.py`. If it picks the Teensy's port, pass the CANable's with `--channel`. It must print `from M1 0x101` twice a second and `echo OK` once a second, and the sketch must print `RX 0x200` with TX errors back at 0, state `active`, flags `none`.

Later, on the car, the same transceiver is how the Teensy will read the Sevcon. That wiring and its rules are in `docs/vehicle-facts.md` (CAN port is isolated from B−); it is not part of this test.

## Test log

Newest first. A result without a reading was reported as a pass and not written down at the time.

- **30 December 2026, main +3V3 shorted by U4; U4 removed.** The Teensy would not start on M1, even on USB with the main battery off, but booted on USB off the board. Main +3V3 read 0.8 Ω to GND; +3V3_SENS read OL. Removing U4 (SN65HVD230) cleared the short, so U4 is now empty and CAN is untested. That U4 died in the 12 December reversed-U1 event is a guess, not measured. Before the Teensy went back in, with M5 connected: BRAKE_FAULT 3.3 V, BRAKE_POT 0 V, BRAKE_CS 0.04 V (Zeke, through the project chat).
- **30 December 2026, U3 fitted (MCP1700-3302E/TO).** The first new one ran hot and read 1.5 V on +3V3_SENS against the Teensy's GND, with 9.7 Ω from GND to +3V3_SENS and nothing plugged in, so that part was taken as faulty and replaced. With the second one, +3V3_SENS read about 5 kΩ to GND (climbing, as C4 charged) and 3.3 V with M1 alone, then 3.3 V at M5's +3V3_SENS (TP3) with M5 connected (Zeke, reported through the project chat; whether M5's pot was plugged in was not said).
- **16 December 2026, +5V shorted; found and fixed.** M1 made no 5 V: VM 11.84 V at To Brake power (J15), U2 pin 1 11.8 V, pin 3 0 V, and +5V to GND read 1.7 Ω with power off. With M1 alone on 12 V the bench supply sat at 5.8 V in its 200 mA limit. Fed 1 V at 1 A into +5V, Q1 warmed first: a hairline copper bridge joined the +5V track to Q1. Cleared. Then U3 warmed, and was replaced. On 14 December the same board had read +5V 4.98 V and +3V3_SENS 3.328 V with no Teensy, so the fault arose between 14 and 16 December. After the fix: +5V 5 V, Q1 and U3 cool. The replacement U3 was an LP2950ACZ-5.0 from the next bin, not an MCP1700-3302E, and put 4.41 V on +3V3_SENS (Errata); it was removed, and U3 is empty until MCP1700-3302E/TO arrive (Zeke ordering, 16 December 2026). Teensy out throughout.
- **3 December 2026, as the host for M3's bench test.** The first I2C scan found nothing and SDA read 0.3 Ω to GND at J11 pins 1 and 2 (GND and SDA). Cause: the solder on the lower pad of the 4-pitch GND link (14.2, 52.0) had bridged to the SDA track. Cleared; the scan then found M3's MCP4725 at 0x60. M1 went on to drive FS1, REV, FWD and the heartbeat through M3's and M2's tests (`../drive-sevcon-m3-revB/README.md`, Bench test).
- **2 December 2026.** Board built and tested; passed, as reported. Wired to M2 on the bench the same day (photo on `plan/control/m2-safety.html`).
- **1 December 2026.** Bench sketch changed to a 100 Hz heartbeat, the rate M2 expects.
- **25 November 2026.** The checks made before fitting the Teensy passed, as reported. With the Teensy fitted and powered over USB it did not blink and ran hot: 3.3 V was shorted to GND. Cause: copper the mill had left between a Teensy pin and its neighbour. Cleared. The same bridge was on a second, mostly unpopulated board.

## Errata

The rev A board as built differs from the drawing, or needs care, in these ways:

- **U3 was empty from 16 to 30 December 2026.** An LP2950ACZ-5.0 fitted in its place by mistake read 4.41 V on +3V3_SENS: same TO-92 package, but its pins are OUT, GND, IN against the MCP1700's GND, IN, OUT, so in this footprint its ground pin sits on +5V. An MCP1700-3302E/TO has been fitted since 30 December (Test log). Check the marking (1700, 3302) before soldering one.
- **A hairline copper bridge from +5V to Q1** shorted the 5 V rail (16 December 2026), cleared by hand. Look at the +5V track beside Q1 on any board milled from these files.
- **Link pads close to other nets.** One bridged to SDA (above). The other tight ones are listed under Board, Wire links.
- **The mill leaves copper between Teensy socket pins** unless the isolation cut is widened (25 November 2026). Check 3.3 V to GND before fitting the Teensy.
- **Substitutions on the built board** (24 November 2026; the designators were not written down): 12 k in place of 18 k in 1206; C2 needs its 50 V rating, so a 25 V part was not fitted in its place.
- **Schottky diodes D1 and D2** do not seat fully in their holes (24 November 2026).
- **The first board was milled mirrored** (23 November 2026) and remilled.

## Next rev

- U3 as an MCP1700T-3302E/MB (SOT-89) on the copper side with the 1206 parts, in place of the TO-92: it cannot be mistaken in the drawer for the LP2950 5 V regulator, whose TO-92 pinout differs (Zeke, 16 December 2026; ordering the parts).
- Keep every link pad at least 0.8 mm from any other net's track, and add that check to `tools/make_pcb.py`.
- Widen the isolation cut between the Teensy socket pads.
- Check the D1 and D2 hole size against the parts.
- **Break out every unused Teensy pin to a header array beside the Teensy** (Zeke, 4 December 2026), so a capability can be added during development without a new board. A plain 2.54 mm header with a GND and a +3V3 pin in the row is enough. The final car board can drop it. Unused on rev A: 0, 1, 5, 13, 16 (A2), 21 (A7), 25, 26 and 34 to 41 (from `TEENSY` in `tools/make_sch.py`). 0 and 1 are Serial1; 13 is the on-board LED.
- Give the Teensy a way to read the Sevcon's CAN bus: CAN High, CAN Low and CAN Ground (Sevcon pins 8, 15, 22) to a transceiver at logic potential, with a separate tap left for the CANable. For now the CANable on the D9 breakout is the only CAN connection and no board is on the bus (Zeke, 5 December 2026).

## Regenerating

`KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh` rewrites the library, footprints, schematic and board, then runs ERC and DRC and exports `fab/` and `docs/`. It overwrites the schematic and the board, so use it only until you start editing in KiCad. `tools/build.sh --sch` stops after the schematic.

`tools/make_pcb.py` places the parts from the tables at its top and routes with `tools/router.c`, a small grid router it compiles on the fly. `ROUTE_SEARCH=400` tries that many orders of the nets listed after `---` in `tools/route_order.txt` and reports the one with the fewest links. After routing, the router pulls every track taut between its junctions, holes and narrowed stretches, so tracks run at any angle instead of in grid steps. In `tools/route_order.txt`, an entry ending in `~` (`net: REF.PIN ~`) joins the net's existing copper at the nearest point instead of running to a named pad.
