/*
 * config.h - Loha Dragon Mega 2560 Configuration
 * ================================================
 * All tunable parameters in one place for field adjustment.
 * 
 * Hardware: Arduino Mega 2560
 * Project:  Electric Drive System with PS2 Control
 * Version:  2.0.0 (Mega Refactor)
 * Date:     2026-02-02
 */

#ifndef CONFIG_H
#define CONFIG_H

// ============================================================================
// BOARD VALIDATION
// ============================================================================
#if !defined(__AVR_ATmega2560__)
  #error "This code requires Arduino Mega 2560. Select Tools > Board > Arduino Mega 2560"
#endif

// ============================================================================
// PIN ASSIGNMENTS - DIRECTLY ACTIVE
// ============================================================================

// PS2 Controller (directly active - directly connect to corresponding pins on PS2 receiver)
#define PIN_PS2_CLK       13
#define PIN_PS2_CMD       11
#define PIN_PS2_ATT       10
#define PIN_PS2_DAT       12

// Sevcon Gen4 Traction Controller (directly active - directly connect to corresponding Sevcon pins)
#define PIN_SEVCON_FWD    7     // -> Sevcon pin 18 (Forward)
#define PIN_SEVCON_REV    8     // -> Sevcon pin 30 (Reverse)
#define PIN_SEAT_INPUT    4     // <- Sevcon pin 31 (Seat switch mirror)
#define PIN_BRAKE_INPUT   5     // <- Sevcon pin 20 (Brake switch mirror)

// MCP4725 DAC for Throttle (directly active - I2C to DAC module)
// NOTE: Mega I2C is on pins 20(SDA) and 21(SCL), NOT A4/A5 like UNO
#define MCP4725_I2C_ADDR  0x60
#define PIN_I2C_SDA       20    // Mega I2C SDA (was A4 on UNO)
#define PIN_I2C_SCL       21    // Mega I2C SCL (was A5 on UNO)

// Brake Actuator PA-14P via MDD10A Driver (directly active - directly connect to corresponding MDD10A pins)
#define PIN_ACT_PWM       9     // PWM output to MDD10A
#define PIN_ACT_DIR       6     // Direction to MDD10A
#define PIN_ACT_POT       A0    // Position feedback potentiometer

// CL86T Closed-Loop Stepper Driver (directly active - directly connect to corresponding CL86T pins)
// CHANGED FROM UNO: Moved to Timer1 pins for ISR-driven stepping
#define PIN_STEER_STEP    11    // PUL+ (was pin 3 on UNO) - Timer1 OC1A
#define PIN_STEER_DIR     2     // DIR+ (directly active - directly connect to corresponding pin)

// LED Indicators (directly active - directly connect to corresponding pins)
#define PIN_LED_UP        A3    // Forward indicator
#define PIN_LED_RIGHT     A2    // Direction cooldown indicator  
#define PIN_LED_DOWN      A1    // Reverse / E-brake indicator

// ============================================================================
// SAFETY SWITCH ACTIVE POLARITY DIRECTLY ACTIVE
// ============================================================================
// With INPUT_PULLUP: pin reads HIGH when switch OPEN, LOW when switch CLOSED to GND
// Set to false if switch closes to ground when active (most common)
// Set to true if switch drives HIGH when active (requires external pull-down)

#define SEAT_ACTIVE_HIGH   false   // Seat switch closes to GND when occupied
#define BRAKE_ACTIVE_HIGH  false   // Brake switch closes to GND when pressed

// ============================================================================
// TIMING & SAFETY PARAMETERS
// ============================================================================

// Debounce timing (milliseconds)
#define SWITCH_DEBOUNCE_MS        25

// PS2 Controller timeout
#define PS2_ACTIVITY_TIMEOUT_MS   500   // Full system failsafe if no PS2 activity
#define PS2_ACTUATOR_TIMEOUT_MS   750   // Actuator hold mode timeout

// DAC fault escalation
#define DAC_I2C_FAIL_LIMIT        10    // Consecutive failures before ESTOP

// Actuator stall detection
#define STALL_TIMEOUT_MS          2000  // Time at high PWM with no movement
#define STALL_MIN_MOVEMENT        10.0f // Minimum pot change to not be "stalled"

// ============================================================================
// TRACTION CONTROL PARAMETERS
// ============================================================================

