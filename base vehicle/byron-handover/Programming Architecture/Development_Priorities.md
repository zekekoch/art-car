# Loha Dragon Animatronics Controller — Development Priorities

**Version:** 2.1.0  
**Date:** 2026-02-07  
**Platform:** Arduino Mega 2560 + PS2 Wireless Controller #2

---

## Completed (v2.0.0 → v2.1.0)

These items have been implemented in the current codebase and are ready for hardware verification.

| # | Item | Files Modified | Status |
|---|------|----------------|--------|
| 1 | CL86T ALM fault monitoring — ALM+ inputs read every tick, fault latched to SafetyManager | Safety.h, LD_Config.h, .ino | ✅ Code complete, **needs wiring** |
| 2 | CL86T ENA hard-disable — drivers disabled in BOOT/LOCKOUT/FAULT, enabled only in MANUAL | Safety.h, LD_Config.h, .ino | ✅ Code complete, **needs wiring** |
| 3 | CL86T DIR setup time — 6 µs delay enforced after direction changes before step pulses | StepperAxis.h, LD_Config.h | ✅ Complete |
| 4 | Per-axis feedback calibration — constructor accepts fbMin/fbMax per actuator | ActuatorLinear.h, LD_Config.h, .ino | ✅ Code complete, **needs measured values** |
| 5 | Serial diagnostics — 5 Hz status dump toggled by SELECT+START | Diagnostics.h (new), LD_Config.h, .ino | ✅ Complete |
| 6 | Inter-Mega e-stop link — ESTOP_HARDWIRED_OUT driven LOW on fault/lockout | Safety.h, .ino | ✅ Code complete, **needs wiring verification** |
| 7 | PI controller with anti-windup — replaces pure-P, configurable Kp/Ki/iMax | ActuatorLinear.h, LD_Config.h | ✅ Complete, **needs tuning** |
| 8 | Feedback fault propagation — out-of-range ADC latches FB_RANGE fault | ActuatorLinear.h, Safety.h, .ino | ✅ Complete |

---

## Priority 0 — Hardware Bring-Up (Do Before First Power-Up)

These are physical wiring and verification tasks that must be completed before energizing any actuators.

### P0-A: Wire CL86T ALM Outputs

Connect ALM+ from each CL86T driver to the Mega through a 4.7 kΩ pull-up resistor to 5V. The ALM output is open-collector: low impedance (to ALM−) in normal operation, high impedance on fault. The pull-up provides a clean HIGH to the Mega input when faulted.

- Neck D driver ALM+ → D27 (with 4.7 kΩ pull-up to 5V)
- Neck E driver ALM+ → D28 (with 4.7 kΩ pull-up to 5V)
- ALM− from each driver → common GND

**Verify:** With drivers powered but no fault, D27 and D28 should read LOW. Disconnect a motor phase wire — the driver should fault and the pin should read HIGH within one scan cycle.

### P0-B: Wire CL86T ENA Outputs

Connect ENA+ from each CL86T to a Mega output pin. NPN mode: HIGH = enabled, LOW = disabled.

- Neck D driver ENA+ → D29
- Neck E driver ENA+ → D4
- ENA− from each driver → common GND

**Verify:** In SAFE_LOCKOUT, both pins should be LOW (drivers disabled, motors free to rotate by hand). Press START to enter MANUAL — pins go HIGH and motors hold position.

**Note on D4:** This pin shares Timer0 (OCR0B). Since we're using it as a plain digital output (not PWM), this is safe. However, if Timer0 prescaler is ever modified, verify no side effects on `delay()`/`millis()`.

### P0-C: Verify Inter-Mega E-Stop Link

The emergency shutdown signal wire between both Megas is already physically present per the inventory document. Verify correct routing:

- Animatronics Mega pin 41 (output) → Drive Mega's corresponding e-stop input pin
- Drive Mega's e-stop output → Animatronics Mega pin 40 (input)
- Both sides use INPUT_PULLUP; active level is LOW

**Test sequence:** Power both Megas. Animatronics board starts in SAFE_LOCKOUT → pin 41 reads LOW (active). Confirm Drive Mega sees the e-stop assertion. Press START on PS2 Behave controller → Animatronics enters MANUAL → pin 41 goes HIGH (safe). Disconnect PS2 → board reverts to LOCKOUT → pin 41 goes LOW again.

### P0-D: Calibrate Actuator Feedback Ranges

The config file uses placeholder values (fbMin=150, fbMax=900) for all axes. PA-04-HS actuators with hall-effect feedback will have different actual ranges unit-to-unit.

**Procedure for each axis (NeckA, NeckB, NeckC, TailExt):**

1. Enable serial diagnostics (SELECT+START in MANUAL)
2. Manually drive the actuator to its fully retracted hard stop
3. Record the raw ADC value from the diagnostics output (`fb:` field)
4. Drive to fully extended hard stop, record value
5. Add 5% margin inward on each end to avoid banging limits
6. Update the corresponding `NECK_x_FB_MIN` / `NECK_x_FB_MAX` in LD_Config.h
7. Recompile and upload

