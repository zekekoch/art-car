# Drive controller M1 Core, rev A

Module 1 of 5 for the Loha Dragon drive controller: the Teensy 4.1, its power, the CAN link to the control box and the one-way serial link to the lights board. The other modules plug into it through J10 to J13.

**Status:** schematic only, generated and checked with KiCad 10.0.8; no board layout, nothing built. ERC reports no electrical violations. The 130 warnings in `docs/erc-report.txt` are all "library not in the current configuration", because KiCad was run from its disk image without a user profile; they should clear on a normal install, which has not been tried.

## Files

| Path | What |
|---|---|
| `drive-core-m1.kicad_pro` | Open this in KiCad. Carries the Othermill design rules from the PhotoMOS board. |
| `drive-core-m1.kicad_sch` | Schematic |
| `drive_core.kicad_sym` | Project library: Teensy 4.1 symbol (48 edge pins) |
| `docs/schematic.pdf` | Schematic, A3 |
| `docs/netlist.net` | Netlist |
| `tools/` | Scripts that generated the project |

Nets are joined by name: every pin has a short stub and a label, so there are few drawn wires.

## Circuit

- **Supply:** J1 takes 24 V and 12 V, each through its own inline fuse. Schottky diodes D1 and D2 join them into VM. D3 clamps surges; C1 is the bulk capacitor.
- **5 V:** U2 (Traco TSR 1-2450, 36 V max in, 1 A) makes +5V from VM. D4 feeds the Teensy's VIN so a USB cable can't power the 5 V rail.
- **Sensor 3.3 V:** U3 supplies the brake and steering pots on M4 and M5, so a shorted sensor cable can't pull down the Teensy's own 3.3 V.
- **Supply sense:** R1/R2 and R3/R4 let the firmware see each input separately: about 2.2 V at 24 V and 2.3 V at 12.8 V.
- **Control-box CAN:** U4 (SN65HVD230) on Teensy CAN1, pins 22 and 23. JP1 adds the 120 ohm terminator. F1 protects the 5 V feed to the box.
- **Lights link:** Q1 sinks an optocoupler LED on the lights board through J8. No ground is shared.
- **Inputs from M2:** SAFE_OK and NEUTRAL arrive at 5 V and are divided to 3.2 V.

## Connectors

All WAGO 2601 horizontal, 3.5 mm pitch: 44 poles.

| Ref | To | Pins |
|---|---|---|
| J1 | Power | +24V_IN, GND, +12V_IN, GND |
| J6 | Control box | +5V_CTRL, GND, CTRL_CANH, CTRL_CANL |
| J8 | Lights board | LIGHTS_TX_P, LIGHTS_TX_N |
| J10 | M2 Safety | +5V, GND, HEARTBEAT, SAFE_OK, NEUTRAL |
| J11 | M3 Sevcon | +5V, GND, +3V3, FWD, REV, FS1, SDA, SCL, SEV_CAN_TX, SEV_CAN_RX |
| J12 | M4 Steering | +5V, GND, +3V3, +3V3_SENS, STEP, DIR, ENA, ALARM, INPOS, STEER_POT |
| J13 | M5 Brake | VM, GND, +5V, +3V3_SENS, BRAKE_PWM, BRAKE_DIR, BRAKE_FAULT, BRAKE_CS, BRAKE_POT |

J10 to J13 exist only while the modules are separate boards.

## Before layout

- **VM carries the brake current** from J1 through D1 or D2 to J13. Those traces and the diode pads need to be wide; the diodes may need a small heatsink at stall current, which is not yet measured.
- **Footprints not assigned:** the Teensy sockets and J10 to J13 (each is two WAGO blocks side by side; the MPN field says which).
- **Not bench-tested:** every value here is from datasheets and arithmetic.

## Regenerating

`KICAD_APP=/Applications/KiCad/KiCad.app tools/build.sh` rewrites the library and schematic, then runs ERC and exports the PDF and netlist. It overwrites the schematic, so use it only until you start editing in KiCad.