// DAC output range (12-bit: 0-4095)
#define THROTTLE_MIN              410   // ~10% - idle/neutral
#define THROTTLE_MAX              3685  // ~90% - full throttle
#define THROTTLE_NEUTRAL          THROTTLE_MIN

// Stick input
#define TRACTION_DEADBAND         10    // Stick values within ±10 of center = neutral
#define TRACTION_STICK            PSS_LY  // Left stick Y axis
#define INVERT_FORWARD            false   // Set true if stick is backwards

// Ramping (counts per second)
#define RAMP_UP_CPS               1200  // Acceleration rate
#define RAMP_DOWN_CPS             2000  // Deceleration rate
#define EBRAKE_DECEL_CPS          8000  // Emergency brake deceleration

// State machine timing
#define GATE_NEUTRAL_MS           1500  // Time at neutral before motion allowed
#define DIR_TOGGLE_COOLDOWN_MS    1200  // Cooldown between FWD<->REV changes
#define NEUTRAL_LOCK_MS           300   // Time stick must be neutral before direction change
#define EBRAKE_HOLD_MS            500   // Hold time after emergency brake

// ============================================================================
// BRAKE ACTUATOR PID PARAMETERS
// ============================================================================

#define PID_KP                    1.6f
#define PID_KI                    0.15f
#define PID_KD                    0.02f

#define POS_DEADBAND              8     // Position error deadband (pot counts)
#define PWM_MAX                   255   // Maximum PWM output
#define PWM_MIN_EFFECTIVE         35    // Minimum PWM that moves actuator
#define POT_SMOOTHING             6     // Exponential filter divisor

// Calibration defaults (pot counts) - will be overwritten by runtime calibration
#define CAL_MIN_DEFAULT           150   // Fully retracted
#define CAL_MAX_DEFAULT           900   // Fully extended

// Coordinated positions
#define BRAKE_RELEASE_POS         200   // Position when traction active
#define BRAKE_APPLY_POS           850   // Position for full brake

// ============================================================================
// STEERING PARAMETERS
// ============================================================================

// Input processing
#define STEER_DEADBAND            12    // Stick deadband (0-127 range)

// Step limits
#define STEER_LIMIT_STEPS         8000L // Soft limit ±steps from center
#define STEER_CENTER_BAND         10    // Steps considered "at center"

// Frequency limits (Hz)
#define STEER_HZ_MIN              30    // Minimum stepping frequency
#define STEER_HZ_MAX              2000  // Maximum stepping frequency

// Soft-start ramping (Hz per second)
#define STEER_RAMP_UP_HZPS        3000  // Acceleration
#define STEER_RAMP_DOWN_HZPS      6000  // Deceleration

// Response curve
// Set STEER_CURVE_USE_CUBIC to true for cubic blend, false for gamma curve
#define STEER_CURVE_USE_CUBIC     false
#define STEER_CURVE_GAMMA         2.4f  // Gamma exponent (>1 = softer near center)
#define STEER_CURVE_BLEND         0.6f  // Cubic blend factor (0-1)

// ============================================================================
// TIMER1 STEERING ISR CONFIGURATION
// ============================================================================
// Timer1 with prescaler 8 gives 0.5µs resolution (2MHz tick rate)
// OCR1A = (2,000,000 / target_Hz) / 2  (divide by 2 for toggle mode)
// 
// Examples:
//   2000 Hz -> OCR1A = 500
//   1000 Hz -> OCR1A = 1000
//   100 Hz  -> OCR1A = 10000
//   30 Hz   -> OCR1A = 33333

#define TIMER1_PRESCALER          8
#define TIMER1_TICK_RATE          (F_CPU / TIMER1_PRESCALER)  // 2,000,000 Hz

// ============================================================================
// LED BLINK RATES
// ============================================================================

#define BLINK_INTERVAL_MS         250   // Normal blink (2 Hz)
#define FAST_BLINK_MS             100   // Fast blink (5 Hz) for faults/ebrake

// ============================================================================
// DEBUG CONFIGURATION
// ============================================================================

#define DEBUG_ENABLED             true
#define DEBUG_BAUD                115200
#define DEBUG_PRINT_INTERVAL_MS   160   // Serial output rate

// Uncomment to enable verbose debug for specific subsystems
// #define DEBUG_TRACTION
// #define DEBUG_STEERING
// #define DEBUG_ACTUATOR
// #define DEBUG_SAFETY

#endif // CONFIG_H