Until this is done, the PI controller may chase targets that fall outside the physical range — it won't be dangerous (the feedback fault detection will catch truly out-of-range readings), but positioning accuracy will be poor.

### P0-E: Wire PS2 Receiver

Connect wireless PS2 receiver to SPI-area pins on the Mega:

- CLK → D52, CMD → D51, ATT → D53, DAT → D50
- Power: 3.3V or 5V (check receiver module), GND

**Verify:** Upload code, open Serial Monitor at 115200. If PS2 link is lost, board stays in SAFE_LOCKOUT and diagnostics (if enabled) prints `PS2LOST`.

---

## Priority 1 — Bench Testing & Tuning

Once wiring is verified, these tasks validate correct operation on the bench.

### P1-A: Tune PI Controller Gains

Start with the defaults (Kp=0.35, Ki=0.02, iMax=80) and test each axis:

1. Command a step change from 0.3 → 0.7 on one axis at a time
2. Watch the diagnostics feedback (`fb:` field) settle
3. If it overshoots, reduce Kp by 20%
4. If it settles short of target (steady-state offset), increase Ki by 50%
5. If it oscillates slowly, reduce Ki and/or reduce iMax

The integral term primarily exists to eliminate the steady-state offset that the pure-P controller exhibited under load. For the PA-04 actuators with heavy neck structure loading, expect Ki to need increasing from the 0.02 default.

Per-axis gains can be set individually by passing different values to the ActuatorLinear constructor in the .ino file.

### P1-B: Verify Stepper DIR Setup Time

With diagnostics enabled, command yaw oscillation (move left stick left-right rapidly). Monitor for CL86T red LED blinks (position following error = 7 blinks). If the driver faults during rapid direction reversals, increase `CL86T_DIR_SETUP_US` from 6 to 10 µs.

### P1-C: Test Safety Interlocks

Walk through each fault path and verify correct behavior:

| Test | Action | Expected Result |
|------|--------|-----------------|
| PS2 link loss | Turn off PS2 receiver | Immediate SAFE_LOCKOUT, all outputs stop, E-stop asserted to Drive Mega |
| Hard E-stop | Assert LOW on pin 40 | SAFE_LOCKOUT, stepper drivers disabled |
| CL86T fault | Disconnect one motor phase | ALM detected, FAULT state, steppers disabled |
| Feedback fault | Disconnect one feedback wire | ADC reads ~0, FB_RANGE fault latched |
| START long-press | Hold START > 1.5 sec | SAFE_LOCKOUT from any state |
| Deadman release | Release R1 in MANUAL | Sequence aborted, targets ramp to neutral |
| Fault clear | Press START after fault resolves | Transitions FAULT → LOCKOUT → MANUAL |

### P1-D: Exercise Relay Watchdogs

Verify that smoke relay auto-shuts off after 8 seconds (SMOKE_MAX_ON_MS) and tail-end relays after 1.5 seconds (TAIL_END_MAX_ON_MS). These are last-resort hardware protection against stuck-on conditions.

---

## Priority 2 — Migrate Steppers to Timer ISRs

**Current state:** Software stepping with `delayMicroseconds(3)` in a tight loop. Works but blocks the main loop, accumulates timing jitter, and consumes CPU cycles.

**Target:** Timer1 ISR for Neck D (pin 11 = OC1A), Timer3 ISR for Neck E (pin 3 = OC3C). The pin assignments were deliberately chosen for this migration.

**Why this matters:** When head servos (Zone 1: ~20 servos) are added, the loop budget will be consumed by servo update calculations. The current blocking step generation will compete for CPU time and stepper performance will degrade. The Drive code's Timer1 steering ISR is a direct implementation template.

**Implementation sketch:**

1. Configure Timer1 in CTC mode with variable OCR1A for step frequency
2. ISR toggles OC1A (pin 11) for step pulses
3. StepperAxis becomes a thin wrapper that sets the timer compare value based on desired rate
4. Direction changes set the DIR pin and defer pulses for one ISR cycle (DIR setup time)
5. Rate = 0 disables the timer output compare interrupt

**Estimated effort:** Moderate — the pattern is proven in the Drive code, but adapting for two independent timers on two axes requires careful register management.

---

## Priority 3 — Head Servo Integration (Zone 1)

**Scope:** ~20 servos across eyes (4), eyebrows (2), nose (2), mouth (6), ears (4), tongue (2). Plus 3 HD servos for head-to-neck articulation.

**Constraints identified:**

- Timer5 (pins 44/45/46) is currently used for actuator PWM via `analogWrite()`. The standard Servo library on Mega uses Timer5. This is a direct conflict.
- Option A: Use a PCA9685 I2C servo driver board (16 channels per board, 2 boards = 32 channels). Frees all Mega timers. I2C is on pins 20/21 (reserved in inventory).
- Option B: Use Timer4 (pins 6/7/8) for servos if actuator PWM can be moved to software PWM or a different timer. Less clean.
- Option A is strongly recommended — the PCA9685 handles servo pulse generation in hardware, reducing Mega CPU load significantly.

