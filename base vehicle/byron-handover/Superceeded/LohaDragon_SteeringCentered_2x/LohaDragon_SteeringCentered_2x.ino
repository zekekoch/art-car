/*
 * LohaDragon_Mega_Drive.ino
 * =========================
 * Arduino Mega 2560: PS2 -> Sevcon Traction + Brake Actuator + Steering
 * 
 * v2.4.14: read-only traction diagnostics, including bench inhibit reason.
 * v2.4.12: combined steering + brake bench mode; traction locked out.
 * v2.4.11: mutually exclusive brake/steering bench modes and always-on actuator diagnostics.
 * v2.4.10: first-occurrence actuator-feedback fault capture diagnostics.
 * v2.4.15: historical manual FS1 switch (replaced by D4 relay in v2.4.26+).
 * v2.4.34: Persistent direction-session lock removed; physical FS1 and fresh Triangle sequencing retained; SELECT unused.
 * v2.4.9: prior steering-only FS1 bypass removed in v2.4.15.
 * v2.4.8: steering-permission diagnostics; disconnected FS1 still inhibits.
 * v2.4.7: calibrated actuator endpoints and inverted DIR1 output.
 * v2.4.6: idle actuator motor stop; deliberate R2 trigger; stall diagnostics;
 *         calibrated-range guard; preserve PS2 input monitor and PsxNewLib.
 * Version:  2.4.34 (direction unlock)
 * Date:     2026-10-20
 *
 * V2.4.1: Brake and deadman both inhibit traction immediately; fresh neutral
 *         dwell is required before any restart.
 * V2.4 Changes (button assignments + safety):
 *   - L1 applies actuator brake; R1 is a hold-to-drive software deadman.
 *   - L2 steering zero and R2 analog actuator control are preserved.
 *   - Calibration chords moved from START+L1/R1 to START+SQUARE/CIRCLE.
 *   - PS2 mappings are defined centrally in config.h.
 *   - R1 release immediately commands DAC neutral and removes direction.
 *     This is NOT a substitute for an independently wired Sevcon FS1.
 *
 * V2.3 Changes (PS2X -> PsxNewLib):
 *   - PS2X replaced by PsxNewLib's PsxControllerHwSpi (Mega hardware SPI on the
 *     ICSP header, ATT on pin 53). Requires the DigitalIO library (install the
 *     master version from GitHub, not the Library Manager release).
 *   - Link validity is now: read() succeeded AND analog sticks valid AND the
 *     controller reports a DualShock/DualShock2 protocol. PsxNewLib's read()
 *     returns true for digital-mode replies, which carry no stick data and
 *     would otherwise leave stale stick values in use.
 *   - Stick/R2 values are copied once per loop and forced to neutral whenever
 *     the link is invalid.
 *   - Re-initialisation after link loss blocks for ~1-2 s inside PsxNewLib, so
 *     the vehicle is placed in a safe state (traction neutral, direction off,
 *     steering stopped, actuator motor stopped) BEFORE each attempt.
 *   - Analog mode is locked on (ANALOG button disabled on the controller).
 *   - R2 pressure falls back to the digital R2 button if the controller has no
 *     pressure data (non-DualShock-2).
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
 * V2.2 Changes (Safety State-Machine Revision):
 *   - Explicit traction transition handling and direction interlocks
 *   - PS2 read validity checked from read_gamepad() return value
 *   - Brake input on Arduino pin 7 disabled until Sevcon integration is wired
 *   - Actuator feedback faults stop the actuator and inhibit traction
 *   - Steering position counted on STEP rising edges; hard ISR soft-limit guard
 *   - PS2 uses ICSP header (MISO/MOSI/SCK) + pin 53 for ATT
 *   - Sevcon uses pins 4-6; pin 7 reserved for future brake integration
 *   - MDD10A grouped on pins 8-9
 *   - CL86T grouped on pins 10-11 (both on PORTB)
 *   - All connectors now use adjacent pins
 * 
 * Connector Reference:
 *   J1: PS2 Receiver    - ICSP header (MISO/MOSI/SCK/VCC/GND) + Pin 53 (ATT)
 *   J2: Sevcon Gen4     - Pins D5(FWD), D6(REV), D4(FS1); D7 reserved
 *   J3: MCP4725 DAC     - Pins 20,21,5V,GND (I2C)
 *   J4: MDD10A Driver   - Pins GND,8,9
 *   J5: PA-14P Feedback - Pins A0,5V,GND
 *   J6: CL86T Stepper   - Pins GND,10,11
 *   J7: Status LEDs     - Pins A1,A2,A3,GND
 *
 * PS2: right X steering; left Y forward/reverse; L1 brake; R1 hold-to-drive;
 *      L2 steering zero; R2 manual actuator; R3 auto-center.
 *      START+SQUARE / START+CIRCLE hold 1 s: calibration MIN/MAX.
 */

#include <Wire.h>
#include <DigitalIO.h>
#include <PsxControllerHwSpi.h>
#include <math.h>
#include "LohaDriveConfig.h"  // matched 2x steering / center confirmation + invertible physical direction config

// v2.4.34: ONE active operator-output path; no mutually competing bench modes.
#if !COMBINED_BENCH_MODE || STEERING_BENCH_MODE || BRAKE_BENCH_MODE
#error "Unified drive requires combined brake/steering servicing, with other exclusive modes disabled"
#endif
#if !INTEGRATED_RELAY_BENCH_TEST || TRIANGLE_DAC_TEST_MODE || RELAY_DIRECTION_BENCH_TEST
#error "Set INTEGRATED_RELAY_BENCH_TEST=1 and TRIANGLE_DAC_TEST_MODE=0 and RELAY_DIRECTION_BENCH_TEST=0 in LohaDriveConfig.h"
#endif
#if DRIVE_THROTTLE_DIAGNOSTIC_ONLY != 0 && DRIVE_THROTTLE_DIAGNOSTIC_ONLY != 1
#error "DRIVE_THROTTLE_DIAGNOSTIC_ONLY must be 0 or 1"
#endif
#if DRIVE_THROTTLE_DIAGNOSTIC_ONLY != 0
#error "v2.4.34 unified operator output requires DRIVE_THROTTLE_DIAGNOSTIC_ONLY=0"
#endif
#if DRIVE_THROTTLE_MODE != 0 && DRIVE_THROTTLE_MODE != 1
#error "DRIVE_THROTTLE_MODE must be 0 (fixed) or 1 (ramp)"
#endif
#if DRIVE_LOW_DAC_COUNTS <= THROTTLE_NEUTRAL || DRIVE_LOW_DAC_COUNTS > DRIVE_MAX_DAC_COUNTS || DRIVE_MAX_DAC_COUNTS > 4095
#error "DRIVE_LOW_DAC_COUNTS must be > THROTTLE_NEUTRAL and <= DRIVE_MAX_DAC_COUNTS <= 4095"
#endif
// Brake input integration is intentionally disabled until the Sevcon brake
// signal is configured and physically wired. Set to 1 only after validating
// voltage levels, active polarity, and fail-safe electrical behavior.
#ifndef BRAKE_INPUT_ENABLED
#define BRAKE_INPUT_ENABLED 0
#endif

// PS2 re-initialisation timing. Normally defined in LohaDriveConfig.h; these fallbacks
// keep the sketch compiling if an older LohaDriveConfig.h (without them) is in use.
#ifndef PS2_REINIT_DELAY_MS
#define PS2_REINIT_DELAY_MS   250    // link must be invalid this long before re-init
#endif
#ifndef PS2_RETRY_INTERVAL_MS
#define PS2_RETRY_INTERVAL_MS 1000   // minimum time between re-init attempts
#endif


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
// Hardware SPI on the Mega: MISO=50, MOSI=51, SCK=52, ATT=PIN_PS2_ATT (53).
PsxControllerHwSpi<PIN_PS2_ATT> psx;
bool ps2InitOK = false;               // result of the last init sequence (debug only)
bool ps2FrameValid = false;           // THE link-validity flag used everywhere
bool ps2Timeout = true;
bool ps2InvalidTracking = false;
uint32_t ps2InvalidSinceMs = 0;
uint32_t lastPS2RetryMs = 0;
// Per-loop snapshot of controller inputs. Forced neutral when the link is invalid.
uint8_t ps2LY = 128;                  // left stick Y  (traction)
uint8_t ps2RX = 128;                  // right stick X (steering)
uint8_t ps2R2 = 0;                    // R2 pressure 0-255 (actuator manual control)
bool ps2BrakeHeld = false;             // L1, sampled only from a valid PS2 frame
bool ps2DeadmanHeld = false;           // R1, sampled only from a valid PS2 frame

// Debounced safety inputs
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
uint32_t startGateStartMs = 0;
bool waitingNeutralLock = false;

// Actuator PID state
int calMin = CAL_MIN_DEFAULT;
int calMax = CAL_MAX_DEFAULT;
volatile int potRaw = 0;
float potFilt = 0;
int actTarget = 0;
bool holdMode = true;                 // idle: no PID, no unrequested movement
bool manualR2WasActive = false;
bool actMotorCommanded = false;
int actLastPWM = 0;
bool actLastDir = false;
const char* actuatorCommandSource = "IDLE";
// Brake positions are electrical ADC targets: apply=898 (extension), release=976.
// State is descriptive; all motor outputs remain subject to fault interlocks.
enum BrakeState : uint8_t { BRAKE_RELEASED, BRAKE_APPLYING, BRAKE_HOLDING, BRAKE_RELEASING };
BrakeState brakeState = BRAKE_RELEASED;
const char* brakeStateName() {
  switch (brakeState) {
    case BRAKE_RELEASED: return "RELEASED";
    case BRAKE_APPLYING: return "APPLYING";
    case BRAKE_HOLDING: return "HOLDING";
    case BRAKE_RELEASING: return "RELEASING";
  }
  return "UNKNOWN";
}
uint32_t lastPS2ms = 0;
float pidIntegral = 0;
float pidLastErr = 0;
uint32_t lastPidMs = 0;

// Actuator stall detection
uint32_t stallCheckStart = 0;
float stallCheckPos = 0;
bool actuatorStalled = false;
bool actuatorFeedbackFault = false;
uint8_t potInvalidSamples = 0;

// Steering state (shared with ISR - use volatile)
volatile int32_t steerPosSteps = 0;
volatile bool steerStepState = false;
volatile bool steerDirActive = false;
volatile uint16_t steerOCR1A = 0;        // Current timer compare value
volatile bool steerEnabled = false;       // ISR enable flag
volatile bool steerCenterConfirmed = false; // must set real physical midpoint with L2 after each boot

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
#define FAULT_ACTUATOR  0x08

// LED blink state
uint32_t blinkTimer = 0;
uint32_t fastBlinkTimer = 0;
bool blinkState = false;
bool fastBlinkState = false;

// Debug timing
uint32_t lastPrintMs = 0;

