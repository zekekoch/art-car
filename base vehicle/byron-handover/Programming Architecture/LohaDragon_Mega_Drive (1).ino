/*
 * LohaDragon_Mega_Drive.ino
 * =========================
 * Arduino Mega 2560: PS2 → Sevcon Traction + Brake Actuator + Steering
 * 
 * Version:  2.0.0 (Mega Refactor)
 * Date:     2026-02-02
 * 
 * Key improvements over UNO version:
 *   - Timer1 ISR for jitter-free steering pulses
 *   - Debounced safety switch inputs
 *   - DAC I2C fault detection with ESTOP escalation
 *   - Comprehensive PS2 timeout handling
 *   - Centralized failsafe function
 *   - Actuator stall detection
 *   - Direct port manipulation for fast ISR execution
 * 
 * Hardware changes from UNO:
 *   - I2C moved to pins 20 (SDA) and 21 (SCL)
 *   - Steering STEP moved to pin 11 (Timer1 OC1A)
 */

#include <Wire.h>
#include <PS2X_lib.h>
#include <math.h>
#include "config.h"

// ============================================================================
// DEBOUNCED INPUT STRUCTURE
// ============================================================================
struct DebouncedInput {
  uint8_t pin;
  bool activeHigh;
  bool stable;
  bool rawPrev;
  uint32_t lastChangeMs;

  void begin(uint8_t p, bool ah) {
    pin = p;
    activeHigh = ah;
    rawPrev = digitalRead(pin);
    stable = activeHigh ? rawPrev : !rawPrev;
    lastChangeMs = millis();
  }

  bool update() {
    bool raw = digitalRead(pin);
    uint32_t now = millis();
    if (raw != rawPrev) {
      rawPrev = raw;
      lastChangeMs = now;
    }
    if ((now - lastChangeMs) >= SWITCH_DEBOUNCE_MS) {
      stable = activeHigh ? rawPrev : !rawPrev;
    }
    return stable;
  }
};

// ============================================================================
// GLOBAL STATE
// ============================================================================

// PS2 Controller
PS2X ps2x;
uint8_t ps2Error = 0;
uint32_t lastValidPS2 = 0;
bool ps2Timeout = false;

// Debounced safety inputs
DebouncedInput seatIn;
DebouncedInput brakeIn;

// DAC fault tracking
uint8_t dacFailCount = 0;

// Traction state
uint16_t dacCurrent = THROTTLE_NEUTRAL;
uint32_t lastRampMs = 0;
bool dirFwdActive = false;
bool dirRevActive = false;
bool brakePrev = false;
uint32_t ebrakeCooldownUntil = 0;
uint32_t dirCooldownUntil = 0;
uint32_t neutralLockStartMs = 0;
bool startGateSatisfied = false;
bool waitingNeutralLock = false;

// Actuator PID state
int calMin = CAL_MIN_DEFAULT;
int calMax = CAL_MAX_DEFAULT;
volatile int potRaw = 0;
float potFilt = 0;
int actTarget = 0;
bool holdMode = false;
uint32_t lastPS2ms = 0;
float pidIntegral = 0;
float pidLastErr = 0;
uint32_t lastPidMs = 0;

// Actuator stall detection
uint32_t stallCheckStart = 0;
float stallCheckPos = 0;
bool actuatorStalled = false;

// Steering state (shared with ISR - use volatile)
volatile int32_t steerPosSteps = 0;
volatile bool steerStepState = false;
volatile bool steerDirActive = false;
volatile uint16_t steerOCR1A = 0;        // Current timer compare value
volatile bool steerEnabled = false;       // ISR enable flag

// Steering control (main loop only)
bool steerDirCmd = false;
bool steerCenterMode = false;
double steerHzCurrent = 0.0;
uint32_t lastHzUpdateMs = 0;

// System fault state
bool systemFault = false;
uint8_t faultFlags = 0;
#define FAULT_DAC       0x01
#define FAULT_PS2       0x02
#define FAULT_STALL     0x04

// LED blink state
uint32_t blinkTimer = 0;
uint32_t fastBlinkTimer = 0;
bool blinkState = false;
bool fastBlinkState = false;

// Debug timing
uint32_t lastPrintMs = 0;

// ============================================================================
// TIMER1 ISR FOR STEERING
// ============================================================================
// Timer1 in CTC mode generates precise step pulses independent of main loop
// Pin 11 (PB5) is toggled directly via port manipulation for speed

