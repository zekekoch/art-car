// LD_Config.h - Loha Dragon Animatronics Mega 2560 Configuration
// v2.1.0 - Adds: CL86T fault/enable pins, per-axis calibration,
//           diagnostics toggle, PI controller params, inter-Mega e-stop
#pragma once
#include <Arduino.h>

// ========================== Feature Flags ===========================
#define USE_HEAD_SERVOS        0
#define USE_EFFECT_RELAYS      1
#define USE_TAIL_ZONE          1
#define USE_SEQUENCE_OVERLAY   1
#define USE_DEADMAN            1
#define USE_SERIAL_DIAG        1     // Rec #5: serial diagnostics
#define USE_CL86T_FAULT_PINS   1     // Rec #1: stepper driver fault inputs
#define USE_CL86T_ENABLE_PINS  1     // Rec #1: stepper driver hard-disable

// ========================== PS2 Receiver ============================
#define PS2_CLK_PIN   52
#define PS2_CMD_PIN   51
#define PS2_ATT_PIN   53
#define PS2_DAT_PIN   50

// ========================== Global Safety ===========================
#define ESTOP_HARDWIRED_IN_PIN   40
#define ESTOP_HARDWIRED_OUT_PIN  41
#define ESTOP_ACTIVE_LEVEL       LOW
#define PS2_LINK_TIMEOUT_MS      250

#define DEADMAN_REQUIRED         USE_DEADMAN
#define DEADMAN_RELEASE_BEHAVIOR_ABORT_TO_NEUTRAL  1

// ================== Neck Linear Actuators (MDD10A) ==================
#define NECK_A_PWM_PIN   44
#define NECK_A_DIR_PIN   22
#define NECK_A_FB_PIN    A0

#define NECK_B_PWM_PIN   45
#define NECK_B_DIR_PIN   23
#define NECK_B_FB_PIN    A1

#define NECK_C_PWM_PIN   46
#define NECK_C_DIR_PIN   24
#define NECK_C_FB_PIN    A2

#define ANALOG_SPARE_START_PIN   A3

// -------------- Rec #4: Per-axis feedback calibration ---------------
// PA-04 hall-effect feedback - measure actual ADC extremes per unit.
// Drive each axis to hard stops and record analogRead() values.
// These are safe initial defaults; replace with measured values.
#define NECK_A_FB_MIN    150
#define NECK_A_FB_MAX    900
#define NECK_B_FB_MIN    150
#define NECK_B_FB_MAX    900
#define NECK_C_FB_MIN    150
#define NECK_C_FB_MAX    900

#if USE_TAIL_ZONE
  #define TAIL_EXT_FB_MIN  150
  #define TAIL_EXT_FB_MAX  900
#endif

// -------------- Rec #7: PI controller parameters --------------------
// Per-axis tuning - start conservative, increase Ki after bench test.
// Kp: proportional gain (PWM counts per ADC count of error)
// Ki: integral gain (PWM counts per ADC-count-seconds of error)
// iMax: integral anti-windup clamp (PWM units)
#define ACT_DEFAULT_KP   0.35f
#define ACT_DEFAULT_KI   0.02f
#define ACT_DEFAULT_IMAX 80.0f

// ======================== Neck Steppers (CL86T) =====================
#define NECK_D_STEP_PIN  11       // Timer1 OC1A capable
#define NECK_D_DIR_PIN   10
#define NECK_E_STEP_PIN  3        // Timer3 OC3A capable
#define NECK_E_DIR_PIN   2

// -------------- Rec #1: CL86T ALM (fault) inputs --------------------
// Wire ALM+ to these pins through 4.7k pull-up to 5V.
// Normal = LOW (low impedance to ALM-), Fault = HIGH.
#if USE_CL86T_FAULT_PINS
  #define CL86T_D_ALM_PIN   27   // Neck-D driver alarm
  #define CL86T_E_ALM_PIN   28   // Neck-E driver alarm
  #define CL86T_ALM_ACTIVE  HIGH // OC output goes high-Z on fault
#endif

// -------------- Rec #1: CL86T ENA (enable) outputs ------------------
// Wire ENA+ to these pins.  HIGH = enabled (NPN mode).
// Allows hard-disable on fault/lockout instead of just stopping pulses.
#if USE_CL86T_ENABLE_PINS
  #define CL86T_D_ENA_PIN   29   // Neck-D driver enable
  #define CL86T_E_ENA_PIN   4    // Neck-E driver enable
  #define CL86T_ENA_ACTIVE  HIGH // NPN: HIGH = enabled
#endif

// -------------- Rec #3: DIR setup time ------------------------------
// CL86T datasheet: minimum 5 us between DIR change and next PUL edge.
#define CL86T_DIR_SETUP_US  6    // use 6 us for margin

// ======================== Torso Hydraulic ===========================
#define TORSO_HYD_PIN    25

// ======================== Effects Relays ============================
#define RELAY_EYE_LEDS_PIN        30
#define RELAY_TONGUE_PNEU_PIN     31
#define RELAY_TONGUE_LIQ_PIN      32
#define RELAY_SPIT_LIQ_PIN        33
#define RELAY_HORN_PIN            34
#define RELAY_SMOKE_PIN           35

// ========================== Tail Zone ===============================
#if USE_TAIL_ZONE
  #define TAIL_HYD_UP_PIN       36
  #define TAIL_HYD_DOWN_PIN     37
  #define TAIL_HYD_ACTIVE_LEVEL HIGH

  #if USE_HEAD_SERVOS
    #define TAIL_EXT_PWM_PIN    6  // conflict if head servos enabled
  #else
    #define TAIL_EXT_PWM_PIN    6
  #endif
  #define TAIL_EXT_DIR_PIN      26
  #define TAIL_EXT_FB_PIN       A3

  #define TAIL_END_RELAY1_PIN   38
  #define TAIL_END_RELAY2_PIN   39
#endif

// ====================== Control Parameters ==========================
#define LOOP_HZ                    100
#define SEQ_TICK_HZ                50

#define PWM_MIN                    0
#define PWM_MAX                    255

#define LINEAR_PWM_SLEW_PER_TICK   6
#define STEPPER_RATE_MAX_STEPS_S   12000
#define STEPPER_RATE_SLEW_STEPS_S2 40000

#define STICK_DEADBAND             12
#define TRIGGER_DEADBAND           8
#define EXPO_GAMMA                 2.2f

#define SMOKE_MAX_ON_MS            8000
#define TAIL_END_MAX_ON_MS         1500

// ====================== Diagnostics =================================
// Rec #5: Serial diagnostics configuration
#if USE_SERIAL_DIAG
  #define DIAG_SERIAL        Serial    // or Serial1 for Toughbook link
  #define DIAG_BAUD          115200
  #define DIAG_HZ            5         // status prints per second
  #define DIAG_TOGGLE_COMBO  true      // SELECT+START to toggle on/off
#endif

// ====================== Feedback Fault Detection ====================
// Out-of-range ADC reading indicates wiring fault or sensor failure.
// These are absolute ADC limits - anything outside is physically
// impossible for a functioning sensor.
#define FB_FAULT_ADC_LO   10
#define FB_FAULT_ADC_HI   1015