// Explicit declarations keep the sketch valid with both Arduino preprocessing
// and ordinary C++ syntax-checking toolchains.
void runTractionControl(uint32_t now, bool controllerInputsAvailable, bool brakeOK, bool brakeNow);
void runActuatorPID(uint32_t now, bool brakeNow, bool allowTraction);
void runSteeringControl(uint32_t now, bool controllerInputsAvailable);
void motorStop();
#if DEBUG_ENABLED && TRACTION_DIAGNOSTICS_ENABLED
void printTractionDiagnostics(uint32_t now, bool controllerInputsAvailable, bool brakeNow);
#endif
#if DEBUG_ENABLED
void printDebugStatus();
#endif

// Driver DIR output polarity is independent of logical position counting.
// Positive logical steps remain PS2-right after applying STEER_DIR_INVERTED.
static inline void setSteerPhysicalDir(bool logicalPositive) {
  const bool pinHigh = logicalPositive ^ (STEER_DIR_INVERTED != 0);
  if (pinHigh) STEER_PORT |= (1 << STEER_DIR_BIT);
  else         STEER_PORT &= ~(1 << STEER_DIR_BIT);
}

// ============================================================================
// TIMER1 ISR FOR STEERING
// ============================================================================
// Timer1 in CTC mode generates precise step pulses independent of main loop
// Pin 11 (PB5) = STEP, Pin 10 (PB4) = DIR - both on PORTB for efficiency

ISR(TIMER1_COMPA_vect) {
  // Always finish an already-started pulse. The CL86T registers a step on the
  // rising edge, so position accounting happens only when STEP rises below.
  if (steerStepState) {
    STEER_PORT &= ~(1 << STEER_STEP_BIT);  // falling edge completes pulse
    steerStepState = false;
    return;
  }

  if (!steerEnabled || steerOCR1A == 0 ||
      (STEER_REQUIRE_CENTER_CONFIRMATION && !steerCenterConfirmed)) {
    STEER_PORT &= ~(1 << STEER_STEP_BIT);
    steerStepState = false;
    return;
  }

  // Hard software limit: do not issue a rising STEP edge beyond the limit.
  if ((steerDirActive && steerPosSteps >= STEER_LIMIT_STEPS) ||
      (!steerDirActive && steerPosSteps <= -STEER_LIMIT_STEPS)) {
    steerEnabled = false;
    steerOCR1A = 0;
    STEER_PORT &= ~(1 << STEER_STEP_BIT);
    steerStepState = false;
    return;
  }

  // Set DIR before the next rising edge. The control loop only changes
  // steerDirActive after ramping frequency to zero, leaving setup time.
  setSteerPhysicalDir(steerDirActive);

  STEER_PORT |= (1 << STEER_STEP_BIT);   // rising edge: driver accepts step
  steerStepState = true;
  if (steerDirActive) steerPosSteps++;
  else                steerPosSteps--;
}

void setupSteeringTimer() {
  noInterrupts();
  
  // Configure Pin 11 (PB5) as output for STEP
  STEER_DDR |= (1 << STEER_STEP_BIT);
  STEER_PORT &= ~(1 << STEER_STEP_BIT);
  
  // Configure Pin 10 (PB4) as output for DIR
  STEER_DDR |= (1 << STEER_DIR_BIT);
  STEER_PORT &= ~(1 << STEER_DIR_BIT);
  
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
    // Do not force STEP low here: if a pulse is high, the ISR will complete
    // its falling edge on the next compare event. Position was counted at rise.
    interrupts();
    return;
  }
  
  // Clamp frequency
  if (hz < STEER_HZ_MIN) hz = STEER_HZ_MIN;
  if (hz > STEER_HZ_MAX) hz = STEER_HZ_MAX;
  
  // Timer1 emits TWO interrupts per STEP pulse (rising/falling); at 12000 Hz
  // this requires 24000 ISR calls/s. Verify pulse timing and driver alarms.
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

// Forward declaration: DAC failure must disable Sevcon direction lines.
void setDirection(bool fwd, bool rev, const char *reason = "UNSPECIFIED");
void setFs1Relay(bool closed);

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
    // DAC output may remain at its previous value. Independently inhibit
    // traction through the Sevcon direction inputs immediately.
    setDirection(false, false);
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

// R1 requests FS1 using a third isolated, normally-open relay (SunFounder CH3).
// GPIO HIGH de-energizes active-LOW module. This is NOT a safety-rated deadman.
static bool fs1RelayCommanded = false;
#if DEBUG_ENABLED
// Logs software output transitions only. GPIO readback and relay contact states
// must be checked separately. Logs are emitted only on state changes.
void logRelayChange(const __FlashStringHelper *who, uint8_t pin, bool on, uint8_t level) {
  Serial.print(F("RELAY_CHANGE t=")); Serial.print(millis());
  Serial.print(F(" output=")); Serial.print(who);
  Serial.print(F(" pin=D")); Serial.print(pin);
  Serial.print(F(" on=")); Serial.print(on);
  Serial.print(F(" gpio=")); Serial.println(level);
}
#endif
void setFs1Relay(bool closed) {
  if (fs1RelayCommanded == closed) return;
  const uint8_t fs1Level = closed ? (FS1_RELAY_ACTIVE_LOW ? LOW : HIGH)
                                  : (FS1_RELAY_ACTIVE_LOW ? HIGH : LOW);
  digitalWrite(PIN_SEVCON_FS1, fs1Level);
  fs1RelayCommanded = closed;
#if DEBUG_ENABLED
  logRelayChange(F("FS1"), PIN_SEVCON_FS1, closed, (uint8_t)digitalRead(PIN_SEVCON_FS1));
#endif
}

void setDirection(bool fwd, bool rev, const char *reason) {
  // v2.4.33 GPIO audit correction, retained:
  // Open FS1 ONLY when direction is ACTUALLY changing. Previously every
  // setDirection(false,false) call opened FS1, even with direction already
  // neutral. Repeated no-op calls from faults/other service paths could
  // revoke a valid FS1 authorization without a direction transition.
  if (fwd != dirFwdActive || rev != dirRevActive) setFs1Relay(false);
  // Mutual exclusion
  if (fwd && rev) {
    fwd = false;
    rev = false;
  }
  
  // Relay input polarity is module-specific. LOW trigger is typical, NOT guaranteed.
  // Avoid rewriting energized relays on every loop (no off/on chatter).
  if (fwd == dirFwdActive && rev == dirRevActive) return;
  // Deactivate both before any change: prevents transient dual closure.
  const uint8_t inactive = DIR_RELAY_ACTIVE_LOW ? HIGH : LOW;
  const uint8_t active = DIR_RELAY_ACTIVE_LOW ? LOW : HIGH;
  digitalWrite(PIN_SEVCON_FWD, inactive);
  digitalWrite(PIN_SEVCON_REV, inactive);
  if (fwd) digitalWrite(PIN_SEVCON_FWD, active);
  if (rev) digitalWrite(PIN_SEVCON_REV, active);
  const bool oldFwd = dirFwdActive;
  const bool oldRev = dirRevActive;
  dirFwdActive = fwd;
  dirRevActive = rev;
#if DEBUG_ENABLED
  if (oldFwd != fwd || oldRev != rev) {
    Serial.print(F("DIR_CAUSE t=")); Serial.print(millis());
    Serial.print(F(" reason=")); Serial.println(reason);
  }
  if (oldFwd != fwd) logRelayChange(F("FWD"), PIN_SEVCON_FWD, fwd, (uint8_t)digitalRead(PIN_SEVCON_FWD));
  if (oldRev != rev) logRelayChange(F("REV"), PIN_SEVCON_REV, rev, (uint8_t)digitalRead(PIN_SEVCON_REV));
#endif
}

// v2.4.19: Throttle-only bench commissioning. Both traction direction relay
// contacts MUST remain OPEN; FS1 must remain physically OPEN. This mode
// deliberately cannot generate powered traction. Left stick selects a request
// direction, R1 gives permission, Triangle applies demand. Fixed or variable
// behavior is selected in LohaDriveConfig.h.
void runTriangleDacTest(uint32_t now, bool brakeNow) {
#if TRIANGLE_DAC_TEST_MODE
  // Legacy SELECT-arm description (DOCUMENTATION ONLY):
  // Earlier builds toggled a software armed latch on SELECT press, provided
  // R1 and Triangle were released and LY was centered. SELECT is now unused.
  // This legacy DAC-only diagnostic mode is not selected in the drive profile.
  // R1, direction, Triangle and L1 remain the applicable runtime gates.
  const bool armed = true;
  static bool triangleEngaged = false;
  static uint32_t lastStep = 0;
  static uint32_t lastPrint = 0;
  setDirection(false, false);
  const int centered = 127 - (int)ps2LY;
  const bool stickNeutral = abs(centered) <= TRACTION_DEADBAND;
  const bool triangle = btn(PSB_TRIANGLE);
  const bool healthy = ps2FrameValid && !systemFault && dacFailCount == 0 && !brakeNow;
  const bool permission = healthy && armed && ps2DeadmanHeld && !stickNeutral;
  if (!permission || !triangle) triangleEngaged = false;
  // A Triangle press which precedes R1 or direction NEVER causes demand.
  if (permission && btnJust(PSB_TRIANGLE)) triangleEngaged = true;
  const bool demand = permission && triangleEngaged && triangle;

  uint16_t target = THROTTLE_NEUTRAL;
  if (demand) {
#if TRIANGLE_THROTTLE_MODE == 0
    target = TRIANGLE_LOW_DAC_COUNTS;
#elif TRIANGLE_THROTTLE_MODE == 1
    target = TRIANGLE_VARIABLE_DAC_COUNTS;
#else
#error "Invalid TRIANGLE_THROTTLE_MODE"
#endif
  }
  if (target > TRIANGLE_DAC_HARD_CAP) target = TRIANGLE_DAC_HARD_CAP;
  if (target < THROTTLE_NEUTRAL) target = THROTTLE_NEUTRAL;
  if (!demand) {
    mcp4725Write(THROTTLE_NEUTRAL);
  } else {
#if TRIANGLE_THROTTLE_MODE == 0
    mcp4725Write(target);
#else
    uint32_t dt = lastStep ? (now - lastStep) : 0;
    if (dt > 100) dt = 100;
    uint32_t step = ((uint32_t)TRIANGLE_VARIABLE_RAMP_CPS * dt) / 1000UL;
    if (step == 0) step = 1;
    uint32_t next = (uint32_t)dacCurrent + step;
    if (next > target) next = target;
    mcp4725Write((uint16_t)next);
#endif
  }
  lastStep = now;
#if DEBUG_ENABLED
  if ((uint32_t)(now - lastPrint) >= 350UL) {
    lastPrint = now;
    Serial.print(F("TRIANGLE_DAC_TEST: mode=")); Serial.print(TRIANGLE_THROTTLE_MODE == 0 ? F("LOW") : F("VARIABLE"));
    Serial.print(F(" LY=")); Serial.print(ps2LY);
    Serial.print(F(" R1=")); Serial.print(ps2DeadmanHeld ? 1 : 0);
    Serial.print(F(" Triangle=")); Serial.print(triangle ? 1 : 0);
    Serial.print(F(" armed=")); Serial.print(armed ? 1 : 0);
    Serial.print(F(" demand=")); Serial.print(demand ? 1 : 0);
    Serial.print(F(" testOnly=")); Serial.print(DRIVE_THROTTLE_DIAGNOSTIC_ONLY);
    Serial.print(F(" DACcount=")); Serial.print(dacCurrent);
    Serial.print(F(" FWD=0 REV=0 FS1=GPIO_D4_OPEN"));
    Serial.print(F(" fault=0x")); Serial.println(faultFlags, HEX);
  }
#endif
#else
  (void)now; (void)brakeNow;
#endif
}

