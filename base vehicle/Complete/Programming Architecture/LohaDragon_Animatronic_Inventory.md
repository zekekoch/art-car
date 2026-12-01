# Loha Dragon Animatronic System
## Component Inventory & Architecture Synthesis

**Source:** Logical Diagram Pages 1, 1_1 (Movement), 1_2 (Positioning), 1_3 (Presence/Effects)  
**Target Platform:** Arduino Mega 2560 + PS2 Wireless Controller #2  
**Date:** 2026-02-02

---

## 1. SYSTEM OVERVIEW

The Loha Dragon system consists of six body zones with integrated control across movement, positioning, and visual effects:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         LOHA DRAGON CONTROL HIERARCHY                       │
├─────────────────────────────────────────────────────────────────────────────┤
│  A. CONTROL INPUTS                                                          │
│     ├── 1. Touchscreen (Toughbook)                                          │
│     ├── 2. PS2 Behave ──────────────► ANIMATRONICS (this program)           │
│     └── 3. PS2 Drive ───────────────► DRIVE SYSTEM (existing program)       │
├─────────────────────────────────────────────────────────────────────────────┤
│  B. COMPUTE                                                                 │
│     ├── 1. Toughbook (master/GUI)                                           │
│     ├── 2. Condition Monitor & Failsafe                                     │
│     ├── 3. Animatronics Arduino Mega 2560 ◄── THIS CONTROLLER               │
│     └── 4. Drive Arduino Mega 2560                                          │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. BODY ZONE INVENTORY

### Zone 1: HEAD

| ID | Component | Actuator Type | Driver | Feedback | Status |
|----|-----------|---------------|--------|----------|--------|
| 1.1 | Eyes (4) | Servo | TBD | Position | Planned |
| 1.2 | Eye brows (2) | Servo | TBD | Position | Planned |
| 1.3 | Nose (2) | Servo | TBD | Position | Planned |
| 1.4 | Mouth (6?) | Servo | TBD | Position | Planned |
| 1.5 | Ears (4) | Servo | TBD | Position | Planned |
| 1.6 | Tongue (2) | Linear Actuator | TBD | Position | Planned |
| 1.7 | Head to Neck (3) | HD Servo | TBD | Position | Planned |

**Head Lighting/Effects:**
| ID | Component | Type | Control |
|----|-----------|------|---------|
| 1.1 | Eyes (2) | 12V LED | Relay |
| 1.2 | Tongue extend | Pneumatic actuator | Relay |
| 1.3 | Tongue liquid | Liquid actuator | Relay |
| 1.4 | Spit liquid | Liquid actuator | Relay |
| 1.5 | Whisker LED fiber | TBD | TBD |

---

### Zone 2: TORSO AND NECK

| ID | Component | Actuator Type | Driver | Feedback | Status |
|----|-----------|---------------|--------|----------|--------|
| 2.1 | Neck A (Front Vertical) | PA-04-HS Linear Actuator | MDD10A | Hall Effect | Active |
| 2.2 | Neck B (Mid Vertical) | PA-04-HS Linear Actuator | MDD10A | Hall Effect | Active |
| 2.3 | Neck C (Rear Vertical) | PA-HD1? Heavy Duty Actuator | CL86T | Hall Effect | Active |
| 2.4 | Neck D (Front Horizontal) | 34HS31-6004D-E1000 Stepper | CL86T | Built-in Encoder | Active |
| 2.5 | Neck E (Front Horizontal) | 34HS31-6004D-E1000 Stepper | H-Bridge | Built-in Encoder | Active |
| 2.6 | Torso Hydraulic | Hydraulic Switch | Digital | Position | Active |

**Torso/Neck Lighting:**
| ID | Component | Type | Control |
|----|-----------|------|---------|
| 2.1 | Spine fiber LED String | TBD | TBD |
| 2.2 | Top outline LED String | WS2811 | SP608E |
| 2.3 | Bottom outline left | WS2811 | SP608E |
| 2.4 | Bottom outline right | WS2811 | SP608E |