ISR(TIMER1_COMPA_vect) {
  if (!steerEnabled || steerOCR1A == 0) {
    // Ensure step pin is low when disabled
    PORTB &= ~(1 << PB5);
    steerStepState = false;
    return;
  }
  
  // Toggle step pin
  if (steerStepState) {
    PORTB &= ~(1 << PB5);  // LOW - falling edge
    steerStepState = false;
    
    // Update position on falling edge
    if (steerDirActive) {
      steerPosSteps++;
    } else {
      steerPosSteps--;
    }
    
    // Update direction pin for next pulse
    if (steerDirActive) {
      PORTE |= (1 << PE4);   // Pin 2 HIGH
    } else {
      PORTE &= ~(1 << PE4);  // Pin 2 LOW
    }
  } else {
    PORTB |= (1 << PB5);   // HIGH - rising edge
    steerStepState = true;
  }
}

void setupSteeringTimer() {
  noInterrupts();
  
  // Configure pin 11 (PB5) as output via DDR
  DDRB |= (1 << PB5);
  PORTB &= ~(1 << PB5);
  
  // Configure pin 2 (PE4) as output for direction
  DDRE |= (1 << PE4);
  PORTE &= ~(1 << PE4);
  
  // Reset Timer1
  TCCR1A = 0;
  TCCR1B = 0;
  TCNT1 = 0;
  
  // CTC mode (WGM12), prescaler 8 (CS11)
  TCCR1B = (1 << WGM12) | (1 << CS11);
  
  // Initial compare value (will be updated by updateSteerTimerFrequency)
  OCR1A = 65535;  // Slowest rate initially
  
  // Enable compare match interrupt
  TIMSK1 = (1 << OCIE1A);
  
  steerEnabled = false;
  steerOCR1A = 0;
  
  interrupts();
}

void updateSteerTimerFrequency(uint32_t hz) {
  if (hz == 0) {
    // Disable stepping
    noInterrupts();
    steerEnabled = false;
    steerOCR1A = 0;
    PORTB &= ~(1 << PB5);  // Ensure step pin low
    steerStepState = false;
    interrupts();
    return;
  }
  
  // Clamp frequency
  if (hz < STEER_HZ_MIN) hz = STEER_HZ_MIN;
  if (hz > STEER_HZ_MAX) hz = STEER_HZ_MAX;
  
  // Calculate OCR1A for toggle mode (2 interrupts per cycle)
  // OCR1A = tick_rate / (hz * 2)
  uint32_t ocr = TIMER1_TICK_RATE / (hz * 2UL);
  if (ocr < 50) ocr = 50;           // Minimum for safety
  if (ocr > 65535) ocr = 65535;     // 16-bit max
  
  noInterrupts();
  OCR1A = (uint16_t)ocr;
  steerOCR1A = (uint16_t)ocr;
  steerEnabled = true;
  interrupts();
}

// ============================================================================
// DAC FUNCTIONS WITH FAULT DETECTION
// ============================================================================

bool mcp4725Write(uint16_t value) {
  // Clamp to valid range
  if (value < THROTTLE_MIN) value = THROTTLE_MIN;
  if (value > THROTTLE_MAX) value = THROTTLE_MAX;
  
  Wire.beginTransmission(MCP4725_I2C_ADDR);
  Wire.write(0x40);                    // Fast mode command
  Wire.write((uint8_t)(value >> 4));   // Upper 8 bits
  Wire.write((uint8_t)((value & 0x0F) << 4));  // Lower 4 bits
  uint8_t result = Wire.endTransmission();
  
  if (result == 0) {
    dacFailCount = 0;
    dacCurrent = value;
    return true;
  } else {
    if (dacFailCount < 255) dacFailCount++;
    return false;
  }
}

// ============================================================================
// RAMPING FUNCTIONS
// ============================================================================

uint16_t rampTowardWithCps(uint16_t target, uint16_t cps) {
  uint32_t now = millis();
  uint32_t dt = now - lastRampMs;
  if (dt == 0) return dacCurrent;
  lastRampMs = now;
  
  int32_t diff = (int32_t)target - (int32_t)dacCurrent;
  if (diff == 0) return dacCurrent;
  
  uint32_t step = ((uint32_t)cps * dt) / 1000UL;
  if (step == 0) step = 1;
  
  int32_t next;
  if (diff > 0) {
    next = (int32_t)dacCurrent + (int32_t)step;
    if (next > target) next = target;
  } else {
    next = (int32_t)dacCurrent - (int32_t)step;
    if (next < target) next = target;
  }
  return (uint16_t)next;
}

