# Vehicle facts

One place for the base vehicle's hard facts: what is fitted, how it is wired, and where each fact comes from. When a doc elsewhere disagrees with this page, check the source listed here and fix the one that is wrong.

Last checked 3 December 2026.

## Motor controller

| Fact | Value | Source |
|---|---|---|
| Model | Sevcon (BorgWarner) **Gen4 DC**, sep-ex, for brushed DC motors. Not an AC Gen4 and not a Millipak. | Controller's own parameter file `base vehicle/loha.dcf` (product name "Gen4 DC"); Byron's knowledge-transfer sheet |
| Part number | 634F75601 | `base vehicle/byron-handover/Commissioning/Knowledge_Transfer_Integrated_2026-10-26.xlsx`, marked "Confirmed" |
| Voltage class and size | **60/72 V, 550 A**, read off the label ("Type: Gen4 60/72V 550A"), not the 36/48 V these notes used to give. It suits the 51 V pack: the guide gives this class a working range of 30.4 V to 80 V, and it stops working below 39.1 V. Size 4, 50 A field. | Zeke's photo, 30 December 2026, `base vehicle/sevcon_power_terminals.jpg`; `manuals/Gen4 DC Product Guide.pdf`, tables 2 and 4 |
| Power terminals | On the signal-connector side: B+ (red cable; a dummy post that only holds the fuse), F2 (fuse and green field wire on one bolt, which is how the guide draws it), B− (black braided sleeve). On the other side: A1 (white), F1 (yellow), A2 (blue). The B−, B+ and A2 labels are hidden in the photo; their places come from the guide's figure 10, and red shows through the braid on the B− cable, so read its label before relying on it. The fuse fitted is 500 A. | Same photo and guide |
| Bought from | Electric Motorsports (Raul Aguilar), San Leandro, new | Knowledge-transfer sheet |
| CAN | CANopen node 1, 500 kbit/s | `loha.dcf` |
| Model plate photo | `base vehicle/sevcon_power_terminals.jpg` shows the type. The part and serial numbers are behind the field wire. | |
| Manual to use | `manuals/Gen4 DC Product Guide.pdf`. The handover's `Gen4 Product Manual V3 4.pdf` is the AC Gen4 manual; its wiring drawings do not apply. | |

### Throttle input