---

### Zone 3: FRONT (STEER/BRAKE) - *Handled by Drive Controller*

| ID | Component | Actuator Type | Driver | Feedback | Status |
|----|-----------|---------------|--------|----------|--------|
| 3.1 | Brake Actuator | PA-14P Linear Actuator | MDD10A | Potentiometer | Active (Drive) |
| 3.2 | Steering | 17HS24-2104S Stepper | CL86T | Open Loop | Active (Drive) |

**Front Lighting:**
| ID | Component | Type | Control |
|----|-----------|------|---------|
| 3.1 | Forward visibility | 12V | Relay |
| 3.2 | "Laser" ground effects | 5V | Remote |
| 3.3 | Smoke machine | — | Relay |

---

### Zone 4: BACK (DRIVE) - *Handled by Drive Controller*

| ID | Component | Actuator Type | Driver | Feedback | Status |
|----|-----------|---------------|--------|----------|--------|
| 4.1 | Drive Motor | DC Motor | Sevcon Gen4 | — | Active (Drive) |
| 4.2 | DAC Throttle | MCP4725 I2C DAC | Digital I2C | — | Active (Drive) |

**Back Lighting:**
| ID | Component | Type | Control |
|----|-----------|------|---------|
| 4.1 | Rear visibility | 12V | Relay |
| 4.2 | "Laser" ground effects | 5V | Remote |

---

### Zone 5: BODY

| ID | Component | Actuator Type | Driver | Feedback | Status |
|----|-----------|---------------|--------|----------|--------|
| 5.1 | Vertical Hydraulic | Hydraulic Switch | Digital | Position | TBD |
| 5.2 | Horizontal | TBD | TBD | TBD | TBD |
| 5.3 | Extension | TBD | TBD | TBD | TBD |
| 5.4 | Vertical Motor | TBD | TBD | TBD | TBD |
| 5.5 | Horizontal Motor | TBD | TBD | TBD | TBD |

**Body Lighting:**
| ID | Component | Type | Control |
|----|-----------|------|---------|
| 5.1 | Ground/downlight LED (2) | WS2815 | SP608E |
| 5.2 | Chandelier flame | 12V | Pot |
| 5.3 | Above roof LED string | WS2811 | SP608E |
| 5.4 | Up/Ceiling Projector | 5V | Remote |

---

### Zone 6: TAIL

| ID | Component | Actuator Type | Driver | Feedback | Status |
|----|-----------|---------------|--------|----------|--------|
| 6.1 | Tail Hydraulic | Hydraulic Switch | Digital | Position | Active |
| 6.2 | Tail Extension | Linear Actuator | MDD10A | Potentiometer | Active (Drive) |
| 6.3 | Tail End | Duel Motor | Digital | Relay 1, 2 | Active |

**Tail Lighting:**
| ID | Component | Type | Control |
|----|-----------|------|---------|
| 6.1 | Tail fiber LED Point | TBD | TBD |
| 6.2 | Top outline LED String | WS2811 | SP608E |
| 6.3 | Bottom outline left | WS2811 | SP608E |
| 6.4 | Bottom outline right | WS2811 | SP608E |

---

### Zone 7: MISCELLANEOUS

| ID | Component | Type | Control |
|----|-----------|------|---------|
| 7.1 | Generator start/stop | — | Relay |
| 7.2 | Stereo amps on/off | — | Relay |
| 7.3 | Train air horn | TBD | Relay |

---

## 3. MAJOR COMPONENT SPECIFICATIONS

### Linear Actuators

