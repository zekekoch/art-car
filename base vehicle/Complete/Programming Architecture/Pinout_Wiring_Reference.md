# Loha Dragon Animatronics — Mega 2560 Pinout & Wiring Reference

**Version:** 2.1.0  
**Date:** 2026-02-07  
**Board:** Arduino Mega 2560 Rev3 (ATmega2560 @ 16 MHz)

---

## Master Pin Allocation Table

Every pin on the Mega is accounted for below. Pins marked **ACTIVE** are used in the v2.1.0 codebase. Pins marked **RESERVED** are allocated in the inventory for future use. Pins marked **FREE** are available.

### Digital Pins

| Pin | Port | Timer/Alt | Assignment | Direction | Connects To | Wire Color | Status |
|-----|------|-----------|------------|-----------|-------------|------------|--------|
| 0 | PE0 | RX0 | Serial0 RX | IN | USB (debug) | — | ACTIVE |
| 1 | PE1 | TX0 | Serial0 TX | OUT | USB (debug) | — | ACTIVE |
| 2 | PE4 | Timer3B/INT4 | Neck E DIR | OUT | CL86T #2 DIR+ | — | ACTIVE |
| 3 | PE5 | Timer3C/INT5 | Neck E STEP | OUT | CL86T #2 PUL+ | — | ACTIVE |
| 4 | PG5 | Timer0B | CL86T #2 ENA | OUT | CL86T #2 ENA+ | — | **NEW v2.1** |
| 5 | PE3 | Timer3A | — | — | — | — | FREE |
| 6 | PH3 | Timer4A | Tail Ext PWM | OUT | MDD10A #3 PWM1 | — | ACTIVE |
| 7 | PH4 | Timer4B | — | — | — | — | FREE |
| 8 | PH5 | Timer4C | — | — | — | — | FREE |
| 9 | PH6 | Timer2B | — | — | — | — | FREE |
| 10 | PB4 | Timer2A | Neck D DIR | OUT | CL86T #1 DIR+ | — | ACTIVE |
| 11 | PB5 | **Timer1A** | Neck D STEP | OUT | CL86T #1 PUL+ | — | ACTIVE |
| 12 | PB6 | Timer1B | — | — | — | — | FREE |
| 13 | PB7 | Timer0A/LED | — | — | (Built-in LED) | — | FREE |
| 14 | PJ1 | TX3 | — | — | — | — | FREE |
| 15 | PJ0 | RX3 | — | — | — | — | FREE |
| 16 | PH1 | TX2 | Serial2 TX | OUT | SP608E triggers | — | RESERVED |
| 17 | PH0 | RX2 | Serial2 RX | IN | SP608E triggers | — | RESERVED |
| 18 | PD3 | TX1/INT3 | Serial1 TX | OUT | Toughbook link | — | RESERVED |
| 19 | PD2 | RX1/INT2 | Serial1 RX | IN | Toughbook link | — | RESERVED |
| 20 | PD1 | SDA | I2C SDA | I/O | PCA9685 / expansion | — | RESERVED |
| 21 | PD0 | SCL | I2C SCL | OUT | PCA9685 / expansion | — | RESERVED |
| 22 | PA0 | — | Neck A DIR | OUT | MDD10A #1 DIR1 | — | ACTIVE |
| 23 | PA1 | — | Neck B DIR | OUT | MDD10A #1 DIR2 | — | ACTIVE |
| 24 | PA2 | — | Neck C DIR | OUT | MDD10A #2 DIR1 | — | ACTIVE |
| 25 | PA3 | — | Torso Hyd | OUT | Hydraulic solenoid relay | — | ACTIVE |
| 26 | PA4 | — | Tail Ext DIR | OUT | MDD10A #3 DIR1 | — | ACTIVE |
| 27 | PA5 | — | CL86T #1 ALM | IN | CL86T #1 ALM+ (w/ pull-up) | — | **NEW v2.1** |
| 28 | PA6 | — | CL86T #2 ALM | IN | CL86T #2 ALM+ (w/ pull-up) | — | **NEW v2.1** |
| 29 | PA7 | — | CL86T #1 ENA | OUT | CL86T #1 ENA+ | — | **NEW v2.1** |
| 30 | PC7 | — | Eye LEDs relay | OUT | Relay board CH1 | — | ACTIVE (registered) |
| 31 | PC6 | — | Tongue Pneu relay | OUT | Relay board CH2 | — | ACTIVE (registered) |
| 32 | PC5 | — | Tongue Liq relay | OUT | Relay board CH3 | — | ACTIVE (registered) |
| 33 | PC4 | — | Spit Liq relay | OUT | Relay board CH4 | — | ACTIVE (registered) |
| 34 | PC3 | — | Horn relay | OUT | Relay board CH5 | — | ACTIVE |
| 35 | PC2 | — | Smoke relay | OUT | Relay board CH6 | — | ACTIVE |
| 36 | PC1 | — | Tail Hyd UP | OUT | Hydraulic valve UP | — | ACTIVE |
| 37 | PC0 | — | Tail Hyd DOWN | OUT | Hydraulic valve DOWN | — | ACTIVE |
| 38 | PD7 | — | Tail End Relay 1 | OUT | Relay board CH7 | — | ACTIVE |
| 39 | PG2 | — | Tail End Relay 2 | OUT | Relay board CH8 | — | ACTIVE |
| 40 | PG1 | — | E-Stop IN | IN | Drive Mega e-stop output | — | ACTIVE |
| 41 | PG0 | — | E-Stop OUT | OUT | Drive Mega e-stop input | — | ACTIVE |
| 42 | PL7 | — | — | — | — | — | FREE |
| 43 | PL6 | — | — | — | — | — | FREE |
| 44 | PL5 | **Timer5C** | Neck A PWM | OUT | MDD10A #1 PWM1 | — | ACTIVE |
| 45 | PL4 | **Timer5B** | Neck B PWM | OUT | MDD10A #1 PWM2 | — | ACTIVE |
| 46 | PL3 | **Timer5A** | Neck C PWM | OUT | MDD10A #2 PWM1 | — | ACTIVE |
| 47 | PL2 | — | — | — | — | — | FREE |
| 48 | PL1 | — | — | — | — | — | FREE |
| 49 | PL0 | — | — | — | — | — | FREE |
| 50 | PB3 | MISO/SPI | PS2 DAT | IN | PS2 receiver data | — | ACTIVE |
| 51 | PB2 | MOSI/SPI | PS2 CMD | OUT | PS2 receiver command | — | ACTIVE |
| 52 | PB1 | SCK/SPI | PS2 CLK | OUT | PS2 receiver clock | — | ACTIVE |
| 53 | PB0 | SS/SPI | PS2 ATT | OUT | PS2 receiver attention | — | ACTIVE |