uint16_t rampToward(uint16_t target) {
  uint16_t cps = (target > dacCurrent) ? RAMP_UP_CPS : RAMP_DOWN_CPS;
  return rampTowardWithCps(target, cps);
}

// ============================================================================
// DIRECTION CONTROL
// ============================================================================

void setDirection(bool fwd, bool rev) {
  // Mutual exclusion
  if (fwd && rev) {
    fwd = false;
    rev = false;
  }
  
  digitalWrite(PIN_SEVCON_FWD, fwd ? HIGH : LOW);
  digitalWrite(PIN_SEVCON_REV, rev ? HIGH : LOW);
  dirFwdActive = fwd;
  dirRevActive = rev;
}

// ============================================================================
// ACTUATOR MOTOR CONTROL
// ============================================================================

void motorStop() {
  analogWrite(PIN_ACT_PWM, 0);
  digitalWrite(PIN_ACT_DIR, LOW);
  stallCheckStart = 0;
}

void motorDrive(int pwm, bool forward) {
  if (pwm < 0) pwm = 0;
  if (pwm > PWM_MAX) pwm = PWM_MAX;
  
  digitalWrite(PIN_ACT_DIR, forward ? HIGH : LOW);
  analogWrite(PIN_ACT_PWM, pwm);
}

// ============================================================================
// CENTRALIZED FAILSAFE
// ============================================================================

void applyFailsafe() {
  // Traction: neutral and direction off
  setDirection(false, false);
  mcp4725Write(THROTTLE_NEUTRAL);
  
  // Brake: full apply
  actTarget = BRAKE_APPLY_POS;
  holdMode = false;
  
  // Steering: stop
  updateSteerTimerFrequency(0);
  steerCenterMode = false;
  steerHzCurrent = 0;
  
  // Reset traction state
  startGateSatisfied = false;
}

// ============================================================================
// LED INDICATORS
// ============================================================================

void updateBlinkers(bool dirCooling, bool ebrakeActive, bool faultActive) {
  uint32_t now = millis();
  
  // Update blink timers
  if ((now - blinkTimer) >= BLINK_INTERVAL_MS) {
    blinkTimer = now;
    blinkState = !blinkState;
  }
  if ((now - fastBlinkTimer) >= FAST_BLINK_MS) {
    fastBlinkTimer = now;
    fastBlinkState = !fastBlinkState;
  }
  
  bool ledUp = dirFwdActive;
  bool ledDown = dirRevActive;
  bool ledRight = false;
  
  if (faultActive) {
    // All LEDs fast blink on fault
    ledUp = ledDown = ledRight = fastBlinkState;
  } else if (ebrakeActive) {
    ledDown = fastBlinkState;
    ledUp = false;
  } else if (dirCooling) {
    ledRight = blinkState;
  }
  
  digitalWrite(PIN_LED_UP, ledUp ? HIGH : LOW);
  digitalWrite(PIN_LED_DOWN, ledDown ? HIGH : LOW);
  digitalWrite(PIN_LED_RIGHT, ledRight ? HIGH : LOW);
}

// ============================================================================
// STEERING CURVE
// ============================================================================

float applySteerCurve(float normalized) {
  normalized = constrain(normalized, 0.0f, 1.0f);
  float shaped;
  
  if (STEER_CURVE_USE_CUBIC) {
    shaped = (1.0f - STEER_CURVE_BLEND) * normalized + 
             STEER_CURVE_BLEND * normalized * normalized * normalized;
  } else {
    shaped = powf(normalized, STEER_CURVE_GAMMA);
  }
  
  return shaped;
}

// ============================================================================
// SETUP
// ============================================================================