**Pin budget:** Head servo pins 4, 5, 6, 7, 8, 9, 12, 13 were tentatively allocated in the inventory document. With PCA9685, most of these are freed since servos route through I2C. Only the HD servos (head-to-neck, higher torque) might need direct Mega PWM pins.

**New ControlPage:** Add `PAGE_HEAD` to the page system. Map PS2 sticks to eye gaze, eyebrow raise, mouth open/close. Presets for expressions (angry, happy, surprised).

---

## Priority 4 — Effects Expansion

### P4-A: Expand RelayId Enum

Current RelayId has 4 entries (HORN, SMOKE, TAIL_END_1, TAIL_END_2). The inventory shows additional relay-controlled effects that need registration:

| Effect | Pin | RelayId to Add |
|--------|-----|----------------|
| Eye LEDs | D30 | EYE_LEDS |
| Tongue Pneumatic | D31 | TONGUE_PNEU |
| Tongue Liquid | D32 | TONGUE_LIQ |
| Spit Liquid | D33 | SPIT_LIQ |

These pins are already defined in LD_Config.h but not yet registered in RelayManager. Expand `RelayId::COUNT` to 8 and register in `setup()`.

### P4-B: SP608E LED Controller Integration

The SP608E has 4 trigger inputs for scene selection. Route from Mega digital outputs to SP608E trigger pins. Could use Serial2 (TX2=16, RX2=17) if the SP608E supports serial control, otherwise simple digital triggers.

LED strings by zone: torso outline (WS2811 × 3 channels), body ground/down lights (WS2815 × 2), body roof (WS2811), tail outline (WS2811 × 3). All through the single SP608E 8-channel controller.

### P4-C: Miscellaneous Relays (Zone 7)

Generator start/stop, stereo amps on/off, train air horn — these are simple relay toggles that need pin assignments from the remaining free digital pins (D5, D7, D8, D9, D12, D13, D14–D19, D42–D49).

---

## Priority 5 — Sequence Architecture Overhaul

**Current:** Hardcoded `switch/case` in Sequencer.h with magic numbers for timing and positions. Two sequences (ROAR, TAIL_WHIP).

**Target:** Table-driven approach where each sequence is an array of step descriptors:

```cpp
struct SeqStep {
  uint16_t durationMs;
  Targets  targetOverrides;
  float    blendAlpha;
  uint32_t relayMaskOn;
  uint32_t relayMaskOff;
};
```

Benefits: define new sequences as data (not code), easier to tune timing/positions without recompiling logic, eventually loadable from SD card or serial from the Toughbook.

**Estimated effort:** Low-medium. The SeqStep struct and a linear walk-through executor replaces the per-sequence `tick*()` methods.

---

## Priority 6 — Toughbook Integration

**Serial1** (TX1=D18, RX1=D19) is reserved for communication with the Toughbook master computer. Protocol TBD — likely a simple ASCII command/response or lightweight binary framing.

Capabilities to expose:

- Remote state control (arm/disarm, fault clear)
- Target override (Toughbook sends absolute positions)
- Sequence trigger by ID
- Telemetry upload (feedback values, fault history, relay states)
- Firmware parameter tuning (PI gains, slew rates) without recompile

This enables the touchscreen GUI on the Toughbook to provide a higher-level control interface and logging.

---

## Priority 7 — EEPROM Persistent Calibration

Store per-axis feedback calibration ranges, PI gains, trim offsets, and stepper parameters in EEPROM (4 KB available on Mega 2560). Use checksum validation (matching the Drive code pattern) to protect against corruption.

**Auto-calibration routine:** On a special startup gesture (hold SELECT+CROSS during boot), slowly drive each actuator to both hard stops, record the feedback extremes, compute safe margins, and write to EEPROM. Eliminates manual calibration step after actuator replacement.

---

## Priority 8 — Stall Detection for Linear Actuators

The PA-04-HS actuators have a 20% duty cycle rating (4 minutes on, 16 minutes off). Without stall detection, the PI controller will indefinitely drive a mechanically stalled actuator at full PWM, risking thermal damage.

**Detection approach:** If feedback hasn't moved more than N ADC counts over M milliseconds while PWM is above a threshold, declare a stall. Reduce PWM to zero, latch a `STALL` fault sub-code, and report via diagnostics.

**Parameters to tune:** movement threshold (~5 ADC counts), time window (~500 ms), minimum PWM for detection (~100/255).

---

## Deferred / Future Considerations

| Item | Notes |
|------|-------|
| Body zone (Zone 5) actuators | TBD in inventory — vertical hydraulic, horizontal/extension motors not yet specified |
| AS5600 magnetic encoder integration | Datasheet in project knowledge; could replace hall-effect feedback for higher resolution |
| Condition Monitor & Failsafe system | Separate compute node in architecture; interface protocol TBD |
| SD card sequence loading | Requires SPI (pins 50–53 currently used by PS2); may need PS2 on software SPI or a shared bus strategy |
| Wireless telemetry | Bluetooth or WiFi module for remote monitoring during field operation |