### Analog Pins

| Pin | ADC Ch | Port | Assignment | Connects To | Status |
|-----|--------|------|------------|-------------|--------|
| A0 | ADC0 | PF0 | Neck A Feedback | PA-04 #1 hall-effect signal | ACTIVE |
| A1 | ADC1 | PF1 | Neck B Feedback | PA-04 #2 hall-effect signal | ACTIVE |
| A2 | ADC2 | PF2 | Neck C Feedback | PA-04 #3 hall-effect signal | ACTIVE |
| A3 | ADC3 | PF3 | Tail Ext Feedback | Tail actuator potentiometer | ACTIVE |
| A4 | ADC4 | PF4 | — | — | FREE |
| A5 | ADC5 | PF5 | — | — | FREE |
| A6 | ADC6 | PF6 | — | — | FREE |
| A7 | ADC7 | PF7 | — | — | FREE |
| A8 | ADC8 | PK0 | — | — | FREE |
| A9 | ADC9 | PK1 | — | — | FREE |
| A10 | ADC10 | PK2 | — | — | FREE |
| A11 | ADC11 | PK3 | — | — | FREE |
| A12 | ADC12 | PK4 | — | — | FREE |
| A13 | ADC13 | PK5 | — | — | FREE |
| A14 | ADC14 | PK6 | — | — | FREE |
| A15 | ADC15 | PK7 | — | — | FREE |

### Power Pins

| Pin | Assignment | Notes |
|-----|------------|-------|
| 5V | Logic power | To PS2 receiver, pull-up resistors, relay board logic |
| 3.3V | — | Available if PS2 receiver is 3.3V variant |
| GND | Common ground | **All external devices must share a common ground with Mega** |
| VIN | Board power | 7–12V input (or power via USB) |
| AREF | — | Leave unconnected (using default 5V reference) |
| RESET | — | Leave unconnected |

---

## Timer Allocation