Pin 19 is "Pot 1 wiper in". Per the Gen4 DC guide it takes either a 3-wire pot (500 Ω to 10 kΩ, fed from the controller's 5 V on pin 7 or 10 V on pin 6) or a voltage source of 0 to 5 V or 0 to 10 V. It is referenced to the controller's B− terminal, and the guide says the throttle ground must run straight to B−, with no shared path. Leave at least 0.5 V between the top of the valid throttle range and the wire-off fault level.

As commissioned by Byron (still in the controller): voltage input from an MCP4725 DAC, start voltage about 0.7 V, end voltage 1.5 V (`0x2910`, changed from 4.5 V). The DAC idles at about 0.50 V and Triangle sends about 1.45 V, which is near full demand, not 20 %. Measured again on 3 December 2026 with a multimeter, red probe on the DAC breakout's OUT pad, black probe on B− at the 48 V battery pack: 0.50 V idle, 1.44 V with Triangle held. A steady reading against B− shows the DAC's ground is tied to B−, the reference the Sevcon uses for this input. The reading is at the DAC end of the throttle wire. From OUT to the throttle input (Sevcon pin 19) the meter read 30 Ω the same day: not a plain wire (the leads alone read 0.3 Ω), and far too low for a divider. Whether it is a series resistor, a connector or the probe contact on the plug is not known; the voltage at pin 19 itself has not been measured. Into an input of 10 kΩ or more, 30 Ω drops under 5 mV at 1.44 V. Pin 19's input resistance is not confirmed. Not being chased: this cable is replaced when the M-boards go in (Zeke, 3 December 2026). Pin 6 (pot supply) is cut and unused.

**The throttle input reads 89 kΩ to B−, and the throttle wire is on the right pin (Zeke, 30 December 2026).** Key off, M3's Sevcon throttle connector (J64) unplugged, new 23-way plug in the Sevcon, meter checked at 0.1 Ω with its leads together:

| From | To | Volts | Ohms |
|---|---|---|---|
| THROTTLE (J64 pin 1) | B− (J64 pin 2), on the cable's plug | about 0 V | OL |
| THROTTLE (J64 pin 1) | the battery's own negative | 51.3 V | |
| the Sevcon's B− terminal (black braided cable) | the battery's own negative | 0 V | OL |
| the Sevcon's B− terminal | B− (J64 pin 2) | 0 V | OL |
| THROTTLE (J64 pin 1) | the Sevcon's B− terminal | 0 V | 89 kΩ |
| THROTTLE (J64 pin 1) | cavity 19 of the 23-way plug, plug out of the Sevcon | | 0.3 Ω, beeps |

- B− (J64 pin 2) was not connected to anything: B− is not in the 23-way plug but on the Sevcon's own power terminal (Zeke, 30 December 2026). So the first row says nothing about the throttle input.
- The throttle wire reaches Sevcon pin 19, so 89 kΩ is the throttle input's resistance with the controller unpowered. This rests on the black braided cable being on B−, whose label has not been read.
- The volts do not fit together: THROTTLE was at 51.3 V to battery negative, the Sevcon's B− terminal at 0 V to battery negative, and THROTTLE at 0 V to that terminal. The pack's disconnect or BMS may have changed state between readings; not checked.
- If the black braided cable is on B−, as the photo and the guide suggest, the Sevcon's negative was not joined to the battery's when these were taken.
- The new plug's wires are all black. On 3 December the old plug's throttle wire sat at a steady 0.50 V.

**Leave J64 unplugged from M3** until its B− wire (J64 pin 2) is on the Sevcon's B− terminal. Without it the throttle signal has no reference.

M3 keeps the voltage-source approach, isolated and referenced to B−.

### Signal connector

23-way AMPSeal, Tyco 770680-1. Pin numbers from the Gen4 DC guide, table 17.

| Pin | Gen4 DC function | Use on this car | M3 plan |
|---|---|---|---|
| 1 | Key switch in | Pack voltage with key on | not M3 |
| 3 | Digital input 3, usually FS1 | FS1 (foot switch), switched to B− | FS1 pin 3: matches |
| 8 | CAN High | CAN H | not through M3: port is isolated, see the CAN note below |
| 11 | Digital input 2, usually REV | Reverse, switched to B− | REV pin 11: matches |
| 15 | CAN Low | See note below | not through M3: port is isolated, see the CAN note below |
| 16 | Output supply + (battery voltage to the contactor coil's high side) | Line contactor coil | not M3 |
| 17 | Contactor out 1, low side, usually the line contactor | Line contactor coil | not M3 |
| 18 | Digital input 1, usually FWD | Forward, switched to B− | FWD pin 18: matches |
| 19 | Pot 1 wiper in (throttle) | Throttle from DAC | throttle pin 19: matches |
| 22 | CAN ground (not B−) | CAN ground | to the logic-side CAN node's ground, never B1− |
| 23 | CAN termination: link to pin 15 to switch in the internal 120 Ω | Jumper to 15 | |

Cut and insulated in the new plug: 2, 4, 5, 6, 7, 9, 10, 12, 13, 14, 20, 21 (`sevcon_new_plug_keep_cut.png`).

Digital inputs 1 to 3 are type A/B: about 68 to 82 kΩ to B+ and 70 kΩ to B−, so a switch to B− works as the car is wired now, and only about 1 mA flows.

**Pin pictures corrected 2 Dec 2026.** `sevcon_pinout_front.png`, `sevcon_pinout_wireside.png` and `sevcon_new_plug_keep_cut.png` used to label pin 23 "CAN Low" and pin 15 "CAN term", and the M3 docs wired CAN Low to 23. The guide has them the other way round: 15 is CAN Low and 23 is the termination link. With the 15–23 jumper in place it worked either way, but if the jumper is ever removed (for example, if another node becomes the bus end), the CAN Low wire must be on pin 15. The pictures, the M3 README, `drive-board-wiring.md`, the control page and the M3 circuit drawing now say pin 15. The pictures also used to mark pins 16/17 as "which is which unverified"; per the guide, 16 is the battery-voltage supply and 17 the switched low side, and the pinout pictures now say so.

**CAN port is isolated from B−. Measured 3 Dec 2026.** The guide only says CAN ground (pin 22) "should not be connected to B-", which doesn't say whether the port is isolated. Measured at the D9 breakout on the Sevcon's CAN wires, with the D9 cable to the CANable unplugged, against the controller's B− stud:

| Measurement | Reading | If tied to B− it would read |
|---|---|---|
| CAN ground (pin 22) to B−, pack disconnected | open | near 0 Ω |
| CAN High (pin 8) to B−, key on | 0.003 V | about 2.5 V |
| CAN High (pin 8) to CAN ground (pin 22), key on | 2.96 V | (shows the transceiver was powered) |
| CAN High (pin 8) to CAN Low (pin 15), key off | 120 Ω | (the internal terminator, via the 15–23 jumper) |

So the Sevcon's CAN transceiver is referenced to CAN ground (pin 22), with no DC path to B−. A CAN node at logic potential can connect to pins 8, 15 and 22 directly; pin 22 goes to that node's ground and stays off B1−. This is a DC measurement with a multimeter: it does not give the isolation's voltage rating.

**What this changes on M3.** M3's optional CAN circuit (U3, ISO1050, on both the rev A board and the one-board rev B) was drawn on the assumption that the Sevcon's CAN was referenced to B−: U3's bus side sits on ISO_GND (B1−) and pin 22 is left unconnected. With the port isolated, U3 and the Sevcon share no reference. **Do not fit U3.** To read the Sevcon over CAN, wire CAN High (pin 8), CAN Low (pin 15) and CAN ground (pin 22) to a transceiver at logic potential, for example M1's U4 on the control-box bus at 500 kbit/s. The next M3 revision drops U3, C7, C8, R6, R7, JP1, J61 and the CAN pins on J64.

With the D9 cable plugged in, CAN High to CAN Low read 40 Ω, so the cable and CANable side has two terminators (60 Ω). The bus should have two in total, the Sevcon's and one at the other end.

## Earlier mix-ups, settled

- **AC or DC.** The walkthrough notes (items 17 and 21) said the Gen4 drives AC motors and the motor "must be AC". That came from the AC Gen4 manual in the handover folder. The controller's own file, the part number and the commissioning record all say Gen4 DC sep-ex, so the motor is a separately excited brushed DC motor. The motor's nameplate is still unread.
- **Throttle scale.** Older notes say Triangle is 20 % throttle. That was true with the 4.5 V end voltage; at 1.5 V it is about 92 %.

## Base vehicle

| Fact | Value | Source |
|---|---|---|
| Vehicle | Taylor-Dunn B 2-48 burden carrier, 48 V. Bought running from Byron, October 2026. Serial, load plate and axle ratio not read yet. | `plan/base-vehicle.html` |
| Service manual | Taylor-Dunn MB-248-10 (covers the DC GT-drive B 2-48) | `base vehicle/byron-handover/Vehicle Drive/MB-248-10.pdf` |
| Drive | Sep-ex brushed DC motor on the Taylor-Dunn GT rear transaxle; rear-wheel drive; wheelbase about 55 in | walkthrough, spec sheet |
| Traction battery | 16S LiFePO4: 51.2 V nominal, 58.4 V full; Bluetooth BMS and smart shunt; disconnects, about 250 A main fuse, line contactor ahead of the Sevcon | `plan/power.html` |
| Sevcon battery limits (reported) | Battery current limit 25 A, regen 0 A (`0x2870` / `0x2871`); "fully charged battery" set to 48 V, to be checked against the 58.4 V pack | `plan/power.html`, knowledge-transfer sheet |
| House battery | 4S LiFePO4, 12.8 V, own BMS, 250 A fuse and bus | `plan/base-vehicle.html` |
| DC buses | 48 V, 24 V and 12 V; Victron Orion-Tr isolated converters, so pack negative is not the 12 V or 24 V ground | `plan/power.html` |
| Steering | Stepper on a worm gearbox; StepperOnline CL86T V3.0 closed-loop driver on 48 V | walkthrough |
| Steering motor | StepperOnline 34HE46-6004D-E1000, 6.0 A, 9 N·m, with encoder (the label is scratched; parts of the model number are hard to read). Not the 17HS24-2104S in Byron's inventory (`LohaDragon_Animatronic_Inventory.md`, item 3.2). | Label, Zeke's photo, 1 January 2027 |
| Steering driver wiring | Encoder block (EB+, EB-, EA+, EA-, VCC, EGND) fully wired; closed loop. Byron had only PUL+, PUL-, DIR+ and DIR- connected. Since 1 January 2027 all ten signal terminals go to M4's To CL86T (J3). Switch settings and what the alarm and in-position outputs mean: `control/pcb/drive-steering-m4/README.md`, Driver settings. | Zeke's photos of the driver, 3 December 2026 and 1 January 2027 |
| 48 V and 24 V switching | The 48 V cannot be turned off without also turning off the 24 V. | Zeke, 1 January 2027 |
| Brake | Progressive Automations PA-14P actuator with position feedback on the stock hydraulic brake, 24 V | `plan/base-vehicle.html` |
| Brake actuator wires | Five wires at the actuator. Red and black are the motor: thicker than the other three (they took 22 AWG ferrules, the rest 24 AWG). Blue to yellow reads 10 kΩ (12 December 2026). The datasheet (`base vehicle/byron-handover/Linear Actuators/PA-14P datasheet.pdf`, page 6) gives yellow as pot supply, white as pot ground and blue as wiper, a 10-turn 0 to 10 kΩ pot whose used range depends on stroke. **At M5's To actuator pot (J34), by the harness colours there** (30 December 2026, Zeke): yellow on J34 pin 1 (+3V3_SENS, 3.3 V to GND (TP1) powered), green the wiper on pin 2 (POT_WIPER), white on pin 3 (GND_S, 0.3 Ω to TP1). Yellow to white reads 10 kΩ at both rod positions. This matches the datasheet, the harness's green standing for the actuator's blue. Wired so, BRAKE_POT (via `m1_bench_test`) read 0.16 V retracted and 0.48 V extended, **rising as the brake extends**; the extended reading was not taken at a measured stroke. Earlier wiper readings of 460 Ω retracted and 1.432 kΩ about 2 cm extended fit only if they were green to white, not green to yellow as reported (inference). Retracted, about 9.5 in between mounting holes, which the manual's stroke + 5.51 in makes a 4 in stroke. Red on BRAKE_M+ (M5 To actuator motor, J33 pin 1) and black on BRAKE_M− retracts the actuator, so red positive retracts (M5 rev B bring-up on the car's 24 V, 16 December 2026). Byron's harness splices on its own red, green and blue wires, so colours further along the harness do not match. 24 V taken from Byron's setup; the actuator's label not read. | Zeke, ohmmeter at the car, 12 December 2026 |
| Drive sequence | Direction first, then FS1, then throttle; the Sevcon refuses any other order | walkthrough, commissioning record |
| Camp power | 58.4 V charger, WZRELB 3000 W pure-sine inverter, stereo | walkthrough |
| Stance | The deck slopes as the car sits unloaded: the rear rides high because the suspension is set up for more weight in back. Expected to level under load; not measured. | Zeke, 1 December 2026 |

**The 1 December 2026 scans were taken with the rear on a jack.** `base vehicle/measure/Mission District.ply` and the Scaniverse OBJ zip (both kept out of git) show about 27 in from frame to ground at the rear and 18 in at the front, which overstates the natural rake. Frame geometry from those scans is valid; deck heights, ground clearance and wheel-to-frame positions are not the resting stance. Model the frame in its own coordinates with the deck plane as datum, treat rake and ride height as separate parameters, and take them only from tape measurements made with the car off the jack.