void setup() {
  // Serial debug
  #if DEBUG_ENABLED
  Serial.begin(DEBUG_BAUD);
  Serial.println(F("Loha Dragon Mega 2560 v2.0.0"));
  Serial.println(F("Initializing..."));
  #endif
  
  // I2C for DAC (Mega uses pins 20/21 automatically)
  Wire.begin();
  
  // Sevcon direction outputs
  pinMode(PIN_SEVCON_FWD, OUTPUT);
  pinMode(PIN_SEVCON_REV, OUTPUT);
  setDirection(false, false);
  
  // Safety inputs with pullups
  pinMode(PIN_SEAT_INPUT, INPUT_PULLUP);
  pinMode(PIN_BRAKE_INPUT, INPUT_PULLUP);
  
  // Initialize debounced inputs
  seatIn.begin(PIN_SEAT_INPUT, SEAT_ACTIVE_HIGH);
  brakeIn.begin(PIN_BRAKE_INPUT, BRAKE_ACTIVE_HIGH);
  
  // LED outputs
  pinMode(PIN_LED_UP, OUTPUT);
  pinMode(PIN_LED_RIGHT, OUTPUT);
  pinMode(PIN_LED_DOWN, OUTPUT);
  digitalWrite(PIN_LED_UP, LOW);
  digitalWrite(PIN_LED_RIGHT, LOW);
  digitalWrite(PIN_LED_DOWN, LOW);
  
  // Actuator outputs
  pinMode(PIN_ACT_PWM, OUTPUT);
  pinMode(PIN_ACT_DIR, OUTPUT);
  pinMode(PIN_ACT_POT, INPUT);
  motorStop();
  
  // Initialize steering Timer1 ISR
  setupSteeringTimer();
  
  // PS2 Controller
  delay(300);  // Allow controller to stabilize
  uint8_t pressures = true;
  uint8_t rumble = false;
  ps2Error = ps2x.config_gamepad(PIN_PS2_CLK, PIN_PS2_CMD, PIN_PS2_ATT, PIN_PS2_DAT, pressures, rumble);
  
  #if DEBUG_ENABLED
  Serial.print(F("PS2 config: "));
  Serial.println(ps2Error == 0 ? F("OK") : F("ERROR"));
  #endif
  
  // Initialize DAC to neutral
  lastRampMs = millis();
  mcp4725Write(THROTTLE_NEUTRAL);
  
  // Initialize actuator state
  potRaw = analogRead(PIN_ACT_POT);
  potFilt = potRaw;
  actTarget = potRaw;
  lastPidMs = millis();
  lastPS2ms = millis();
  lastValidPS2 = millis();
  
  // Initialize steering state
  steerHzCurrent = 0.0;
  lastHzUpdateMs = millis();
  
  // Ready indication
  digitalWrite(PIN_LED_UP, HIGH);
  delay(80);
  digitalWrite(PIN_LED_UP, LOW);
  digitalWrite(PIN_LED_RIGHT, HIGH);
  delay(80);
  digitalWrite(PIN_LED_RIGHT, LOW);
  digitalWrite(PIN_LED_DOWN, HIGH);
  delay(80);
  digitalWrite(PIN_LED_DOWN, LOW);
  
  #if DEBUG_ENABLED
  Serial.println(F("System ready"));
  Serial.println(F("I2C: pins 20(SDA), 21(SCL)"));
  Serial.println(F("Steering: pin 11(STEP), pin 2(DIR)"));
  #endif
}

// ============================================================================
// MAIN LOOP
// ============================================================================

