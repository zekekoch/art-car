# Loha Dragon — Device Voltage Reference
**Version:** 1.0 | **Project:** Loha Dragon Animatronic Vehicle | **Date:** 2026-03-10

---

## Power Rail Summary

| Rail | Voltage | Primary Consumers |
|------|---------|-------------------|
| High Voltage (Traction) | **48V DC** | Sevcon Gen4 motor controller |
| High Voltage (Stepper) | **48V DC** (24–80V range) | CL86T closed-loop stepper drivers |
| Medium Voltage (Actuator) | **24V DC** | PA-04-HS neck actuators, PA-14P brake actuator, MDD10A motor power |
| Low Voltage (Lighting) | **12V DC** | LED eyes, visibility lights, WS2815 ground LEDs, chandelier flame |
| Logic / Control | **5V DC** | Arduino Mega, MCP4725 DAC, MDD10A logic, RS485 module, relays, WS2811 controllers |
| Sensor | **3.3–5V DC** | DS18B20 temperature sensor |

---

## Component Voltage Table

### Compute & Control

| Component | Part | Supply Voltage | Logic Level | Notes |
|-----------|------|---------------|-------------|-------|
| Drive Controller | Arduino Mega 2560 | 7–12V (barrel) / 5V (USB) | 5V | 5V logic only; 3.3V output pin available (50 mA max) |
| DAC (Throttle) | MCP4725 | 2.7–5.5V (VDD) | 5V | Typical: 5V; Output = 0 to VDD; I2C bus |

---

### Traction Subsystem

| Component | Part | Supply Voltage | Logic/Signal | Notes |
|-----------|------|---------------|-------------|-------|
| Traction Motor Controller | Sevcon Gen4 | 24–110V DC (battery, model-dependent) | Vb (battery ref) | 72/80V version: 50.4–96V working range; key-switch input = Vb; 5V aux output (Pin 10, Size 2/4) |
| Throttle DAC Output | MCP4725 → Gen4 Analog In | 0–5V analog signal | — | Analog throttle command to Gen4 |

---

### Braking Subsystem

| Component | Part | Supply Voltage | Logic Level | Notes |
|-----------|------|---------------|-------------|-------|
| Brake Driver | Cytron MDD10A | 5–30V DC (motor power) | 3.3–5V | Rev2.0 supports 30V max; 10A cont., 30A peak per channel |
| Brake Actuator | PA-14P Linear Actuator | 12–48V DC | — | Typical operation: 24V; 10kΩ pot feedback; IP54 |

---

### Steering Subsystem

| Component | Part | Supply Voltage | Logic Level | Notes |
|-----------|------|---------------|-------------|-------|
| Steering Driver | CL86T Closed-Loop | 24–80V DC | 5V (PUL/DIR/ENA) | Recommended: 48V; 30–72V leaves back-EMF margin |
| Steering Motor | 17HS24-2104S (NEMA 17) | — (driven by CL86T) | — | 2.1A/phase; ~5000 gf·cm torque at 24V |

---

### Neck / Animatronics Subsystem

| Component | Part | Supply Voltage | Logic Level | Notes |
|-----------|------|---------------|-------------|-------|
| Neck Actuator Driver | Cytron MDD10A (x2) | 5–30V DC (motor power) | 3.3–5V | One driver per actuator pair |
| Neck Vertical Actuators | PA-04-HS (x3) | 12V or 24V DC | — | 6A full-load per actuator at 24V; IP66 |
| Neck Horizontal Driver | CL86T Closed-Loop | 24–80V DC | 5V | Recommended: 48V |
| Neck Horizontal Motor | 34HS31-6004D-E1000 (NEMA 34) | — (driven by CL86T) | — | 6.0A/phase; 1000 PPR encoder |
| Neck Actuator Driver (alt/spare) | DM332T Open-Loop | 10–30V DC | 5V | Recommended: 24V; max 30V |

---

### Sensors & Communication

| Component | Part | Supply Voltage | Logic Level | Notes |
|-----------|------|---------------|-------------|-------|
| Temperature Sensor | DS18B20 | 3.0–5.5V (external power) | 1-Wire | Recommended: external powered mode, ~3.6 kΩ pull-up to 5V; parasite mode unreliable at 3.3V |
| RS485 Module (LED Panel) | Waveshare SP485/MAX485 | 5V DC | 5V TTL | Half-duplex; DE/RE on A1; TX/RX on Serial1 (pins 18/19) |

---

### Lighting & Effects

| Component | Part | Supply Voltage | Notes |
|-----------|------|---------------|-------|
| Outline LEDs (body, tail, torso) | WS2811 LED strings | 12V DC | Controlled via SP608E or relay |
| Ground / "Laser" effects | WS2811 remote units | 5V DC | SP608E controller with 4 triggers |
| Ground / downlight LEDs | WS2815 LED strings | 12V DC | Backup data line; direct drive |
| Eyes (2) | 12V LED modules | 12V DC | Relay-switched |
| Chandelier flame | 12V LED | 12V DC | Relay-switched |
| Visibility lights (front/rear) | 12V lamp | 12V DC | Relay-switched |
| LED Controller | SP608E | 5V DC | 8-ch WS2811/WS2815/SK6812 |
| Relay board (effects/aux) | 5V coil relay | 5V DC (coil) | Switched from Mega GPIO |

---

### Servos (Animatronics — Future Mega)

| Component | Supply Voltage | Notes |
|-----------|---------------|-------|
| Head servos (~20x: eyes, brows, mouth, ears, nose, tongue) | 5–6V DC | Requires external BEC; not sourced from Mega 5V pin |
| Head-to-neck HD servos (x3) | 6V DC | Heavy-duty, may need dedicated 6V rail |

---

## Power Rail Budgets

| Rail | Voltage | Estimated Peak Current | Estimated Power |
|------|---------|----------------------|-----------------|
| Traction (Gen4 battery) | 48V DC | ~20A (traction load) | ~1000W |
| Stepper power (CL86T x2) | 48V DC | ~16A (8A each) | ~768W |
| Actuator power (PA-04 x3) | 24V DC | ~18A (6A each full load) | ~432W |
| Motor driver power (MDD10A) | 24V DC | ~10A per channel | ~240W |
| Lighting (12V LED strings) | 12V DC | ~5A | ~60W |
| Logic / Control rail | 5V DC | ~15A (Mega + all logic + servos) | ~75W |
| Sensor rail | 3.3–5V | <100 mA | Negligible |

> **Note:** The 48V stepper and 48V traction rails may share a single 48V supply if capacity is sufficient; verify total combined peak draw before sharing.

---

## Logic Signal Levels Summary

| Signal Type | Level | Used By |
|-------------|-------|---------|
| Arduino GPIO (PUL/DIR/ENA/PWM) | 5V TTL | CL86T, MDD10A, RS485 DE/RE |
| I2C (SDA/SCL) | 5V | MCP4725 DAC |
| 1-Wire | 5V (pull-up) | DS18B20 |
| RS485 differential | ±5V (differential) | Waveshare SP485 to LED panel |
| Gen4 Analog In (throttle) | 0–5V analog | MCP4725 output → Sevcon Gen4 |
| Gen4 Digital Inputs | Vb (battery) logic | Direction, foot switch, seat switch |
| PS2 Receiver | 3.3V | Sony DualShock wireless receiver |

---

*Sources: Component datasheets (CL86T V3.0, PA-14P, PA-04-HS, MDD10A Rev2.0, MCP4725, Sevcon Gen4 V3.4, DM332T), Loha Dragon Animatronic Inventory, Arduino Mega 2560 Reference.*