| Timer | Bits | Pins Affected | Current Use | Notes |
|-------|------|---------------|-------------|-------|
| Timer0 | 8 | D4, D13 | **Arduino core** (delay/millis/micros) | Do not modify prescaler. D4 used as digital-only for CL86T ENA — safe. |
| Timer1 | 16 | **D11**, D12 | Neck D STEP (software stepping now, Timer1 ISR target) | Migration to hardware CTC ISR is Priority 2 |
| Timer2 | 8 | D9, D10 | D10 used as digital-only for Neck D DIR | Available for other PWM if needed |
| Timer3 | 16 | D2, **D3**, D5 | Neck E STEP (software stepping now, Timer3 ISR target) | Migration to hardware CTC ISR is Priority 2 |
| Timer4 | 16 | **D6**, D7, D8 | Tail Ext PWM (analogWrite on D6) | D7, D8 available for PWM |
| Timer5 | 16 | **D44, D45, D46** | Neck A/B/C actuator PWM | Servo library conflict — use PCA9685 for servos instead |

---

## Wiring by Subsystem

### Neck Linear Actuators (PA-04-HS × 3 via MDD10A × 2)

Two MDD10A dual-channel drivers handle three actuators (MDD10A #1 = channels A+B, MDD10A #2 = channel A only).

```
MDD10A #1                              MDD10A #2
┌──────────────┐                       ┌──────────────┐
│ PWR+  ── 24V │                       │ PWR+  ── 24V │
│ PWR-  ── GND │                       │ PWR-  ── GND │
│              │                       │              │
│ PWM1  ← D44 │ (Neck A speed)        │ PWM1  ← D46 │ (Neck C speed)
│ DIR1  ← D22 │ (Neck A direction)    │ DIR1  ← D24 │ (Neck C direction)
│ M1A ──→ PA-04 #1 Motor +            │ M1A ──→ PA-04 #3 Motor +
│ M1B ──→ PA-04 #1 Motor -            │ M1B ──→ PA-04 #3 Motor -
│              │                       │              │
│ PWM2  ← D45 │ (Neck B speed)        │ PWM2     N/C │
│ DIR2  ← D23 │ (Neck B direction)    │ DIR2     N/C │
│ M2A ──→ PA-04 #2 Motor +            │              │
│ M2B ──→ PA-04 #2 Motor -            │              │
│ GND ─── Mega GND                     │ GND ─── Mega GND
└──────────────┘                       └──────────────┘

Feedback wiring (from each PA-04 hall-effect sensor):
  PA-04 #1 Signal ──→ A0
  PA-04 #2 Signal ──→ A1
  PA-04 #3 Signal ──→ A2
  PA-04 VCC ── 5V (from Mega or external)
  PA-04 GND ── common GND
```

### Neck Steppers (NEMA 34 × 2 via CL86T × 2)

```
CL86T #1 (Neck D — Front Horizontal)
┌──────────────────────────────┐
│ Control Terminal              │
│   PUL+  ← D11  (step pulse) │       ┌──────────────────┐
│   PUL-  ── GND               │       │ Motor Terminal    │
│   DIR+  ← D10  (direction)  │       │   A+ ── Motor A+  │
│   DIR-  ── GND               │       │   A- ── Motor A-  │
│   ENA+  ← D29  (enable) NEW │       │   B+ ── Motor B+  │
│   ENA-  ── GND               │       │   B- ── Motor B-  │
│                              │       │  +Vdc ── 48V     │
│ Status Terminal              │       │   GND ── PSU GND  │
│   ALM+  ──→ D27 (fault) NEW │       └──────────────────┘
│   ALM-  ── GND               │
│                              │       Pull-up: 4.7kΩ from D27 to 5V
│ Encoder Terminal             │
│   EA+/EA-/EB+/EB- ← Motor   │
│   VCC ── (driver supplies 5V)│
│   EGND ── Signal GND         │
└──────────────────────────────┘

CL86T #2 (Neck E — Front Horizontal)
┌──────────────────────────────┐
│ Control Terminal              │
│   PUL+  ← D3   (step pulse) │       (Same motor terminal layout)
│   PUL-  ── GND               │
│   DIR+  ← D2   (direction)  │       Pull-up: 4.7kΩ from D28 to 5V
│   DIR-  ── GND               │
│   ENA+  ← D4   (enable) NEW │
│   ENA-  ── GND               │
│                              │
│ Status Terminal              │
│   ALM+  ──→ D28 (fault) NEW │
│   ALM-  ── GND               │
└──────────────────────────────┘
```

### PS2 Wireless Receiver

```
PS2 Receiver          Mega 2560
┌──────────┐
│ DAT  ────────→ D50 (MISO)
│ CMD  ←──────── D51 (MOSI)
│ ATT  ←──────── D53 (SS)
│ CLK  ←──────── D52 (SCK)
│ VCC  ←──────── 5V (or 3.3V per module spec)
│ GND  ────────── GND
└──────────┘
```

### Inter-Mega E-Stop Link

```
Animatronics Mega                    Drive Mega
┌─────────────────┐                 ┌─────────────────┐
│ D41 (OUT) ───────────────────────→│ E-Stop IN       │
│                 │                 │                 │
│ D40 (IN)  ←───────────────────────│ E-Stop OUT      │
│                 │                 │                 │
│ GND ─────────────────────────────── GND             │
└─────────────────┘                 └─────────────────┘

Both sides: INPUT_PULLUP on input pins.
Active level: LOW = e-stop asserted.
Idle (safe): HIGH.
```

### Tail Zone

```
MDD10A #3 (Tail Extension)
  PWM1  ← D6
  DIR1  ← D26
  M1A/M1B ── Tail linear actuator motor
  Feedback ──→ A3
  PWR ── 24V / GND

Tail Hydraulic Valves (direct relay/solenoid drive):
  D36 ── Tail Hyd UP valve (active HIGH)
  D37 ── Tail Hyd DOWN valve (active HIGH)

Tail End Dual Motor (via relay board):
  D38 ── Tail End Relay 1
  D39 ── Tail End Relay 2
```

### Relay Board (8-Channel)

```
Relay Board         Mega Pin    Function              Active
─────────────────────────────────────────────────────────────
CH1 ← ──────────── D30         Eye LEDs (12V)        HIGH
CH2 ← ──────────── D31         Tongue Pneumatic      HIGH
CH3 ← ──────────── D32         Tongue Liquid          HIGH
CH4 ← ──────────── D33         Spit Liquid            HIGH
CH5 ← ──────────── D34         Horn                   HIGH
CH6 ← ──────────── D35         Smoke Machine          HIGH
CH7 ← ──────────── D38         Tail End Motor 1       HIGH
CH8 ← ──────────── D39         Tail End Motor 2       HIGH
VCC ← ──────────── 5V
GND ← ──────────── GND
```

### Torso Hydraulic

```
D25 ──→ Torso hydraulic solenoid relay (active HIGH)
```

---

## Pin Budget Summary

| Category | Count | Pins |
|----------|-------|------|
| **Active digital outputs** | 22 | D1,D2,D3,D4,D6,D10,D11,D22–D26,D29–D39,D41,D44–D46,D51–D53 |
| **Active digital inputs** | 4 | D0,D27,D28,D40,D50 |
| **Active analog inputs** | 4 | A0–A3 |
| **Reserved (future)** | 4 | D16–D21 (Serial1/2, I2C) |
| **Free digital** | 19 | D5,D7,D8,D9,D12,D13,D14,D15,D42,D43,D47,D48,D49 |
| **Free analog** | 12 | A4–A15 |
| **Total free I/O** | **31** | Ample headroom for Zone 1 servos, Zone 5 body, Zone 7 misc |

---

## New Wiring Checklist (v2.1.0 Additions)

These four connections are new in v2.1.0 and must be made before powering up stepper motors.

- [ ] **D27 ← CL86T #1 ALM+** with 4.7 kΩ pull-up to 5V. ALM− to GND.
- [ ] **D28 ← CL86T #2 ALM+** with 4.7 kΩ pull-up to 5V. ALM− to GND.
- [ ] **D29 → CL86T #1 ENA+**. ENA− to GND. (NPN mode: HIGH = enabled)
- [ ] **D4 → CL86T #2 ENA+**. ENA− to GND. (NPN mode: HIGH = enabled)
- [ ] **Verify D41 → Drive Mega e-stop input** (existing wire, verify polarity)
- [ ] **Verify D40 ← Drive Mega e-stop output** (existing wire, verify polarity)

---

## Ground Rules

1. **All subsystems must share a common ground** — the Mega GND, MDD10A GND, CL86T GND, relay board GND, PS2 receiver GND, and power supply returns must all be connected together.
2. **Keep motor power wiring away from signal wiring** — especially the CL86T PUL/DIR/ENA and PS2 SPI lines. Twisted pair or shielded cable for signal runs longer than 30 cm.
3. **Feedback signal wires** (A0–A3) are sensitive to noise. Route away from stepper motor cables. Add a 100 nF ceramic cap from each analog input to GND at the Mega header for EMI filtering.
4. **CL86T ALM pull-up resistors** should be physically close to the Mega, not at the driver end, to minimize noise pickup on the long run.