// v2.4.32 unified control: Direction -> R1 (FS1) -> Triangle.
// SELECT ARM FEATURE REMOVED FROM RUNTIME. Historical behavior documented:
// SELECT remains UNBOUND (historical arming design is documented only).
// Forward OR Reverse may be selected first. To remove the opposite-direction
// lock, operator must return to neutral, RELEASE R1, RELEASE Triangle, and
// HOLD L1 brake for the configured reset interval. All output relays are then
// open; no direction change happens with FS1 active. This is an operator
// reset, NOT proof that the motor/vehicle is stationary: independent stop
// IMPORTANT: No verified speed feedback is currently available. Never reverse a moving vehicle.
// The selection lock was removed, but no software signal here proves zero motor speed.
void runUnifiedDrive(uint32_t now, bool brakeNow) {
  static bool triangleWasReleased = false;
  static uint32_t directionStableFrom = 0;
  static uint32_t lastRampMs = 0;
  static uint32_t lastReport = 0;
  const bool triangle = btn(PSB_TRIANGLE);
#if DEBUG_ENABLED
  static bool priorFrameValid = false;
  static bool priorBrake = false;
  static bool priorFault = false;
  if (ps2FrameValid != priorFrameValid || brakeNow != priorBrake || systemFault != priorFault) {
    Serial.print(F("DRIVE_GATE_CHANGE t=")); Serial.print(now);
    Serial.print(F(" link=")); Serial.print(ps2FrameValid);
    Serial.print(F(" brake=")); Serial.print(brakeNow);
    Serial.print(F(" fault=")); Serial.println(systemFault);
    priorFrameValid = ps2FrameValid;
    priorBrake = brakeNow;
    priorFault = systemFault;
  }
#endif
  const bool healthy = ps2FrameValid && !systemFault && !brakeNow && dacFailCount == 0;
  const int offset = 127 - (int)ps2LY;
  const int8_t requested = abs(offset) <= TRACTION_DEADBAND ? 0 : (offset > 0 ? 1 : -1);
  // v2.4.34: SELECT and persistent direction latch are absent from runtime.
  // Direction selection is independent of the previous selection. The existing
  // setDirection() function opens FS1 and both relay coils before changing
  // the active direction. A fresh Triangle release AFTER FS1 is still required.
  // IMPORTANT: no speed sensor interlock is available. Never reverse under motion.
  bool armed = true;
  const bool directionOK = armed && healthy && requested != 0;
  const bool opposite = false; // compatibility for the diagnostic record only
  if (!directionOK || !armed) {
    // DAC neutral before direction removal, FS1 open before direction removal.
    setFs1Relay(false);
    mcp4725Write(THROTTLE_NEUTRAL);
    setDirection(false,false, "UNIFIED_INHIBIT_OR_DAC_FAIL");
    directionStableFrom = 0;
    triangleWasReleased = false;
  } else {
    // Ensure analog demand neutral and FS1 de-energized when selecting direction.
    const bool differentDir = (requested == 1 && !dirFwdActive) ||
                              (requested == -1 && !dirRevActive);
    if (differentDir) {
      setFs1Relay(false);
      if (!mcp4725Write(THROTTLE_NEUTRAL)) { armed=false; setDirection(false,false, "UNIFIED_INHIBIT_OR_DAC_FAIL"); }
      else { setDirection(requested == 1, requested == -1, "UNIFIED_DIRECTION_SELECTED"); directionStableFrom = now; }
      triangleWasReleased = false;
    }
  }

  const bool settled = directionOK && armed && directionStableFrom != 0 &&
         (uint32_t)(now-directionStableFrom) >= DRIVE_FS1_DIRECTION_STABLE_MS;
  // A held Triangle preceding R1 must not initiate drive automatically.
  // Require a release after R1 is held with the direction already stable.
  if (!ps2DeadmanHeld || !settled || !healthy) triangleWasReleased = false;
  else if (!triangle) triangleWasReleased = true;

  const bool fs1Request = armed && healthy && settled && ps2DeadmanHeld &&
                          dirFwdActive != dirRevActive;
  // R1 opens FS1 immediately on release; L1 and link loss also force open.
  setFs1Relay(fs1Request);
  const bool demand = fs1Request && triangle && triangleWasReleased;
  uint16_t command = THROTTLE_NEUTRAL;
  if (demand) {
#if DRIVE_THROTTLE_MODE == 0
    command = DRIVE_LOW_DAC_COUNTS;
#else
    uint32_t dt = lastRampMs ? now-lastRampMs : 0;
    if (dt>100) dt=100;
    uint32_t step = ((uint32_t)DRIVE_RAMP_COUNTS_PER_SECOND*dt)/1000UL;
    if (step == 0 && dt>0) step=1;
    uint32_t next = (uint32_t)dacCurrent + step;
    command = (uint16_t)(next > DRIVE_MAX_DAC_COUNTS ? DRIVE_MAX_DAC_COUNTS : next);
#endif
  }
  lastRampMs = now;
  // No other routine may energize relay outputs in the active combined profile.
  // Failure to communicate with DAC opens FS1 and both directions.
  if (!mcp4725Write(command)) {
    setFs1Relay(false); setDirection(false,false, "UNIFIED_INHIBIT_OR_DAC_FAIL"); armed=false;
  }
#if DEBUG_ENABLED
  if ((uint32_t)(now-lastReport) >= DRIVE_DIAG_INTERVAL_MS) {
    lastReport=now;
    Serial.print(F("UNIFIED_DRIVE_2434_DIRECTION_UNLOCK: armed=")); Serial.print(armed);
    Serial.print(F(" R1=")); Serial.print(ps2DeadmanHeld);
    Serial.print(F(" LY=")); Serial.print(ps2LY);
    Serial.print(F(" Triangle=")); Serial.print(triangle);
    Serial.print(F(" requested=")); Serial.print(requested);
    Serial.print(F(" selectedDir=")); Serial.print(dirFwdActive ? 1 : (dirRevActive ? -1 : 0));
    Serial.print(F(" legacyLockRemoved=1"));
    Serial.print(F(" oppositeBlocked=")); Serial.print(opposite);
    Serial.print(F(" directionOK=")); Serial.print(directionOK);
    const char *dirReason = !ps2FrameValid ? "PS2_LOST" :
        systemFault ? "SYSTEM_FAULT" : brakeNow ? "BRAKE_ACTIVE" :
        dacFailCount ? "DAC_WRITE_FAULT" : requested == 0 ? "JOYSTICK_NEUTRAL" :
        !directionOK ? "NOT_ELIGIBLE" : "ACCEPTED";
    Serial.print(F(" dirReason=")); Serial.print(dirReason);
    Serial.print(F(" selectIgnored=1"));
    Serial.print(F(" settled=")); Serial.print(settled);
    Serial.print(F(" FS1cmd=")); Serial.print(fs1RelayCommanded);
    Serial.print(F(" demand=")); Serial.print(demand);
    Serial.print(F(" FWD=")); Serial.print(dirFwdActive);
    Serial.print(F(" REV=")); Serial.print(dirRevActive);
    Serial.print(F(" FWD_D")); Serial.print(PIN_SEVCON_FWD); Serial.print('='); Serial.print(digitalRead(PIN_SEVCON_FWD));
    Serial.print(F(" REV_D")); Serial.print(PIN_SEVCON_REV); Serial.print('='); Serial.print(digitalRead(PIN_SEVCON_REV));
    Serial.print(F(" FS1_D")); Serial.print(PIN_SEVCON_FS1); Serial.print('='); Serial.print(digitalRead(PIN_SEVCON_FS1));
    Serial.print(F(" DACcount=")); Serial.print(dacCurrent);
    Serial.print(F(" fault=0x")); Serial.println(faultFlags,HEX);
  }
#endif
}

// ============================================================================
// ACTUATOR MOTOR CONTROL
// ============================================================================

void motorStop() {
  actLastPWM = 0;
  actMotorCommanded = false;
  analogWrite(PIN_ACT_PWM, 0);
  digitalWrite(PIN_ACT_DIR, LOW);
  stallCheckStart = 0;
}

void motorDrive(int pwm, bool forward) {
  if (pwm < 0) pwm = 0;
  if (pwm > PWM_MAX) pwm = PWM_MAX;
  
  actLastPWM = pwm;
  // `forward` is the sign of PID output (positive = increasing ADC).
  // Observed physical mapping: L1 previously drove M1A/retraction when
  // error was negative. Invert only the electrical DIR1 signal, not PID error.
  bool dirHigh = forward ^ (ACT_DIR_INVERTED != 0);
  actLastDir = dirHigh;    // diagnostics report ACTUAL D8 logic level
  actMotorCommanded = pwm > 0;
  digitalWrite(PIN_ACT_DIR, dirHigh ? HIGH : LOW);
  analogWrite(PIN_ACT_PWM, pwm);
}