void loop() {
  uint32_t now = millis();
  
  // ---- Read PS2 Controller ----
  ps2x.read_gamepad(false, 0);
  
  // ---- Update Debounced Safety Inputs ----
  bool seatOK = seatIn.update();
  bool brakeNow = brakeIn.update();
  bool brakeOK = !brakeNow;
  
  // ---- PS2 Activity Detection ----
  int ly = ps2x.Analog(PSS_LY);
  int rx = ps2x.Analog(PSS_RX);
  uint16_t buttons = ps2x.ButtonDataByte();
  
  // Any non-neutral input proves controller is alive
  if (ly != 127 || rx != 127 || buttons != 0) {
    lastValidPS2 = now;
  }
  ps2Timeout = (now - lastValidPS2 > PS2_ACTIVITY_TIMEOUT_MS);
  
  // ---- Check System Faults ----
  faultFlags = 0;
  if (dacFailCount >= DAC_I2C_FAIL_LIMIT) faultFlags |= FAULT_DAC;
  if (ps2Timeout) faultFlags |= FAULT_PS2;
  if (actuatorStalled) faultFlags |= FAULT_STALL;
  
  systemFault = (faultFlags != 0);
  
  // ---- Handle Fault State ----
  if (systemFault) {
    applyFailsafe();
    updateBlinkers(false, false, true);
    
    #if DEBUG_ENABLED
    if ((now - lastPrintMs) > 500) {
      lastPrintMs = now;
      Serial.print(F("FAULT: "));
      if (faultFlags & FAULT_DAC) Serial.print(F("DAC "));
      if (faultFlags & FAULT_PS2) Serial.print(F("PS2 "));
      if (faultFlags & FAULT_STALL) Serial.print(F("STALL "));
      Serial.println();
    }
    #endif
    
    // Still run actuator to apply brake
    runActuatorPID(now, brakeNow, false);
    
    delay(2);
    return;
  }
  
  // ---- Traction Control ----
  runTractionControl(now, seatOK, brakeOK, brakeNow);
  
  // ---- Actuator Control ----
  bool allowTraction = (dacCurrent > THROTTLE_NEUTRAL) && (dirFwdActive || dirRevActive);
  runActuatorPID(now, brakeNow, allowTraction);
  
  // ---- Steering Control ----
  runSteeringControl(now, seatOK);
  
  // ---- LED Update ----
  bool dirCooling = (now < dirCooldownUntil);
  bool ebrakeCooling = (now < ebrakeCooldownUntil);
  updateBlinkers(dirCooling, brakeNow || ebrakeCooling, false);
  
  // ---- Debug Output ----
  #if DEBUG_ENABLED
  if ((now - lastPrintMs) > DEBUG_PRINT_INTERVAL_MS) {
    lastPrintMs = now;
    printDebugStatus();
  }
  #endif
  
  delay(2);
}

// ============================================================================
// TRACTION CONTROL SUBSYSTEM
// ============================================================================

void runTractionControl(uint32_t now, bool seatOK, bool brakeOK, bool brakeNow) {
  // Emergency brake detection
  if (brakeNow && !brakePrev) {
    setDirection(false, false);
    ebrakeCooldownUntil = now + EBRAKE_HOLD_MS;
  }
  brakePrev = brakeNow;
  
  // Read stick
  int stick = ps2x.Analog(TRACTION_STICK);
  int centered = 127 - stick;
  if (INVERT_FORWARD) centered = -centered;
  
  // D-pad direction override
  bool dFwd = ps2x.Button(PSB_PAD_UP) || ps2x.Button(PSB_PAD_RIGHT);
  bool dRev = ps2x.Button(PSB_PAD_DOWN) || ps2x.Button(PSB_PAD_LEFT);
  
  // Apply deadband
  int mag = abs(centered);
  if (mag < TRACTION_DEADBAND) mag = 0;
  else mag -= TRACTION_DEADBAND;
  
  int maxIn = 127 - TRACTION_DEADBAND;
  if (mag > maxIn) mag = maxIn;
  
  // Determine intent
  bool wantFwd = dFwd || (centered > 0 && mag > 0);
  bool wantRev = dRev || (centered < 0 && mag > 0);
  bool motionRequest = (wantFwd || wantRev) && mag > 0;
  
  // Start gate management
  static uint32_t gateStartTime = 0;
  bool gateConditions = seatOK && brakeOK && (abs(centered) < TRACTION_DEADBAND);
  
  if (!startGateSatisfied) {
    if (gateConditions) {
      if (gateStartTime == 0) gateStartTime = now;
      if ((now - gateStartTime) >= GATE_NEUTRAL_MS) {
        startGateSatisfied = true;
      }
    } else {
      gateStartTime = 0;
    }
  }
  
  // Reset gate if safety conditions lost
  if (!seatOK || !brakeOK) {
    startGateSatisfied = false;
  }
  
  // Timing states
  bool ebrakeCooling = (now < ebrakeCooldownUntil);
  bool dirCooling = (now < dirCooldownUntil);
  
  // Calculate target throttle
  uint16_t tractionTarget = THROTTLE_NEUTRAL;
  if (motionRequest && seatOK && brakeOK && startGateSatisfied && !ebrakeCooling) {
    tractionTarget = THROTTLE_MIN + ((uint32_t)mag * (THROTTLE_MAX - THROTTLE_MIN)) / maxIn;
  }
  
  // Direction change handling
  bool dirChangeRequested = (wantFwd != dirFwdActive) || (wantRev != dirRevActive);
  
  if (dirChangeRequested && !dirCooling) {
    // Ramp to neutral before direction change
    uint16_t next = rampToward(THROTTLE_NEUTRAL);
    mcp4725Write(next);
    setDirection(false, false);
    
    if (next == THROTTLE_NEUTRAL) {
      dirCooldownUntil = now + DIR_TOGGLE_COOLDOWN_MS;
      waitingNeutralLock = true;
      neutralLockStartMs = 0;
    }
  } else {
    // Normal operation
    bool baseAllow = (tractionTarget > THROTTLE_NEUTRAL) && seatOK && brakeOK &&
                     startGateSatisfied && !ebrakeCooling && !dirCooling;
    
    if (baseAllow) {
      // Neutral lock check before enabling direction
      if (!waitingNeutralLock && (dirFwdActive || dirRevActive)) {
        // Already moving, continue
      } else {
        if (abs(centered) < TRACTION_DEADBAND) {
          if (neutralLockStartMs == 0) neutralLockStartMs = now;
          if ((now - neutralLockStartMs) >= NEUTRAL_LOCK_MS) {
            waitingNeutralLock = false;
          } else {
            baseAllow = false;
          }
        } else {
          neutralLockStartMs = 0;
          baseAllow = false;
        }
      }
    }
    
    // Set direction
    setDirection(baseAllow && wantFwd, baseAllow && wantRev);
    
    // Apply throttle with appropriate ramping
    uint16_t next;
    if (brakeNow) {
      next = rampTowardWithCps(THROTTLE_NEUTRAL, EBRAKE_DECEL_CPS);
    } else {
      next = rampToward(tractionTarget);
    }
    mcp4725Write(next);
  }
}