#### PA-04-HS (Heavy Duty - Neck Vertical)
| Parameter | 12VDC | 24VDC |
|-----------|-------|-------|
| Load Capacity | 100-1350 lbs | 100-1350 lbs |
| No Load Current | 4.0A | 2.0A |
| Full Load Current | 12.0A | 6.0A |
| Speed (No Load) | 0.31-2.80 in/s | 0.24-2.16 in/s |
| Stroke | 1" to 40" | 1" to 40" |
| Duty Cycle | 20% (4 min on, 16 min off) |
| Feedback | Hall Effect / Limit Switch |
| Protection | IP66 |

#### PA-14P (Light Duty - Brake/Small Motions)
| Parameter | 12VDC | 24VDC |
|-----------|-------|-------|
| Load Capacity | 35-150 lbs | 35-150 lbs |
| No Load Current | 1.0A | 0.5A |
| Full Load Current | 5.0A | 2.5A |
| Speed (No Load) | 0.37-2.00 in/s | 0.28-1.38 in/s |
| Stroke | 1" to 40" | 1" to 40" |
| Duty Cycle | 25% (5 min on, 15 min off) |
| Feedback | 10kΩ Potentiometer |
| Protection | IP54 |

---

### Stepper Motors & Drivers

#### 34HS31-6004D-E1000 (NEMA 34 - Neck Horizontal)
| Parameter | Value |
|-----------|-------|
| Step Angle | 1.8° |
| Current | 6.0A/phase |
| Encoder | 1000 PPR built-in |
| Application | Heavy horizontal rotation |
| Driver | CL86T (Closed-loop) |

#### 17HS24-2104S (NEMA 17 - Steering)
| Parameter | Value |
|-----------|-------|
| Step Angle | 1.8° |
| Current | 2.1A/phase |
| Torque | ~5000 gf·cm @ 24V |
| Application | Steering control |
| Driver | CL86T or DM332T |

#### CL86T Closed-Loop Driver
| Parameter | Min | Typical | Max |
|-----------|-----|---------|-----|
| Input Voltage | 24V | 48V | 80V |
| Output Current | 0 | — | 8.2A |
| Pulse Frequency | 0 | — | 200 kHz |
| Microstep | 800 | 1600 | 51200 steps/rev |
| Features | Closed-loop, no tuning, auto-current |

#### DM332T Open-Loop Driver
| Parameter | Min | Typical | Max |
|-----------|-----|---------|-----|
| Input Voltage | 10V | 24V | 30V |
| Output Current | 1.0A | — | 3.2A |
| Pulse Frequency | 0 | — | 60 kHz |
| Microstep | 400 | 1600 | 12800 steps/rev |

---

### DC Motor Drivers

#### MDD10A Dual Channel 10A
| Parameter | Value |
|-----------|-------|
| Channels | 2 |
| Voltage | 5-30VDC |
| Current (per channel) | 10A continuous, 30A peak |
| Control Mode | PWM + DIR or Sign-Magnitude |
| Logic Level | 3.3V-5V compatible |
| Features | Test buttons, direction LEDs |

---

### LED Controllers

#### SP608E (8-Channel WS2811/WS2815)
| Parameter | Value |
|-----------|-------|
| Channels | 8 |
| LED Types | WS2811, WS2815, SK6812 |
| Control | Remote, Bluetooth, 4 triggers |
| Application | Outline LEDs, ground lights |

---

## 4. ANIMATRONICS CONTROLLER ARCHITECTURE