// Sample actuator feedback before fault evaluation so a newly detected sensor
// fault inhibits traction and steering in the same main-loop iteration. Rail
// detection catches near-0/near-1023 faults; a floating disconnected wire can
// still read mid-scale, so hardware biasing/diagnostics are needed to guarantee
// open-wire detection.
void updateActuatorFeedback() {
  potRaw = analogRead(PIN_ACT_POT);
#if DEBUG_ENABLED
  // Diagnostic telemetry only. Never clear the latched feedback fault here.
  static uint32_t lastPotDebugMs = 0;
  if (millis() - lastPotDebugMs >= 1000UL) {
    lastPotDebugMs = millis();
    Serial.print(F("ACTUATOR A0 raw: "));
    Serial.print(potRaw);
    Serial.print(F("  fault: "));
    Serial.println(actuatorFeedbackFault ? F("YES") : F("NO"));
  }
#endif
  if (potRaw <= 2 || potRaw >= 1021) {
    if (potInvalidSamples < 255) potInvalidSamples++;
    if (potInvalidSamples >= 3 && !actuatorFeedbackFault) {
      // Capture the *transition* to a latched fault while the offending raw
      // sample and pre-inhibit motor command are still available. Do not
      // auto-clear, restart, or bypass the existing motor safety logic.
#if DEBUG_ENABLED
      Serial.println(F("ACTUATOR FEEDBACK FAULT LATCHED"));
      Serial.print(F("  reason: "));
      Serial.println(potRaw <= 2 ? F("ADC_LOW_RAIL") : F("ADC_HIGH_RAIL"));
      Serial.print(F("  raw: ")); Serial.println(potRaw);
      Serial.print(F("  invalid_samples: ")); Serial.println(potInvalidSamples);
      Serial.print(F("  uptime_ms: ")); Serial.println(millis());
      Serial.print(F("  target: ")); Serial.println(actTarget);
      Serial.print(F("  pwm_before_inhibit: ")); Serial.println(actLastPWM);
      Serial.print(F("  dir_before_inhibit: ")); Serial.println(actLastDir ? F("HIGH") : F("LOW"));
      Serial.print(F("  command_source: ")); Serial.println(actuatorCommandSource);
      Serial.print(F("  configured_calibration: "));
      Serial.print(calMin); Serial.print(F("..")); Serial.println(calMax);
#endif
      actuatorFeedbackFault = true;
      // Disable actuator output immediately on fault detection, before other
      // control updates. Existing latching and other interlocks remain intact.
      motorStop();
    }
  } else {
    potInvalidSamples = 0;
  }
  potFilt = potFilt + (float)(potRaw - potFilt) / (float)POT_SMOOTHING;
}

// ============================================================================
// CENTRALIZED FAILSAFE
// ============================================================================