// ============================================================================
// ACTUATOR PID SUBSYSTEM
// ============================================================================

void runActuatorPID(uint32_t now, bool brakeNow, bool allowTraction) {
  bool ebrakeCooling = (now < ebrakeCooldownUntil);
  
  // Button handling (only when not in fault)
  if (!systemFault) {
    // Hold mode toggle
    if (ps2x.NewButtonState() && ps2x.ButtonPressed(PSB_SELECT)) {
      holdMode = !holdMode;
      if (holdMode) actTarget = (int)potFilt;
    }
    
    // Calibration (START + L1/R1 held for 1 second)
    static uint32_t holdL = 0, holdR = 0;
    bool startBtn = ps2x.Button(PSB_START);
    bool l1 = ps2x.Button(PSB_L1);
    bool r1 = ps2x.Button(PSB_R1);
    
    if (startBtn && l1) {
      if (holdL == 0) holdL = now;
      if ((now - holdL) > 1000) {
        calMin = (int)potFilt;
        holdL = 0;
        #if DEBUG_ENABLED
        Serial.print(F("Cal MIN: ")); Serial.println(calMin);
        #endif
      }
    } else {
      holdL = 0;
    }
    
    if (startBtn && r1) {
      if (holdR == 0) holdR = now;
      if ((now - holdR) > 1000) {
        calMax = (int)potFilt;
        holdR = 0;
        #if DEBUG_ENABLED
        Serial.print(F("Cal MAX: ")); Serial.println(calMax);
        #endif
      }
    } else {
      holdR = 0;
    }
    
    // Direct position buttons
    if (ps2x.Button(PSB_SQUARE)) {
      holdMode = false;
      actTarget = calMin;
    }
    if (ps2x.Button(PSB_CIRCLE)) {
      holdMode = false;
      actTarget = calMax;
    }
  }
  
  // Determine target position
  if (brakeNow || ebrakeCooling || systemFault) {
    // Priority: apply brake
    actTarget = BRAKE_APPLY_POS;
    holdMode = false;
  } else if (allowTraction) {
    // Release brake for traction
    actTarget = BRAKE_RELEASE_POS;
    holdMode = false;
  } else if (!holdMode) {
    // Manual R2 control
    uint8_t r2 = ps2x.Analog(PSAB_R2);
    int32_t span = (int32_t)calMax - (int32_t)calMin;
    actTarget = calMin + (int32_t)((span * r2) / 255L);
    lastPS2ms = now;
  }
  
  // PS2 actuator timeout -> hold mode
  if ((now - lastPS2ms) > PS2_ACTUATOR_TIMEOUT_MS) {
    holdMode = true;
    actTarget = (int)potFilt;
  }
  
  // Ensure calibration values are ordered
  if (calMax < calMin) {
    int tmp = calMax;
    calMax = calMin;
    calMin = tmp;
  }
  
  // Clamp target
  if (actTarget < calMin) actTarget = calMin;
  if (actTarget > calMax) actTarget = calMax;
  
  // Read and filter position
  potRaw = analogRead(PIN_ACT_POT);
  potFilt = potFilt + (float)(potRaw - potFilt) / (float)POT_SMOOTHING;
  
  // PID control
  float err = (float)actTarget - potFilt;
  
  if (fabs(err) <= POS_DEADBAND) {
    // At target - stop and decay integral
    pidIntegral *= 0.9f;
    motorStop();
  } else {
    // Calculate PID
    float dt = (float)(now - lastPidMs) / 1000.0f;
    if (dt <= 0) dt = 0.001f;
    lastPidMs = now;
    
    pidIntegral += err * dt;
    float deriv = (err - pidLastErr) / dt;
    pidLastErr = err;
    
    float output = PID_KP * err + PID_KI * pidIntegral + PID_KD * deriv;
    
    bool forward = (output > 0);
    int pwm = (int)fabs(output);
    
    if (pwm > PWM_MAX) pwm = PWM_MAX;
    if (pwm > 0 && pwm < PWM_MIN_EFFECTIVE) pwm = PWM_MIN_EFFECTIVE;
    
    // Stall detection
    if (pwm > 100) {
      if (stallCheckStart == 0) {
        stallCheckStart = now;
        stallCheckPos = potFilt;
      } else if ((now - stallCheckStart) > STALL_TIMEOUT_MS) {
        if (fabs(potFilt - stallCheckPos) < STALL_MIN_MOVEMENT) {
          actuatorStalled = true;
          motorStop();
          #if DEBUG_ENABLED
          Serial.println(F("ACTUATOR STALL DETECTED"));
          #endif
          return;
        }
      }
    } else {
      stallCheckStart = 0;
    }
    
    if (!actuatorStalled) {
      motorDrive(pwm, forward);
    }
  }
}