### Arduino Mega 2560 Pin Allocation

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    ARDUINO MEGA 2560 - ANIMATRONICS                         │
├─────────────────────────────────────────────────────────────────────────────┤
│  PS2 CONTROLLER #2 (Wireless Receiver)                                      │
│  ├── CLK:  Pin 52                                                           │
│  ├── CMD:  Pin 51                                                           │
│  ├── ATT:  Pin 53                                                           │
│  └── DAT:  Pin 50                                                           │
├─────────────────────────────────────────────────────────────────────────────┤
│  NECK ACTUATORS (MDD10A x2)                                                 │
│  ├── Neck A (Front V): PWM=44, DIR=22, FB=A0                                │
│  ├── Neck B (Mid V):   PWM=45, DIR=23, FB=A1                                │
│  └── Neck C (Rear V):  PWM=46, DIR=24, FB=A2                                │
├─────────────────────────────────────────────────────────────────────────────┤
│  NECK STEPPERS (CL86T x2)                                                   │
│  ├── Neck D (Front H): STEP=11, DIR=10 (Timer1)                             │
│  └── Neck E (Front H): STEP=3, DIR=2 (Timer3)                               │
├─────────────────────────────────────────────────────────────────────────────┤
│  HEAD SERVOS (PWM)                                                          │
│  ├── Eyes L/R:    Pin 4, 5                                                  │
│  ├── Eye Brows:   Pin 6, 7                                                  │
│  ├── Ears:        Pin 8, 9                                                  │
│  └── Mouth:       Pin 12, 13                                                │
├─────────────────────────────────────────────────────────────────────────────┤
│  RELAY OUTPUTS (Digital)                                                    │
│  ├── Eye LEDs:         Pin 30                                               │
│  ├── Tongue Pneumatic: Pin 31                                               │
│  ├── Tongue Liquid:    Pin 32                                               │
│  ├── Spit Liquid:      Pin 33                                               │
│  ├── Horn:             Pin 34                                               │
│  └── Smoke Machine:    Pin 35                                               │
├─────────────────────────────────────────────────────────────────────────────┤
│  ANALOG INPUTS (Position Feedback)                                          │
│  ├── Neck A Position: A0                                                    │
│  ├── Neck B Position: A1                                                    │
│  ├── Neck C Position: A2                                                    │
│  └── Spare:           A3-A15                                                │
├─────────────────────────────────────────────────────────────────────────────┤
│  I2C BUS (Pin 20=SDA, 21=SCL)                                               │
│  └── Reserved for expansion                                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│  SERIAL PORTS                                                               │
│  ├── Serial0: USB Debug (115200 baud)                                       │
│  ├── Serial1: Future - Toughbook comm (TX1=18, RX1=19)                      │
│  └── Serial2: Future - SP608E triggers (TX2=16, RX2=17)                     │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

### System Block Diagram

```
                         ┌──────────────────────┐
                         │   PS2 CONTROLLER #2  │
                         │   (Animatronics)     │
                         └──────────┬───────────┘
                                    │
                                    ▼
┌───────────────────────────────────────────────────────────────────────────┐
│                        ARDUINO MEGA 2560 #2                               │
│                        (Animatronics Controller)                          │
├───────────────┬───────────────┬───────────────┬───────────────────────────┤
│   Timer1 ISR  │   Timer3 ISR  │   Timer5 PWM  │     Digital I/O           │
│   Neck D Step │   Neck E Step │   Neck A/B/C  │     Relays, Servos        │
└───────┬───────┴───────┬───────┴───────┬───────┴───────────┬───────────────┘
        │               │               │                   │
        ▼               ▼               ▼                   ▼
┌───────────────┐ ┌───────────────┐ ┌───────────────┐ ┌───────────────────┐
│    CL86T #1   │ │    CL86T #2   │ │  MDD10A x2    │ │    Relay Board    │
│  Neck D Step  │ │  Neck E Step  │ │  Neck V Act   │ │    Effects/LED    │
└───────┬───────┘ └───────┬───────┘ └───────┬───────┘ └─────────┬─────────┘
        │               │               │                       │
        ▼               ▼               ▼                       ▼
┌───────────────┐ ┌───────────────┐ ┌───────────────┐ ┌───────────────────┐
│ 34HS31-6004D  │ │ 34HS31-6004D  │ │   PA-04-HS    │ │   12V Lights      │
│ NEMA 34       │ │ NEMA 34       │ │   x3          │ │   Pneumatics      │
│ (Horizontal)  │ │ (Horizontal)  │ │   (Vertical)  │ │   Liquids         │
└───────────────┘ └───────────────┘ └───────────────┘ └───────────────────┘
```