void applyFailsafe() {
  // Traction: neutral and direction off
  setDirection(false, false);
  mcp4725Write(THROTTLE_NEUTRAL);
  
  // Brake: command apply only while position feedback is trustworthy.
  // If feedback is invalid or the actuator has stalled, stop the motor: its
  // physical position is unknown and driving blind could worsen the hazard.
  if (actuatorFeedbackFault || actuatorStalled) {
    motorStop();
  } else {
    actTarget = BRAKE_APPLY_POS;
    holdMode = false;
  }
  
  // Steering: stop
  updateSteerTimerFrequency(0);
  steerCenterMode = false;
  steerHzCurrent = 0;
  
  // Reset traction state; require a fresh neutral start gate after recovery.
  startGateSatisfied = false;
  startGateStartMs = 0;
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
// PS2 CONTROLLER (PsxNewLib)
// ============================================================================

// Button helpers: a button only counts when the current frame is valid.
// buttonJustPressed() compares against the previous *successful* read(), so it
// must be evaluated at most once per loop (same behaviour as PS2X edge calls).
static inline bool btn(PsxButton b)     { return ps2FrameValid && psx.buttonPressed(b); }
static inline bool btnJust(PsxButton b) { return ps2FrameValid && psx.buttonJustPressed(b); }

// Full controller bring-up. BLOCKING: each PsxNewLib config command ends with a
// 500 ms MODE_SWITCH_DELAY, so a successful run takes roughly 2 s. If no
// controller answers, begin() fails fast and the slow steps are skipped.
// Never call this without first putting the vehicle in a safe state
// (enterBlockingSafeState()).
bool ps2Initialize() {
  if (!psx.begin()) {
#if DEBUG_ENABLED
    Serial.println(F("PS2 INIT FAIL: begin()"));
#endif
    return false;
  }
#if DEBUG_ENABLED
  Serial.println(F("PS2: begin OK"));
#endif
  if (!psx.enterConfigMode()) {
#if DEBUG_ENABLED
    Serial.println(F("PS2 INIT FAIL: enterConfigMode()"));
#endif
    return false;
  }
#if DEBUG_ENABLED
  Serial.println(F("PS2: config mode OK"));
#endif

  // Analog sticks are mandatory; lock them on so the ANALOG button on the
  // controller cannot drop the vehicle into digital mode mid-drive.
  bool sticksOK = psx.enableAnalogSticks(true, true);
#if DEBUG_ENABLED
  Serial.print(F("PS2 analog sticks: "));
  Serial.println(sticksOK ? F("OK") : F("FAILED"));
#endif
  // Pressure-sensitive buttons are optional (DualShock 2 only). Without them
  // R2 falls back to its digital state.
  // Keep this call separate: library revisions may return void, so do not
  // assign a boolean status to it.
  psx.enableAnalogButtons(true);
#if DEBUG_ENABLED
  Serial.println(F("PS2 analog buttons: requested (optional; no status check)"));
#endif
  bool exitOK = psx.exitConfigMode();
#if DEBUG_ENABLED
  Serial.print(F("PS2 exit config: "));
  Serial.println(exitOK ? F("OK") : F("FAILED"));
#endif
  return sticksOK && exitOK;
}

// Read the controller once and publish a validated snapshot.
// PsxNewLib's read() returns true for ANY valid reply, including digital-mode
// frames that carry no stick data (the stick variables keep stale values), so
// validity additionally requires analog data and a DualShock-class protocol.
void pollPs2() {
  bool readOK = psx.read();

  byte lx, ly, rx, ry;
  bool leftOK  = psx.getLeftAnalog(lx, ly);
  bool rightOK = psx.getRightAnalog(rx, ry);
  PsxControllerProtocol proto = psx.getProtocol();
  bool analogProto = (proto == PSPROTO_DUALSHOCK || proto == PSPROTO_DUALSHOCK2);

  ps2FrameValid = readOK && leftOK && rightOK && analogProto;
  ps2Timeout = !ps2FrameValid;

  if (ps2FrameValid) {
    ps2LY = ly;
    ps2RX = rx;
    ps2BrakeHeld = psx.buttonPressed(PS2_BUTTON_BRAKE);
    ps2DeadmanHeld = psx.buttonPressed(PS2_BUTTON_DEADMAN);
    if (proto == PSPROTO_DUALSHOCK2 && psx.getAnalogButtonData() != NULL) {
      ps2R2 = psx.getAnalogButton(PS2_ANALOG_ACTUATOR);
    } else {
      ps2R2 = psx.buttonPressed(PS2_BUTTON_ACTUATOR_FALLBACK) ? 255 : 0;
    }
  } else {
    // Never leave old stick data in play.
    ps2LY = 128;
    ps2RX = 128;
    ps2R2 = 0;
    ps2BrakeHeld = false;
    ps2DeadmanHeld = false;
  }
}

// Diagnostic view of each freshly polled PS2 frame. Runs BEFORE fault return,
// so input observations remain available with FS1 open or actuator faults set.
// Serial output is diagnostics only and is NEVER used to authorize traction.
#if DEBUG_ENABLED && PS2_INPUT_MONITOR_ENABLED
void printPs2ButtonIfHeld(PsxButton button, const __FlashStringHelper* name) {
  if (psx.buttonPressed(button)) {
    Serial.print(' ');
    Serial.print(name);
  }
}

void printPs2InputMonitor(uint32_t now) {
  static uint32_t lastReportMs = 0;
  static bool previouslyValid = false;
  static bool firstReport = true;
  bool changed = firstReport || (previouslyValid != ps2FrameValid);
  if (!changed && (uint32_t)(now - lastReportMs) < PS2_INPUT_MONITOR_INTERVAL_MS) return;
  firstReport = false;
  lastReportMs = now;
  previouslyValid = ps2FrameValid;

  if (!ps2FrameValid) {
    Serial.println(F("PS2 INPUT: NO VALID ANALOG FRAME (controls inhibited)"));
    return;
  }
  byte lx = 128, ly = 128, rx = 128, ry = 128;
  psx.getLeftAnalog(lx, ly);
  psx.getRightAnalog(rx, ry);
  Serial.print(F("PS2 INPUT: LX=")); Serial.print(lx);
  Serial.print(F(" LY=")); Serial.print(ly);
  Serial.print(F(" RX=")); Serial.print(rx);
  Serial.print(F(" RY=")); Serial.print(ry);
  Serial.print(F(" R2=")); Serial.print(ps2R2);
  Serial.print(F(" | buttons:"));
  printPs2ButtonIfHeld(PSB_START, F("START"));
  printPs2ButtonIfHeld(PSB_PAD_UP, F("UP"));
  printPs2ButtonIfHeld(PSB_PAD_DOWN, F("DOWN"));
  printPs2ButtonIfHeld(PSB_PAD_LEFT, F("LEFT"));
  printPs2ButtonIfHeld(PSB_PAD_RIGHT, F("RIGHT"));
  printPs2ButtonIfHeld(PSB_TRIANGLE, F("TRIANGLE"));
  printPs2ButtonIfHeld(PSB_CIRCLE, F("CIRCLE"));
  printPs2ButtonIfHeld(PSB_CROSS, F("CROSS"));
  printPs2ButtonIfHeld(PSB_SQUARE, F("SQUARE"));
  printPs2ButtonIfHeld(PSB_L1, F("L1/BRAKE"));
  printPs2ButtonIfHeld(PSB_R1, F("R1/DEADMAN"));
  printPs2ButtonIfHeld(PSB_L2, F("L2"));
  printPs2ButtonIfHeld(PSB_R2, F("R2"));
  printPs2ButtonIfHeld(PSB_L3, F("L3"));
  printPs2ButtonIfHeld(PSB_R3, F("R3"));
  Serial.println();
}
#endif

// Safe state to establish before any call that blocks the main loop. The
// steering ISR and the DAC would otherwise keep their last commanded values.
void enterBlockingSafeState() {
  setFs1Relay(false);
  setDirection(false, false);
  mcp4725Write(THROTTLE_NEUTRAL);
  updateSteerTimerFrequency(0);
  steerCenterMode = false;
  steerHzCurrent = 0;
  motorStop();                       // actuator PID will not run while blocked
  startGateSatisfied = false;
  startGateStartMs = 0;
  ps2BrakeHeld = false;
  ps2DeadmanHeld = false;
  waitingNeutralLock = false;
  neutralLockStartMs = 0;
}

// Time bases go stale across a blocking call; refresh them so the ramps and PID
// do not see one huge dt.
void refreshTimebases() {
  uint32_t t = millis();
  lastRampMs = t;
  lastPidMs = t;
  lastHzUpdateMs = t;
  lastPS2ms = t;
}

// ============================================================================
// SETUP
// ============================================================================

void setup() {
  // Serial debug
  #if DEBUG_ENABLED
  Serial.begin(DEBUG_BAUD);
  Serial.println(F("==================================="));
  Serial.println(F("Loha Dragon v2.4.32 | UNIFIED OPERATOR A91E"));
  Serial.println(F("Harness Optimized Edition"));
  Serial.println(F("==================================="));
  Serial.println(F("BUILD_ID: LD-2434-DIRECTION-UNLOCK-BBM"));
#if INTEGRATED_RELAY_BENCH_TEST
  Serial.print(F("ACTIVE_MODE: UNIFIED_OPERATOR_OUTPUT PINMAP_EVENT_9F6C | TRIANGLE_MODE=")); Serial.println(DRIVE_THROTTLE_MODE);
#elif TRIANGLE_DAC_TEST_MODE
  Serial.println(F("ACTIVE_MODE: TRIANGLE_DAC_TEST | D5/D6 RELAYS DISABLED"));
#else
  Serial.println(F("ACTIVE_MODE: OTHER BENCH MODE"));
#endif
  Serial.println(F("OUTPUT_MODE: FWD=D5 REV=D6 FS1=D4 + MCP4725; R1 DEADMAN; L1 BRAKE; SELECT UNUSED"));
  Serial.println(F("FS1: D4 -> RELAY CH3 NO CONTACT -> SEVCON PIN 3 (NO CONTACT FEEDBACK)"));
  Serial.println(F("Initializing..."));
  #endif
  
  // I2C for DAC (Mega uses pins 20/21 automatically)
  Wire.begin();
  
  // Preload *inactive* latch before enabling output drivers (avoid startup click).
  digitalWrite(PIN_SEVCON_FWD, DIR_RELAY_ACTIVE_LOW ? HIGH : LOW);
  digitalWrite(PIN_SEVCON_REV, DIR_RELAY_ACTIVE_LOW ? HIGH : LOW);
  pinMode(PIN_SEVCON_FWD, OUTPUT);
  pinMode(PIN_SEVCON_REV, OUTPUT);
  digitalWrite(PIN_SEVCON_FS1, FS1_RELAY_ACTIVE_LOW ? HIGH : LOW);
  pinMode(PIN_SEVCON_FS1, OUTPUT);
  setFs1Relay(false);
  setDirection(false, false);
  
  // Sevcon FS1 pin 3 is now wired through the isolated NO contacts of relay CH3 (D4).
  // Remove/bypass neither SRO nor FS1 recycle; no contact-state feedback is available.
#if BRAKE_INPUT_ENABLED
  pinMode(PIN_BRAKE_INPUT, INPUT_PULLUP);
  brakeIn.begin(PIN_BRAKE_INPUT, BRAKE_ACTIVE_HIGH);
#endif
  
  // LED outputs (J7: pins A1-A3)
  pinMode(PIN_LED_UP, OUTPUT);
  pinMode(PIN_LED_RIGHT, OUTPUT);
  pinMode(PIN_LED_DOWN, OUTPUT);
  digitalWrite(PIN_LED_UP, LOW);
  digitalWrite(PIN_LED_RIGHT, LOW);
  digitalWrite(PIN_LED_DOWN, LOW);
  
  // Actuator outputs (J4: pins 8-9, J5: pin A0)
  pinMode(PIN_ACT_PWM, OUTPUT);
  pinMode(PIN_ACT_DIR, OUTPUT);
  pinMode(PIN_ACT_POT, INPUT);
  motorStop();
  
  // Initialize steering Timer1 ISR (J6: pins 10-11)
  setupSteeringTimer();
  
  // PS2 Controller (J1: ICSP header + pin 53)
  // Force the DAC to neutral BEFORE the (blocking) controller init, rather than
  // leaving it at whatever the MCP4725 powered up with.
  mcp4725Write(THROTTLE_NEUTRAL);
  delay(300);  // Allow controller to stabilize
  // Outputs are already in their safe state here, so the blocking init is safe.
  ps2InitOK = ps2Initialize();

  #if DEBUG_ENABLED
  Serial.print(F("PS2 config: "));
  Serial.println(ps2InitOK ? F("OK") : F("ERROR"));
  if (!ps2InitOK) {
    Serial.println(F("  Check ICSP: DAT=MISO(1), CMD=MOSI(4), CLK=SCK(3), ATT=pin53"));
    Serial.println(F("  Check 3.3V supply and 1k pull-up on DAT"));
  }
  #endif
  
  // Initialize DAC to neutral
  lastRampMs = millis();
  mcp4725Write(THROTTLE_NEUTRAL);
  
  // Initialize actuator state
  potRaw = analogRead(PIN_ACT_POT);
  potFilt = potRaw;
  actTarget = potRaw;
  holdMode = true;
  manualR2WasActive = false;
  lastPidMs = millis();
  lastPS2ms = millis();
  lastPS2RetryMs = millis();
  
  // Initialize steering state
  steerHzCurrent = 0.0;
  lastHzUpdateMs = millis();
  
  // Ready indication - sweep LEDs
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
  Serial.println(F(""));
  Serial.println(F("Pin Assignments (Harness Optimized):"));
  Serial.println(F("  J1 PS2:    ICSP(DAT=1,CMD=4,CLK=3) + pin53(ATT) [HW SPI]"));
  Serial.println(F("  J2 Sevcon: 4(FWD),5(REV); D6 UNUSED; D7 reserved"));
  Serial.println(F("  J3 DAC:    20(SDA),21(SCL)"));
  Serial.println(F("  J4 MDD10A: 8(DIR),9(PWM)"));
  Serial.println(F("  J5 PA-14P: A0(POT)"));
  Serial.println(F("  J6 CL86T:  10(DIR),11(STEP)"));
  Serial.println(F("  J7 LEDs:   A1(DOWN),A2(RIGHT),A3(UP)"));
  Serial.println(F("  PS2: L1=brake, R1=hold-to-drive, L2=steer zero, R2=actuator"));
  Serial.println(F("  Cal: START+SQUARE=MIN, START+CIRCLE=MAX (hold 1s)"));
#if STEERING_BENCH_MODE
  Serial.println(F("*** STEERING BENCH MODE: TRACTION D4/D5 OFF, DAC NEUTRAL ***"));
#elif COMBINED_BENCH_MODE
  Serial.println(F("*** COMBINED BENCH: STEERING + BRAKE + INTEGRATED DAC BENCH; FS1 OPEN ***"));
  Serial.println(F("*** L1 hold=APPLY; L1 release=AUTO RETRACT; invalid link=STOP ***"));
#elif BRAKE_BENCH_MODE
  Serial.println(F("*** BRAKE BENCH: TRACTION D4/D5 OFF, DAC NEUTRAL; steering OFF ***"));
#else
  Serial.println(F("*** NORMAL SOFTWARE MODE; Sevcon physical FS1 not observable ***"));
#endif
  Serial.println(F("  FS1: Sevcon pin 3 via isolated Relay CH3, Arduino D4"));
  Serial.println(F("  Arduino D4: FS1 relay CH3; R1 controls FS1 request."));
  Serial.println(F(""));
  Serial.println(F("System ready"));
  #endif
}

// FS1 is controlled exclusively by a physical switch at the Sevcon.
// Steering is governed by software fault/link checks, not a non-existent D6 input.
static inline bool steeringControlAllowed() { return true; }

// Diagnostic only. This routine never commands STEP/DIR or changes safety state.
// Run before the systemFault early return so blocked steering is still visible.
#if DEBUG_ENABLED && STEER_DIAGNOSTICS_ENABLED
void printSteeringDiagnostics(uint32_t now, bool controllerInputsAvailable) {
  static uint32_t lastSteerDiagMs = 0;
  if ((now - lastSteerDiagMs) < STEER_DIAGNOSTICS_INTERVAL_MS) return;
  lastSteerDiagMs = now;

  const int centered = (int)ps2RX - 127;
  const bool stickActive = abs(centered) >= STEER_DEADBAND;
  const bool cooling = now < ebrakeCooldownUntil;
  const int32_t posSnapshot = []() -> int32_t {
    noInterrupts();
    int32_t value = steerPosSteps;
    interrupts();
    return value;
  }();
  // Reporting the FIRST active inhibit makes the reason unambiguous.
  const char *reason = "NONE";
  if (STEER_REQUIRE_CENTER_CONFIRMATION && !steerCenterConfirmed) reason = "CENTER_UNCONFIRMED";
  else if (!ps2FrameValid) reason = "PS2_LINK";
    else if (systemFault) reason = "SYSTEM_FAULT";
  else if (cooling) reason = "EBRAKE_COOLDOWN";
  else if ((centered > 0 && posSnapshot >= STEER_LIMIT_STEPS) ||
           (centered < 0 && posSnapshot <= -STEER_LIMIT_STEPS)) reason = "SOFT_LIMIT";
  else if (!stickActive && !steerCenterMode) reason = "STICK_NEUTRAL";
  const bool permitted = (reason[0] == 'N' && reason[1] == 'O'); // NONE only

  Serial.print(F("STEER: RX=")); Serial.print(ps2RX);
  Serial.print(F(" R1=")); Serial.print(ps2DeadmanHeld ? 1 : 0);
  Serial.print(F(" FS1=GPIO_D4"));
  Serial.print(F(" bench=")); Serial.print((STEERING_BENCH_MODE || COMBINED_BENCH_MODE) ? 1 : 0);
  Serial.print(F(" link=")); Serial.print(ps2FrameValid ? 1 : 0);
  Serial.print(F(" permit=")); Serial.print(permitted ? F("YES") : F("NO"));
  Serial.print(F(" reason=")); Serial.print(reason);
  Serial.print(F(" cmdDir=")); Serial.print(centered >= 0 ? F("RIGHT") : F("LEFT"));
  Serial.print(F(" zeroOK=")); Serial.print(steerCenterConfirmed ? 1 : 0);
  Serial.print(F(" step=")); Serial.print(posSnapshot);
  Serial.print(F(" hz=")); Serial.print((uint32_t)(steerHzCurrent + 0.5));
  Serial.print(F(" center=")); Serial.print(steerCenterMode ? 1 : 0);
  Serial.print(F(" fault=0x")); Serial.println(faultFlags, HEX);
}
#endif

// Read-only traction intent telemetry. Does not call runTractionControl(),
// setDirection(), or the DAC. In every bench mode the real DAC and direction
// outputs remain inhibited independently of these proposed targets.
#if DEBUG_ENABLED && TRACTION_DIAGNOSTICS_ENABLED
void printTractionDiagnostics(uint32_t now, bool controllerInputsAvailable, bool brakeNow) {
  static uint32_t lastMs = 0;
  if ((uint32_t)(now - lastMs) < TRACTION_DIAGNOSTICS_INTERVAL_MS) return;
  lastMs = now;
  int centered = 127 - (int)ps2LY;
  if (INVERT_FORWARD) centered = -centered;
  int magnitude = abs(centered);
  if (magnitude < TRACTION_DEADBAND) magnitude = 0;
  else magnitude -= TRACTION_DEADBAND;
  const int maxMagnitude = 127 - TRACTION_DEADBAND;
  if (magnitude > maxMagnitude) magnitude = maxMagnitude;
  const char *request = magnitude == 0 ? "NEUTRAL" : (centered > 0 ? "FWD" : "REV");
  uint16_t requestedDac = THROTTLE_NEUTRAL;
  if (magnitude > 0 && maxMagnitude > 0) {
    requestedDac = THROTTLE_MIN + ((uint32_t)magnitude *
                    (THROTTLE_MAX - THROTTLE_MIN)) / maxMagnitude;
  }
  const bool bench = STEERING_BENCH_MODE || BRAKE_BENCH_MODE || COMBINED_BENCH_MODE;
  const char *reason = "NONE";
  if (bench) reason = "BENCH_MODE";
  else if (!ps2FrameValid) reason = "PS2_LINK";
    else if (!ps2DeadmanHeld) reason = "R1_RELEASED";
  else if (brakeNow) reason = "BRAKE_ACTIVE";
  else if (systemFault) reason = "SYSTEM_FAULT";
  else if (!startGateSatisfied) reason = "NEUTRAL_START_GATE";
  Serial.print(F("TRACTION: LY=")); Serial.print(ps2LY);
  Serial.print(F(" requested=")); Serial.print(request);
  Serial.print(F(" mag=")); Serial.print(magnitude);
  Serial.print(F(" R1=")); Serial.print(ps2DeadmanHeld ? 1 : 0);
  Serial.print(F(" FS1=GPIO_D4"));
  Serial.print(F(" L1=")); Serial.print(brakeNow ? 1 : 0);
  Serial.print(F(" link=")); Serial.print(ps2FrameValid ? 1 : 0);
  Serial.print(F(" permit=")); Serial.print(reason[0] == 'N' && reason[1] == 'O' ? F("YES") : F("NO"));
  Serial.print(F(" reason=")); Serial.print(reason);
  Serial.print(F(" dacIntent=")); Serial.print(requestedDac);
  Serial.print(F(" dacActualCmd=")); Serial.print(dacCurrent);
  Serial.print(F(" dirActual="));
  Serial.print(dirFwdActive ? F("FWD") : (dirRevActive ? F("REV") : F("NEUTRAL")));
  Serial.print(F(" fault=0x")); Serial.println(faultFlags, HEX);
}
#endif

// ============================================================================
// MAIN LOOP
// ============================================================================

// Dedicated actuator telemetry: called before bench-mode and fault early exits.
// Read-only diagnostic; no effect on actuator motor or safety interlocks.
#if DEBUG_ENABLED && ACTUATOR_DIAGNOSTICS_ENABLED
void printActuatorDiagnostics(uint32_t now) {
  static uint32_t lastReportMs = 0;
  if ((uint32_t)(now - lastReportMs) < ACTUATOR_DIAGNOSTICS_INTERVAL_MS) return;
  lastReportMs = now;
  Serial.print(F("ACT: mode="));
#if COMBINED_BENCH_MODE
  Serial.print(F("COMBINED_BENCH"));
#elif BRAKE_BENCH_MODE
  Serial.print(F("BRAKE_BENCH"));
#elif STEERING_BENCH_MODE
  Serial.print(F("STEER_BENCH"));
#else
  Serial.print(F("NORMAL"));
#endif
  Serial.print(F(" A0=")); Serial.print(potRaw);
  Serial.print(F(" filtered=")); Serial.print((int)potFilt);
  Serial.print(F(" target=")); Serial.print(actTarget);
  Serial.print(F(" L1=")); Serial.print(ps2BrakeHeld ? 1 : 0);
  Serial.print(F(" R2=")); Serial.print(ps2R2);
  Serial.print(F(" link=")); Serial.print(ps2FrameValid ? 1 : 0);
  Serial.print(F(" pwm=")); Serial.print(actLastPWM);
  Serial.print(F(" DIR1=")); Serial.print(actLastDir ? F("HIGH") : F("LOW"));
  Serial.print(F(" src=")); Serial.print(actuatorCommandSource);
  Serial.print(F(" brakeState=")); Serial.print(brakeStateName());
  Serial.print(F(" stall=")); Serial.print(actuatorStalled ? 1 : 0);
  Serial.print(F(" feedbackFault=")); Serial.print(actuatorFeedbackFault ? 1 : 0);
  Serial.print(F(" faultMask=0x")); Serial.println(faultFlags, HEX);
}
#endif

void loop() {
  uint32_t now = millis();

  // Poll once per loop. Link health comes only from frame validity (read OK +
  // analog data + DualShock-class protocol); neutral sticks/buttons are normal
  // and are NOT a communication heartbeat.
  pollPs2();
#if DEBUG_ENABLED && PS2_INPUT_MONITOR_ENABLED
  printPs2InputMonitor(now);
#endif

  if (ps2FrameValid) {
    ps2InvalidTracking = false;
  } else if (!ps2InvalidTracking) {
    ps2InvalidTracking = true;
    ps2InvalidSinceMs = now;
  }

  // PsxNewLib needs re-initialisation after the controller was unplugged,
  // power-cycled or dropped out of analog mode. Re-init BLOCKS for ~1-2 s, so
  // only attempt it after the link has been bad for PS2_REINIT_DELAY_MS (ignores
  // single glitch frames), at most once per PS2_RETRY_INTERVAL_MS, and only
  // after the vehicle has been put in a safe state.
  if (ps2InvalidTracking &&
      (now - ps2InvalidSinceMs) >= PS2_REINIT_DELAY_MS &&
      (now - lastPS2RetryMs) >= PS2_RETRY_INTERVAL_MS) {
    enterBlockingSafeState();
    ps2InitOK = ps2Initialize();
    refreshTimebases();
    lastPS2RetryMs = millis();
#if DEBUG_ENABLED
    Serial.print(F("PS2 re-init: "));
    Serial.println(ps2InitOK ? F("OK") : F("FAILED"));
#endif
    // Start the next iteration from a fresh read and fresh timestamps.
    return;
  }

  const bool controllerInputsAvailable = true; // FS1 is external, physical, and unmonitored
  // L1 is an active brake command; a physical D7 brake input is optional.
  // R1 is a software deadman. Physical Sevcon FS1 is independent/unmonitored.
  bool brakeNow = ps2BrakeHeld;
  bool brakeOK = !brakeNow;
#if BRAKE_INPUT_ENABLED
  if (brakeIn.update()) brakeNow = true;
  brakeOK = !brakeNow;
#endif
  bool drivePermission = ps2DeadmanHeld && !brakeNow; // FS1 independently handled by Sevcon
  // The unified drive routine owns FWD/REV/FS1 and the DAC in combined mode.
  // In particular, releasing R1 must NOT clear the selected direction before
  // R1 can be used to request FS1: direction must precede FS1 for SRO.
  // Standalone/legacy modes retain their earlier neutral inhibit behavior.
#if !COMBINED_BENCH_MODE
  if (!drivePermission) {
    setFs1Relay(false);
    setDirection(false, false);
    mcp4725Write(THROTTLE_NEUTRAL);
    startGateSatisfied = false;
    startGateStartMs = 0;
    waitingNeutralLock = false;
    neutralLockStartMs = 0;
    dirCooldownUntil = 0;
  }
#endif
  updateActuatorFeedback();

  // Check fault state. Any failed PS2 frame immediately inhibits traction.
  faultFlags = 0;
  if (dacFailCount > 0) faultFlags |= FAULT_DAC;
  if (!ps2FrameValid) faultFlags |= FAULT_PS2;
  if (actuatorStalled) faultFlags |= FAULT_STALL;
  if (actuatorFeedbackFault) faultFlags |= FAULT_ACTUATOR;
  systemFault = (faultFlags != 0);

#if DEBUG_ENABLED && TRACTION_DIAGNOSTICS_ENABLED
  // Runs before every bench-mode/fault early return.
  printTractionDiagnostics(now, controllerInputsAvailable, brakeNow);
#endif

#if DEBUG_ENABLED && STEER_DIAGNOSTICS_ENABLED
  // Print even when systemFault causes an early return below.
  printSteeringDiagnostics(now, controllerInputsAvailable);
#endif

#if STEERING_BENCH_MODE
  // Steering-only commissioning. Prevent ANY traction or actuator command,
  // including failsafe brake motion. Keep physical traction supply disconnected.
  setDirection(false, false);
  mcp4725Write(THROTTLE_NEUTRAL);
  dacCurrent = THROTTLE_NEUTRAL;
  motorStop();
  startGateSatisfied = false;
  startGateStartMs = 0;
  if (systemFault) {
    updateSteerTimerFrequency(0);
    steerHzCurrent = 0;
    steerCenterMode = false;
  } else {
    runSteeringControl(now, steeringControlAllowed());
  }
#if DEBUG_ENABLED && ACTUATOR_DIAGNOSTICS_ENABLED
  actuatorCommandSource = "STEER_BENCH_INHIBIT";
  printActuatorDiagnostics(now);
#endif
  delay(2);
  return;
#endif

#if COMBINED_BENCH_MODE
  // Integrated operator service: R1 is deadman, L1 is brake.
  // FS1 via D4 relay; physical contact feedback is not observed by Arduino.
#if INTEGRATED_RELAY_BENCH_TEST
  runUnifiedDrive(now, brakeNow);
#elif TRIANGLE_DAC_TEST_MODE
  runTriangleDacTest(now, brakeNow);
#else
  mcp4725Write(THROTTLE_NEUTRAL);
  runRelayDirectionBench(now, brakeNow);
#endif
  startGateSatisfied = false;
  startGateStartMs = 0;
  waitingNeutralLock = false;
  neutralLockStartMs = 0;

  if (systemFault || !ps2FrameValid) {
    // Retain existing fault inhibition. Neither a failed PS2 frame nor an
    // actuator fault should cause surprise motor/steering motion in bench mode.
    actuatorCommandSource = "COMBINED_BENCH_INHIBIT";
    motorStop();
    updateSteerTimerFrequency(0);
    steerHzCurrent = 0;
    steerCenterMode = false;
  } else {
    // Service brake and steering once each per loop. FS1 is physical/external.
    runActuatorPID(now, brakeNow, false);
    // Actuator PID can latch a new stall fault during this very iteration.
    // Do not issue more steering pulses after that occurs.
    if (actuatorStalled || actuatorFeedbackFault) {
#if TRIANGLE_DAC_TEST_MODE || INTEGRATED_RELAY_BENCH_TEST
      setFs1Relay(false);  // FS1 pin D4 must de-energize with newly detected brake actuator fault.
      setDirection(false, false);
      mcp4725Write(THROTTLE_NEUTRAL);
#endif
      updateSteerTimerFrequency(0);
      steerHzCurrent = 0;
      steerCenterMode = false;
    } else {
      runSteeringControl(now, steeringControlAllowed());
    }
  }
#if DEBUG_ENABLED && ACTUATOR_DIAGNOSTICS_ENABLED
  printActuatorDiagnostics(now);
#endif
  delay(2);
  return;
#endif

#if BRAKE_BENCH_MODE
  // Brake-only commissioning: no traction or steering output under ANY state.
  // This is not a brake-system safety certification or a replacement for FS1.
  setDirection(false, false);
  mcp4725Write(THROTTLE_NEUTRAL);
  dacCurrent = THROTTLE_NEUTRAL;
  startGateSatisfied = false;
  startGateStartMs = 0;
  updateSteerTimerFrequency(0);
  steerHzCurrent = 0;
  steerCenterMode = false;
  if (systemFault || !ps2FrameValid) {
    // PS2 dropout and feedback/stall faults inhibit motor drive. Do NOT
    // issue an autonomous apply command from the generic failsafe routine.
    actuatorCommandSource = "BRAKE_BENCH_INHIBIT";
    motorStop();
  } else {
    // L1 applies brake; optional R2 moves only when pressed deliberately.
    // Released inputs stop PWM. FS1 is irrelevant to brake-only test.
    runActuatorPID(now, brakeNow, false);
  }
#if DEBUG_ENABLED && ACTUATOR_DIAGNOSTICS_ENABLED
  printActuatorDiagnostics(now);
#endif
  delay(2);
  return;
#endif

  if (systemFault) {
    applyFailsafe();
    updateBlinkers(false, true, true);

#if DEBUG_ENABLED
    if ((now - lastPrintMs) > 500) {
      lastPrintMs = now;
      Serial.print(F("FAULT: "));
      if (faultFlags & FAULT_DAC) Serial.print(F("DAC_I2C "));
      if (faultFlags & FAULT_PS2) Serial.print(F("PS2_LINK "));
      if (faultFlags & FAULT_STALL) Serial.print(F("ACTUATOR_STALL "));
      if (faultFlags & FAULT_ACTUATOR) Serial.print(F("ACTUATOR_FEEDBACK "));
      Serial.println();
    }
#endif

    // Apply brake only if feedback is valid and the actuator is not stalled.
    runActuatorPID(now, brakeNow, false);
#if DEBUG_ENABLED && ACTUATOR_DIAGNOSTICS_ENABLED
    printActuatorDiagnostics(now);
#endif
    delay(2);
    return;
  }

  runTractionControl(now, drivePermission, brakeOK, brakeNow);

  bool allowTraction = drivePermission && !systemFault && (dacCurrent > THROTTLE_NEUTRAL) &&
                       (dirFwdActive || dirRevActive) && ps2FrameValid;
  runActuatorPID(now, brakeNow, allowTraction);
#if DEBUG_ENABLED && ACTUATOR_DIAGNOSTICS_ENABLED
  printActuatorDiagnostics(now);
#endif
  runSteeringControl(now, controllerInputsAvailable);

  bool dirCooling = (now < dirCooldownUntil);
  bool ebrakeCooling = (now < ebrakeCooldownUntil);
  updateBlinkers(dirCooling, brakeNow || ebrakeCooling, false);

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

void runTractionControl(uint32_t now, bool controllerInputsAvailable, bool brakeOK, bool brakeNow) {
  if (brakeNow && !brakePrev) {
    ebrakeCooldownUntil = now + EBRAKE_HOLD_MS;
  }
  brakePrev = brakeNow;

  int stick = ps2LY;   // left stick Y, validated snapshot (128 = neutral when link is down)
  int centered = 127 - stick;
  if (INVERT_FORWARD) centered = -centered;

  bool dFwd = btn(PSB_PAD_UP) || btn(PSB_PAD_RIGHT);
  bool dRev = btn(PSB_PAD_DOWN) || btn(PSB_PAD_LEFT);
  // Conflicting D-pad commands are treated as neutral.
  if (dFwd && dRev) { dFwd = false; dRev = false; }

  int mag = abs(centered);
  if (mag < TRACTION_DEADBAND) mag = 0;
  else mag -= TRACTION_DEADBAND;
  int maxIn = 127 - TRACTION_DEADBAND;
  if (mag > maxIn) mag = maxIn;

  bool stickFwd = centered > 0 && mag > 0;
  bool stickRev = centered < 0 && mag > 0;
  bool wantFwd = dFwd || stickFwd;
  bool wantRev = dRev || stickRev;
  bool motionRequest = (wantFwd || wantRev) && mag > 0;
  int8_t requestedDir = motionRequest ? (wantFwd ? 1 : -1) : 0;

  bool gateConditions = controllerInputsAvailable && brakeOK && ps2FrameValid &&
                        (abs(centered) < TRACTION_DEADBAND) && !brakeNow;
  if (!startGateSatisfied) {
    if (gateConditions) {
      if (startGateStartMs == 0) startGateStartMs = now;
      if ((now - startGateStartMs) >= GATE_NEUTRAL_MS) startGateSatisfied = true;
    } else {
      startGateStartMs = 0;
    }
  }
  if (!controllerInputsAvailable || !brakeOK || !ps2FrameValid) {
    startGateSatisfied = false;
    startGateStartMs = 0;
  }

  bool ebrakeCooling = (now < ebrakeCooldownUntil);
  bool safetyAllows = controllerInputsAvailable && brakeOK && ps2FrameValid &&
                      startGateSatisfied && !brakeNow && !ebrakeCooling;
  if (!safetyAllows) requestedDir = 0;
  if (!motionRequest) requestedDir = 0;

  // State 1: after a stop/direction change, require the stick to remain neutral
  // for NEUTRAL_LOCK_MS. This is a one-shot state, not re-entered each loop.
  if (waitingNeutralLock) {
    setDirection(false, false);
    uint16_t next = rampTowardWithCps(THROTTLE_NEUTRAL,
                                     brakeNow ? EBRAKE_DECEL_CPS : RAMP_DOWN_CPS);
    mcp4725Write(next);
    if (abs(centered) < TRACTION_DEADBAND && !brakeNow && controllerInputsAvailable && brakeOK && ps2FrameValid) {
      if (neutralLockStartMs == 0) neutralLockStartMs = now;
      if ((now - neutralLockStartMs) >= NEUTRAL_LOCK_MS) {
        waitingNeutralLock = false;
        neutralLockStartMs = 0;
      }
    } else {
      neutralLockStartMs = 0;
    }
    return;
  }

  int8_t activeDir = dirFwdActive ? 1 : (dirRevActive ? -1 : 0);

  // State 2: if the requested direction differs from the active direction, ramp
  // to DAC neutral first. Disable direction only once neutral is confirmed.
  if (activeDir != 0 && requestedDir != activeDir) {
    uint16_t next = rampTowardWithCps(THROTTLE_NEUTRAL,
                                     brakeNow ? EBRAKE_DECEL_CPS : RAMP_DOWN_CPS);
    mcp4725Write(next);
    if (next == THROTTLE_NEUTRAL) {
      setDirection(false, false);
      dirCooldownUntil = 0;
      waitingNeutralLock = true;
      neutralLockStartMs = 0;
    }
    return;
  }

  // No drive request: ramp down, then drop the direction output exactly once.
  if (requestedDir == 0) {
    uint16_t next = rampTowardWithCps(THROTTLE_NEUTRAL,
                                     brakeNow ? EBRAKE_DECEL_CPS : RAMP_DOWN_CPS);
    mcp4725Write(next);
    if (next == THROTTLE_NEUTRAL && activeDir != 0) {
      setDirection(false, false);
      dirCooldownUntil = 0;
      waitingNeutralLock = true;
      neutralLockStartMs = 0;
    } else if (activeDir == 0) {
      setDirection(false, false);
    }
    return;
  }

  // State 3: neutral -> requested direction. Direction is set once while DAC is
  // neutral, then held through the configured settle interval before ramp-up.
  if (activeDir == 0) {
    uint16_t next = rampTowardWithCps(THROTTLE_NEUTRAL, RAMP_DOWN_CPS);
    mcp4725Write(next);
    if (next != THROTTLE_NEUTRAL) return;
    setDirection(requestedDir > 0, requestedDir < 0);
    dirCooldownUntil = now + DIR_TOGGLE_COOLDOWN_MS;
    return;
  }

  // State 4: direction is already correct. Do not repeat the transition; wait
  // out the settle timer, then ramp toward the requested throttle.
  if (now < dirCooldownUntil) {
    mcp4725Write(THROTTLE_NEUTRAL);
    return;
  }

  uint16_t tractionTarget = THROTTLE_NEUTRAL;
  if (safetyAllows) {
    tractionTarget = THROTTLE_MIN +
      ((uint32_t)mag * (THROTTLE_MAX - THROTTLE_MIN)) / maxIn;
  }
  uint16_t next = rampToward(tractionTarget);
  mcp4725Write(next);
}

// ============================================================================
// ACTUATOR PID SUBSYSTEM
// ============================================================================

void runActuatorPID(uint32_t now, bool brakeNow, bool allowTraction) {
  bool ebrakeCooling = (now < ebrakeCooldownUntil);

  if (actuatorFeedbackFault || actuatorStalled) {
    actuatorCommandSource = actuatorStalled ? "STALL_LATCH" : "FEEDBACK_FAULT";
    motorStop();
    return;
  }

  // Button handling only with a valid PS2 frame and outside system fault.
  if (!systemFault && ps2FrameValid) {
    // Legacy SELECT actuator-hold action removed (documentation only):
    // formerly SELECT set holdMode and actTarget to potFilt.
    // SELECT does not affect actuator, brake, steering or traction at runtime.

    // Calibration commands fire once per hold; release the buttons before
    // another calibration capture can occur.
    static uint32_t holdL = 0, holdR = 0;
    static bool calMinCaptured = false, calMaxCaptured = false;
    bool startBtn = btn(PSB_START);
    // Brake/deadman shoulder buttons are reserved and cannot calibrate.
    // Do not allow START+SQUARE/CIRCLE calibration during braking or driving.
    bool calibrationAllowed = !ps2BrakeHeld && !ps2DeadmanHeld &&
                              !dirFwdActive && !dirRevActive &&
                              dacCurrent == THROTTLE_NEUTRAL;
    bool calMinChord = calibrationAllowed && startBtn && btn(PS2_BUTTON_CAL_MIN);
    bool calMaxChord = calibrationAllowed && startBtn && btn(PS2_BUTTON_CAL_MAX);

    if (calMinChord) {
      if (holdL == 0) holdL = now;
      if (!calMinCaptured && (now - holdL) >= 1000) {
        calMin = (int)potFilt;
        calMinCaptured = true;
#if DEBUG_ENABLED
        Serial.print(F("Cal MIN: ")); Serial.println(calMin);
#endif
      }
    } else {
      holdL = 0;
      calMinCaptured = false;
    }

    if (calMaxChord) {
      if (holdR == 0) holdR = now;
      if (!calMaxCaptured && (now - holdR) >= 1000) {
        calMax = (int)potFilt;
        calMaxCaptured = true;
#if DEBUG_ENABLED
        Serial.print(F("Cal MAX: ")); Serial.println(calMax);
#endif
      }
    } else {
      holdR = 0;
      calMaxCaptured = false;
    }

    // SQUARE/CIRCLE no longer cause an unrequested actuator run to a
    // calibration endpoint. The START chords above only capture positions.
  }

  // Keep calibration ordered before using its span.
  if (calMax < calMin) {
    int tmp = calMax; calMax = calMin; calMin = tmp;
  }
  calMin = constrain(calMin, 0, 1023);
  calMax = constrain(calMax, 0, 1023);

  // Valid wireless frames are required before treating L1 release as operator intent.
  // An invalid frame or latched fault NEVER initiates an automatic release.
  if (!ps2FrameValid || systemFault) {
    actuatorCommandSource = "LINK_OR_FAULT_INHIBIT";
    pidIntegral = 0;
    pidLastErr = 0;
    lastPidMs = now;
    stallCheckStart = 0;
    motorStop();
    return;
  }

  // Priority: requested brake / emergency-brake cooldown > traction release >
  // deliberate R2 manual input > automatic release after L1 is released.
  // R2 retains manual control when explicitly pressed; it is not a brake latch.
  // In bench modes, L1 release must begin retraction immediately; normal
  // traction mode retains its preexisting emergency-brake cooldown behavior.
#if (STEERING_BENCH_MODE || BRAKE_BENCH_MODE || COMBINED_BENCH_MODE)
  bool applyingRequested = brakeNow;
#else
  bool applyingRequested = brakeNow || ebrakeCooling;
#endif
  bool manualActive = !applyingRequested && !allowTraction &&
                      (ps2R2 > ACTUATOR_R2_DEADBAND);
  if (applyingRequested) {
    actTarget = BRAKE_APPLY_POS;
    brakeState = (fabsf(potFilt - (float)actTarget) <= POS_DEADBAND)
                   ? BRAKE_HOLDING : BRAKE_APPLYING;
    actuatorCommandSource = (brakeState == BRAKE_HOLDING)
                              ? "L1_HOLD" : "L1_APPLY";
    holdMode = false;
    manualR2WasActive = false;
  } else if (allowTraction) {
    actTarget = BRAKE_RELEASE_POS;
    brakeState = (fabsf(potFilt - (float)actTarget) <= POS_DEADBAND)
                   ? BRAKE_RELEASED : BRAKE_RELEASING;
    actuatorCommandSource = "TRACTION_RELEASE";
    holdMode = false;
    manualR2WasActive = false;
  } else if (manualActive) {
    actuatorCommandSource = "R2_MANUAL";
    int32_t span = (int32_t)calMax - (int32_t)calMin;
    actTarget = calMin + (int32_t)((span * ps2R2) / 255L);
    manualR2WasActive = true;
    holdMode = false;
    lastPS2ms = now;
  } else {
    // Valid L1-release event (or valid idle frame): return the brake to its
    // released position. No delay or latch. Re-pressing L1 preempts release.
    actTarget = BRAKE_RELEASE_POS;
    brakeState = (fabsf(potFilt - (float)actTarget) <= POS_DEADBAND)
                   ? BRAKE_RELEASED : BRAKE_RELEASING;
    actuatorCommandSource = (brakeState == BRAKE_RELEASED)
                              ? "RELEASED_IDLE" : "AUTO_RELEASE";
    manualR2WasActive = false;
    holdMode = false;
  }

  // A previously calibrated range might be invalid; never drive toward an
  // endpoint on the basis of an out-of-range sensor position. Recalibrate
  // feedback before actuator motor testing if this guard is triggered.
  if (ACTUATOR_REQUIRE_VALID_CAL_RANGE &&
      (potRaw < calMin - ACTUATOR_CAL_TOLERANCE ||
       potRaw > calMax + ACTUATOR_CAL_TOLERANCE)) {
    actuatorCommandSource = "CAL_RANGE_BLOCK";
    pidIntegral = 0;
    lastPidMs = now;
    motorStop();
#if DEBUG_ENABLED
    static uint32_t lastCalWarningMs = 0;
    if (now - lastCalWarningMs >= 1000UL) {
      lastCalWarningMs = now;
      Serial.print(F("ACTUATOR CAL WARNING: A0=")); Serial.print(potRaw);
      Serial.print(F(" outside ")); Serial.print(calMin);
      Serial.print(F("..")); Serial.print(calMax);
      Serial.println(F("; motor inhibited"));
    }
#endif
    return;
  }

  actTarget = constrain(actTarget, calMin, calMax);
  float err = (float)actTarget - potFilt;

  if (fabs(err) <= POS_DEADBAND) {
    pidIntegral *= 0.9f;
    pidLastErr = err;
    lastPidMs = now;
    motorStop();
    return;
  }

  float dt = (float)(now - lastPidMs) / 1000.0f;
  if (dt <= 0) dt = 0.001f;
  lastPidMs = now;
  pidIntegral += err * dt;
  float integralLimit = (PID_KI > 0.0f) ? (PWM_MAX / PID_KI) : 0.0f;
  if (pidIntegral > integralLimit) pidIntegral = integralLimit;
  if (pidIntegral < -integralLimit) pidIntegral = -integralLimit;
  float deriv = (err - pidLastErr) / dt;
  pidLastErr = err;
  float output = PID_KP * err + PID_KI * pidIntegral + PID_KD * deriv;

  bool forward = output > 0;
  int pwm = (int)fabs(output);
  if (pwm > PWM_MAX) pwm = PWM_MAX;
  if (pwm > 0 && pwm < PWM_MIN_EFFECTIVE) pwm = PWM_MIN_EFFECTIVE;

  // Rebase stall detection after real movement so later stalls are detectable.
  if (pwm > 100) {
    if (stallCheckStart == 0) {
      stallCheckStart = now;
      stallCheckPos = potFilt;
    } else if ((now - stallCheckStart) >= STALL_TIMEOUT_MS) {
      if (fabs(potFilt - stallCheckPos) < STALL_MIN_MOVEMENT) {
        actuatorStalled = true;
        motorStop();
        // Stall detection occurs during the actuator PID pass, after the
        // traction pass. Inhibit traction and steering immediately this loop.
        setDirection(false, false);
        mcp4725Write(THROTTLE_NEUTRAL);
        updateSteerTimerFrequency(0);
        steerCenterMode = false;
        steerHzCurrent = 0;
#if DEBUG_ENABLED
        Serial.print(F("ACTUATOR STALL DETECTED target=")); Serial.print(actTarget);
        Serial.print(F(" pos=")); Serial.print(potFilt);
        Serial.print(F(" attemptedPWM=")); Serial.print(pwm);
        bool requestedDirHigh = forward ^ (ACT_DIR_INVERTED != 0);
        Serial.print(F(" DIR=")); Serial.println(requestedDirHigh ? F("HIGH") : F("LOW"));
#endif
        return;
      }
      stallCheckStart = now;
      stallCheckPos = potFilt;
    }
  } else {
    stallCheckStart = 0;
  }

  if (!actuatorStalled && !actuatorFeedbackFault) motorDrive(pwm, forward);
  else motorStop();
}

// ============================================================================
// STEERING CONTROL SUBSYSTEM
// ============================================================================

void runSteeringControl(uint32_t now, bool controllerInputsAvailable) {
  // Read right stick X
  int rxRaw = ps2RX;   // validated snapshot (128 = neutral when link is down)
  int rxCentered = rxRaw - 127;
  int sign = (rxCentered >= 0) ? +1 : -1;
  
  // Apply deadband
  int rxMag = abs(rxCentered);
  if (rxMag < STEER_DEADBAND) rxMag = 0;
  else rxMag -= STEER_DEADBAND;
  
  int rxMax = 127 - STEER_DEADBAND;
  if (rxMag > rxMax) rxMag = rxMax;
  
  // Button handling
  if (btnJust(PS2_BUTTON_STEER_ZERO)) {
    // Operator first places the wheels at the true PHYSICAL midpoint.
    // L2 only confirms software zero when stationary and stick neutral.
    // This is NOT physical homing: no home/limit sensor is installed.
    const bool safeToZero = controllerInputsAvailable && ps2FrameValid &&
                            !systemFault && rxMag == 0 &&
                            !steerEnabled && steerHzCurrent <= 0.1;
    if (safeToZero) {
      noInterrupts();
      steerPosSteps = 0;
      steerCenterConfirmed = true;
      interrupts();
      steerCenterMode = false;
      #if DEBUG_ENABLED
      Serial.println(F("STEER CENTER CONFIRMED: software position = 0; verify physical center"));
      #endif
    } else {
      #if DEBUG_ENABLED
      Serial.println(F("STEER ZERO REJECTED: release right stick and stop steering first"));
      #endif
    }
  }
  if (btnJust(PS2_BUTTON_STEER_CENTER) &&
      (!STEER_REQUIRE_CENTER_CONFIRMATION || steerCenterConfirmed)) {
    // Engage auto-center
    steerCenterMode = true;
    #if DEBUG_ENABLED
    Serial.println(F("Auto-center engaged"));
    #endif
  }
  
  // Cancel auto-center on manual input
  if (rxMag > 0) {
    steerCenterMode = false;
  }
  
  // Determine commanded frequency and direction
  uint32_t cmdHz = 0;
  bool ebrakeCooling = (now < ebrakeCooldownUntil);
  
  if (ebrakeCooling || !controllerInputsAvailable || !ps2FrameValid || systemFault) {
    steerCenterMode = false;
  }
  
  // Read current position (atomic)
  noInterrupts();
  int32_t currentPos = steerPosSteps;
  interrupts();
  
  if (steerCenterMode && controllerInputsAvailable && ps2FrameValid && !systemFault && !ebrakeCooling) {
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
  } else if (rxMag > 0 && controllerInputsAvailable && !ebrakeCooling) {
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
  
  // Safety interlocks apply to manual and auto-center steering alike.
  if (!controllerInputsAvailable || !ps2FrameValid || systemFault || ebrakeCooling ||
      (STEER_REQUIRE_CENTER_CONFIRMATION && !steerCenterConfirmed)) cmdHz = 0;

  // Enforce soft limits (also independently guarded in the ISR).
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
        setSteerPhysicalDir(steerDirActive);
        interrupts();
        delayMicroseconds(5);  // CL86T DIR setup time before any next STEP edge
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
        setSteerPhysicalDir(steerDirActive);
        interrupts();
        delayMicroseconds(5);  // CL86T DIR setup time before any next STEP edge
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
  Serial.print(F(" fs1:EXTERNAL"));
  Serial.print(F(" R1:"));
  Serial.print(ps2DeadmanHeld ? '1' : '0');
  Serial.print(F(" L1:"));
  Serial.print(ps2BrakeHeld ? '1' : '0');
  Serial.print(F(" hw-brk:"));
  Serial.print(BRAKE_INPUT_ENABLED ? (brakeIn.stable ? '1' : '0') : '-');
  Serial.print(F(" dac:"));
  Serial.print(dacFailCount);
  Serial.print(F(" pwm:")); Serial.print(actLastPWM);
  Serial.print(F(" dir:")); Serial.print(actLastDir ? 'H' : 'L');
  Serial.print(F(" src:")); Serial.print(actuatorCommandSource);
  Serial.print(F(" stalled:")); Serial.print(actuatorStalled ? '1' : '0');
  Serial.print(F(" ps2:"));
  Serial.println(ps2Timeout ? 'F' : 'O');
}
#endif