// ============================================================================
// STEERING CONTROL SUBSYSTEM
// ============================================================================

void runSteeringControl(uint32_t now, bool seatOK) {
  // Read right stick X
  int rxRaw = ps2x.Analog(PSS_RX);
  int rxCentered = rxRaw - 127;
  int sign = (rxCentered >= 0) ? +1 : -1;
  
  // Apply deadband
  int rxMag = abs(rxCentered);
  if (rxMag < STEER_DEADBAND) rxMag = 0;
  else rxMag -= STEER_DEADBAND;
  
  int rxMax = 127 - STEER_DEADBAND;
  if (rxMag > rxMax) rxMag = rxMax;
  
  // Button handling
  if (ps2x.NewButtonState()) {
    if (ps2x.ButtonPressed(PSB_L2)) {
      // Zero position at current location
      noInterrupts();
      steerPosSteps = 0;
      interrupts();
      steerCenterMode = false;
      #if DEBUG_ENABLED
      Serial.println(F("Steering zeroed"));
      #endif
    }
    if (ps2x.ButtonPressed(PSB_R3)) {
      // Engage auto-center
      steerCenterMode = true;
      #if DEBUG_ENABLED
      Serial.println(F("Auto-center engaged"));
      #endif
    }
  }
  
  // Cancel auto-center on manual input
  if (rxMag > 0) {
    steerCenterMode = false;
  }
  
  // Determine commanded frequency and direction
  uint32_t cmdHz = 0;
  bool ebrakeCooling = (now < ebrakeCooldownUntil);
  
  if (ebrakeCooling) {
    steerCenterMode = false;
  }
  
  // Read current position (atomic)
  noInterrupts();
  int32_t currentPos = steerPosSteps;
  interrupts();
  
  if (steerCenterMode) {
    // Auto-center mode
    int32_t errSteps = -currentPos;
    
    if (abs(errSteps) <= STEER_CENTER_BAND) {
      // At center
      steerCenterMode = false;
      cmdHz = 0;
    } else {
      steerDirCmd = (errSteps > 0);
      
      // Linear speed based on distance
      uint32_t hz = STEER_HZ_MIN + 
        ((uint32_t)min(abs(errSteps), (int32_t)STEER_LIMIT_STEPS) * 
         (STEER_HZ_MAX - STEER_HZ_MIN)) / STEER_LIMIT_STEPS;
      
      if (hz > STEER_HZ_MAX) hz = STEER_HZ_MAX;
      cmdHz = hz;
    }
  } else if (rxMag > 0 && seatOK && !ebrakeCooling) {
    // Manual control
    float normalized = (float)rxMag / (float)rxMax;
    float shaped = applySteerCurve(normalized);
    
    uint32_t hz = (uint32_t)(STEER_HZ_MIN + shaped * (STEER_HZ_MAX - STEER_HZ_MIN) + 0.5f);
    if (hz < STEER_HZ_MIN) hz = STEER_HZ_MIN;
    if (hz > STEER_HZ_MAX) hz = STEER_HZ_MAX;
    
    cmdHz = hz;
    steerDirCmd = (sign > 0);
  } else {
    cmdHz = 0;
  }
  
  // Enforce soft limits
  if ((steerDirCmd && currentPos >= STEER_LIMIT_STEPS) ||
      (!steerDirCmd && currentPos <= -STEER_LIMIT_STEPS)) {
    cmdHz = 0;
  }
  
  // Slew-limit the frequency with jerk control
  uint32_t dtMs = now - lastHzUpdateMs;
  if (dtMs > 0) {
    lastHzUpdateMs = now;
    double dt = dtMs / 1000.0;
    
    // Handle direction reversal (must decel to zero first)
    if (steerDirCmd != steerDirActive && steerHzCurrent > 0.1) {
      double maxDelta = STEER_RAMP_DOWN_HZPS * dt;
      steerHzCurrent -= maxDelta;
      if (steerHzCurrent < 0) steerHzCurrent = 0;
      
      if (steerHzCurrent <= 0.1) {
        steerHzCurrent = 0;
        // Now safe to change direction
        noInterrupts();
        steerDirActive = steerDirCmd;
        interrupts();
      }
    } else {
      // Normal acceleration/deceleration
      if (cmdHz > steerHzCurrent) {
        double maxDelta = STEER_RAMP_UP_HZPS * dt;
        steerHzCurrent += maxDelta;
        if (steerHzCurrent > cmdHz) steerHzCurrent = cmdHz;
      } else {
        double maxDelta = STEER_RAMP_DOWN_HZPS * dt;
        if (steerHzCurrent > cmdHz + maxDelta) {
          steerHzCurrent -= maxDelta;
        } else {
          steerHzCurrent = cmdHz;
        }
      }
      
      // Update direction when moving
      if (steerHzCurrent > 0.1) {
        noInterrupts();
        steerDirActive = steerDirCmd;
        interrupts();
      }
    }
  }
  
  // Apply to Timer1
  uint32_t outHz = (uint32_t)(steerHzCurrent + 0.5);
  if (outHz > 0 && outHz < STEER_HZ_MIN) outHz = STEER_HZ_MIN;
  
  updateSteerTimerFrequency(outHz);
}

// ============================================================================
// DEBUG OUTPUT
// ============================================================================

#if DEBUG_ENABLED
void printDebugStatus() {
  // Read current steering position atomically
  noInterrupts();
  int32_t pos = steerPosSteps;
  interrupts();
  
  Serial.print(F("T:"));
  Serial.print(dacCurrent);
  Serial.print(F(" D:"));
  Serial.print(dirFwdActive ? 'F' : (dirRevActive ? 'R' : 'N'));
  Serial.print(F(" A:"));
  Serial.print((int)potFilt);
  Serial.print(F("->"));
  Serial.print(actTarget);
  Serial.print(F(" S:"));
  Serial.print(pos);
  Serial.print(F("@"));
  Serial.print((uint32_t)steerHzCurrent);
  Serial.print(F("Hz"));
  Serial.print(F(" seat:"));
  Serial.print(seatIn.stable ? '1' : '0');
  Serial.print(F(" brk:"));
  Serial.print(brakeIn.stable ? '1' : '0');
  Serial.print(F(" dac:"));
  Serial.print(dacFailCount);
  Serial.print(F(" ps2:"));
  Serial.println(ps2Timeout ? 'T' : 'O');
}
#endif