---

## 5. PS2 CONTROLLER MAPPING (ANIMATRONICS)

| Control | Function | Type |
|---------|----------|------|
| **Left Stick X** | Neck Horizontal (Yaw) | Analog ±127 |
| **Left Stick Y** | Neck Vertical Front (Pitch) | Analog ±127 |
| **Right Stick X** | Head Pan (Eyes track) | Analog ±127 |
| **Right Stick Y** | Head Tilt | Analog ±127 |
| **L1** | Mouth Open | Hold |
| **L2** | Tongue Extend | Hold |
| **R1** | Eye LEDs On | Hold |
| **R2** | Spit Effect | Hold |
| **D-Pad Up** | Ears Up | Momentary |
| **D-Pad Down** | Ears Down | Momentary |
| **D-Pad Left** | Look Left Preset | Momentary |
| **D-Pad Right** | Look Right Preset | Momentary |
| **Triangle** | Neck Up Preset | Momentary |
| **Circle** | Neck Down Preset | Momentary |
| **Square** | Roar Sequence | Toggle |
| **Cross** | Return to Center | Momentary |
| **SELECT** | Mode: Manual/Sequence | Toggle |
| **START** | E-Stop / Reset | Momentary |
| **L3** | Smoke Effect | Toggle |
| **R3** | Horn | Momentary |

---

## 6. POWER REQUIREMENTS

| Subsystem | Voltage | Peak Current | Notes |
|-----------|---------|--------------|-------|
| PA-04 Actuators (x3) | 24VDC | 18A total | 6A each at full load |
| CL86T Drivers (x2) | 48VDC | 16A total | 8A each |
| MDD10A Logic | 5VDC | 0.5A | From Mega |
| Servos (x~20) | 5V/6V | 10A total | External BEC required |
| Relays | 5VDC | 1A | From Mega or separate |
| Arduino Mega | 5VDC | 0.5A | USB or 7-12V barrel |
| LED Strings | 5V/12V | 5A | Separate supply |
| **TOTAL (48V rail)** | 48VDC | ~20A | 1000W |
| **TOTAL (24V rail)** | 24VDC | ~25A | 600W |
| **TOTAL (5V rail)** | 5VDC | ~15A | 75W |

---

## 7. COMMUNICATION ARCHITECTURE

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           FUTURE EXPANSION                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────┐    Serial1    ┌──────────────┐                            │
│  │  Toughbook   │◄────────────►│  Mega #2     │                            │
│  │  (Master)    │              │ Animatronics │                            │
│  └──────┬───────┘              └──────────────┘                            │
│         │                                                                   │
│         │ Serial                                                            │
│         ▼                                                                   │
│  ┌──────────────┐                                                           │
│  │  Mega #1     │    (Already exists - Drive System)                        │
│  │  Drive       │                                                           │
│  └──────────────┘                                                           │
│                                                                             │
│  Emergency Shutdown Signal: Directly wired between both Megas               │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 8. NEXT STEPS

1. **Hardware Setup**
   - [ ] Wire PS2 receiver to Mega #2 (pins 50-53)
   - [ ] Connect MDD10A drivers to neck actuators
   - [ ] Configure CL86T drivers for NEMA 34 steppers
   - [ ] Install relay board for effects

2. **Software Development**
   - [ ] Create config.h with pin definitions
   - [ ] Port PS2 polling from Drive code
   - [ ] Implement neck actuator PID control
   - [ ] Implement stepper ISR for horizontal motion
   - [ ] Add sequence/preset system

3. **Integration Testing**
   - [ ] Test individual actuators
   - [ ] Verify PS2 mapping
   - [ ] Tune PID parameters
   - [ ] Validate safety interlocks

---

## Document Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-02-02 | Claude | Initial synthesis from logical diagrams |
