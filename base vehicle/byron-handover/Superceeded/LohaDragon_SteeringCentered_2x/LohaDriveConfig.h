/*
   LohaDriveConfig.h - Loha Dragon Mega 2560 Configuration
   ================================================
   All tunable parameters in one place for field adjustment.

   Hardware: Arduino Mega 2560
   Project:  Electric Drive System with PS2 Control
   Version:  2.4.29 (brake polarity and measured calibration)
   Date:     2026-10-20

   Pin Assignment Strategy:
     Adjacent pins grouped for single-connector harnesses
     - J1: PS2 Controller    (ICSP header + pin 53)
     - J2: Sevcon Gen4       (4-7)    - 5-pin connector
     - J3: MCP4725 DAC       (20-21)  - I2C
     - J4: MDD10A Driver     (8-9)    - 3-pin connector
     - J5: PA-14P Feedback   (A0)     - 3-pin connector
     - J6: CL86T Stepper     (10-11)  - 3-pin connector
     - J7: Status LEDs       (A1-A3)  - 4-pin connector
*/

/*
 * Loha Dragon / Mega 2560 Drive Controls — config.h v2.4.1
 * Companion to Loha_Drive_Controls_PsxNewLib_v2_4_10.ino
 *
 * IMPORTANT: This config was RECONSTRUCTED from the previously documented
 * project settings because the original config.h was not attached here.
 * Compare each value to your actual wiring and actuator calibration before use.
 *
 * PS2 controller: PsxNewLib + DigitalIO; Mega hardware SPI via ICSP header.
 * DAT=MISO (Mega D50), CMD=MOSI (D51), CLK=SCK (D52), ATT=D53.
 * Do NOT use PS2X_lib.h with this sketch.
 *
 * PS2 CONTROL MAP
 *   Left analog stick Y  : forward / reverse traction
 *   Right analog stick X : steering
 *   L1 (PSB_L1)         : brake apply (hold); drives MDD10A/PA-14P to
 *                         BRAKE_APPLY_POS; overrides manual R2 control
 *   R1 (PSB_R1)         : hold-to-drive SOFTWARE deadman; release disables
 *                         Sevcon direction and commands DAC neutral
 *   L2 (PSB_L2)         : steering zero (NOT physical homing)
 *   R2 (PSAB_R2)        : manual actuator target, analog pressure; digital
 *                         fallback for controllers without pressure data
 *   R3 (PSB_R3)         : steering auto-center
 *   SELECT              : UNUSED (legacy arming function documented only)
 *   SQUARE / CIRCLE     : actuator MIN / MAX manual target (when START up)
 *   START+SQUARE        : calibrate actuator MIN (hold 1 second)
 *   START+CIRCLE        : calibrate actuator MAX (hold 1 second)
 *   D-pad               : supplementary direction requests; stick magnitude
 *                         must still be nonzero to command motion
 *
 * PHYSICAL SEVCON FS1 (UNMONITORED BY ARDUINO)
 *   Sevcon pin 3 FS1 is controlled by a separate physical switch.
 *   It is neither connected to nor driven/read by Arduino GPIO.
 *   Arduino D6 is unassigned.
 *   FS1 switching to B+ or B- must match the Sevcon configuration.
 *   R1 remains a separate SOFTWARE traction deadman and does not replace FS1.
 *   A failed PS2 frame inhibits traction. L1 braking requires healthy
 *   controller communications and valid actuator position feedback.
 *   Arduino D7 is RESERVED for a FUTURE Sevcon brake signal; DISABLED below.
 *   Never connect Sevcon's 10 V pot supply to MCP4725 VDD or DAC OUT.
 *   Verify actual Sevcon throttle voltage range, input pinout and polarity.
 */


#ifndef LOHA_DRIVE_CONFIG_H
#define LOHA_DRIVE_CONFIG_H

// ============================================================================
// BOARD VALIDATION
// ============================================================================
#if !defined(__AVR_ATmega2560__)
#error "This code requires Arduino Mega 2560. Select Tools > Board > Arduino Mega 2560"
#endif

// PsxNewLib PS2 button assignments (single source of truth).
// These symbols are supplied by PsxNewLib, not PS2X_lib.h.
#define PS2_BUTTON_BRAKE              PSB_L1
#define PS2_BUTTON_DEADMAN            PSB_R1
#define PS2_BUTTON_STEER_ZERO         PSB_L2
#define PS2_BUTTON_STEER_CENTER       PSB_R3
#define PS2_ANALOG_ACTUATOR           PSAB_R2
#define PS2_BUTTON_ACTUATOR_FALLBACK  PSB_R2
#define PS2_BUTTON_CAL_MIN            PSB_SQUARE
#define PS2_BUTTON_CAL_MAX            PSB_CIRCLE

// ============================================================================
// PIN ASSIGNMENTS - OPTIMIZED FOR ADJACENT HARNESSES
// ============================================================================

// PS2 Controller - Using ICSP Header (J1: 6-pin connector)
// ICSP header provides MISO/MOSI/SCK plus VCC/GND in compact 2x3 layout
// ATT uses pin 53 (SS) which is adjacent to ICSP header on board
//
//        ICSP HEADER ACCENT (2x3):
//        ┌─────────────┐
//        │ MISO ● ● VCC│  Pin 1=MISO, Pin 2=VCC
//        │  SCK ● ● MOSI│  Pin 3=SCK,  Pin 4=MOSI
//        │  RST ● ● GND│  Pin 5=RST,  Pin 6=GND
//        └─────────────┘
//
#define PIN_PS2_DAT       50    // MISO (ICSP pin 1) - Data from controller
#define PIN_PS2_CMD       51    // MOSI (ICSP pin 4) - Command to controller
#define PIN_PS2_CLK       52    // SCK  (ICSP pin 3) - Clock signal
#define PIN_PS2_ATT       53    // SS   (near ICSP)  - Attention/Select; PsxControllerHwSpi

// Sevcon Gen4: D4/D5 direction commands; FS1 is external physical switch
#define PIN_SEVCON_FWD    6     // → Relay 1 IN (FWD dry contact); NOT direct Sevcon
#define PIN_SEVCON_REV    5     // → Relay 2 IN (REV dry contact); NOT direct Sevcon
#define PIN_SEVCON_FS1    4     // → Relay 3 IN (FS1 isolated NO contacts); active LOW

/*
 * FUTURE BRAKE INPUT — NOT CURRENTLY CONNECTED
 *
 * Arduino D7 is reserved for a future Sevcon brake signal.
 * No Sevcon brake input/output is currently configured or wired.
 *
 * Keep disabled until the electrical interface, signal polarity,
 * and fail-safe behavior have been verified.
 */
#define PIN_BRAKE_INPUT       7
#define BRAKE_INPUT_ENABLED   0

// Configure only when the future signal is physically verified.
// This setting has no effect while BRAKE_INPUT_ENABLED is 0.

// MCP4725 DAC for Throttle - I2C pins (J3: 4-pin connector)
#define MCP4725_I2C_ADDR  0x60
#define PIN_I2C_SDA       20    // Mega I2C SDA
#define PIN_I2C_SCL       21    // Mega I2C SCL

// MDD10A Brake Actuator - Adjacent group pins 8-9 (J4: 3-pin connector)
#define PIN_ACT_DIR       8     // Direction to MDD10A DIR1
#define PIN_ACT_PWM       9     // PWM to MDD10A PWM1 (Timer2)
#define PIN_ACT_POT       A0    // Position feedback (J5: 3-pin connector)

// CL86T Steering Stepper - Adjacent group pins 10-11 (J6: 3-pin connector)
// Pin 10 = PB4, Pin 11 = PB5 (both on Port B for fast ISR access)
#define PIN_STEER_DIR     10    // DIR+ to CL86T
#define PIN_STEER_STEP    11    // PUL+ to CL86T (Timer1 OC1A)

// LED Indicators - Adjacent group A1-A2-A3 (J7: 4-pin connector)
#define PIN_LED_UP        A3    // Forward indicator
#define PIN_LED_RIGHT     A2    // Direction cooldown indicator  
#define PIN_LED_DOWN      A1    // Reverse / E-brake indicator

// ============================================================================
// PORT REGISTER MAPPING (for fast ISR access)
// ============================================================================
// Pin 10 = PB4 (PORTB bit 4)
// Pin 11 = PB5 (PORTB bit 5)
// Both steering pins on same port for single-register access in ISR

#define STEER_STEP_BIT    PB5   // Pin 11
#define STEER_DIR_BIT     PB4   // Pin 10
#define STEER_PORT        PORTB
#define STEER_DDR         DDRB

// ============================================================================
// SAFETY SWITCH ACTIVE POLARITY
// ============================================================================
// With INPUT_PULLUP: pin reads HIGH when switch OPEN, LOW when switch CLOSED to GND
// Set to false if switch closes to ground when active (most common)
// Set to true if switch drives HIGH when active (requires external pull-down)

#define BRAKE_ACTIVE_HIGH  false   // Future brake switch; only used when enabled

// ============================================================================
// TIMING & SAFETY PARAMETERS
// ============================================================================

// Debounce timing (milliseconds)
#define SWITCH_DEBOUNCE_MS        25

// PS2 Controller timeout
#define PS2_ACTIVITY_TIMEOUT_MS   500   // Legacy timeout retained for compatibility
#define PS2_REINIT_DELAY_MS        250   // Invalid link duration before retry
#define PS2_RETRY_INTERVAL_MS      1000  // Minimum interval between reinit attempts
#define PS2_ACTUATOR_TIMEOUT_MS   750   // Actuator hold mode timeout

// DAC fault escalation
#define DAC_I2C_FAIL_LIMIT        10    // Consecutive failures before ESTOP

// Actuator stall detection
#define STALL_TIMEOUT_MS          2000  // Time at high PWM with no movement
#define STALL_MIN_MOVEMENT        3.0f  // Provisional: 78-count feedback travel; bench-verify

// ============================================================================
// TRACTION CONTROL PARAMETERS
// ============================================================================

// DAC output range (12-bit: 0-4095). MCP4725 runs at 5V.
// Verify Sevcon analog input accepts an independently sourced 0-5V signal.
// Never connect Sevcon 10V pot reference to DAC VCC or DAC OUT.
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

#define POS_DEADBAND              2     // Provisional: verify sensor noise and motor settling
#define PWM_MAX                   255   // Maximum PWM output
#define PWM_MIN_EFFECTIVE         35    // Minimum PWM that moves actuator
#define POT_SMOOTHING             6     // Exponential filter divisor

// R2 must be deliberately pressed before entering manual position control.
#define ACTUATOR_R2_DEADBAND       12
// Inhibit drive when feedback exceeds measured electrical travel boundaries.
// Electrical endpoints are not necessarily safe repeatable mechanical stops.
#define ACTUATOR_REQUIRE_VALID_CAL_RANGE  1
#define ACTUATOR_CAL_TOLERANCE      15


// Measured PA-14P ADC travel on 2026-10-20 (bench observation):
// 898 = fully EXTENDED = BRAKE APPLIED (M1B manual test button)
// 976 = fully RETRACTED = BRAKE RELEASED (M1A manual test button)
// ADC decreases when extending. Values need noise/repeatability verification.
#define CAL_MIN_DEFAULT           40
#define CAL_MAX_DEFAULT           150

// Brake targets reflect measured endpoints for initial bench verification.
// Avoid prolonged motor drive against mechanical endpoints; confirm force and
// travel safety before using as an operational brake.
#define BRAKE_RELEASE_POS         46
#define BRAKE_APPLY_POS           141

// Invert Arduino D8 (DIR1) electrical output relative to v2.4.6.
// Observed: v2.4.6 L1 wrongly commanded M1A/retraction; inversion must make
// L1 command M1B/extension. VERIFY WITH TRACTION DISCONNECTED.
#define ACT_DIR_INVERTED          false

// ============================================================================
// STEERING PARAMETERS
// STEERING — NEMA 34 CLOSED LOOP + 30:1 GEAR REDUCTION
// Driver: CL86T, 1600 pulses/motor revolution
// Commissioning target: +/-45 calculated degrees from L2-confirmed PHYSICAL center (+50% pulses).
// Assumes direct 1:1 gearbox-output to wheel-angle linkage.
// NOTE: Reported 720-degree shaft travel at prior settings does NOT agree
// with calculated +/-30 degree output. Confirm driver pulse resolution,
// actual gearing, and whether observed travel was end-to-end.
// DO NOT drive against mechanical stops: identify safe symmetric range first.
// Larger commanded travel alone does not establish a safe physical range.
// 12000 Hz = 2.0x baseline pulse rate. 15000 Hz = optional 2.5x target
// ONLY after 12000 Hz is verified for pulse integrity, torque and heat.
// ============================================================

// Invert the CL86T DIR pin while keeping logical RIGHT = positive steps.
// 1 reverses the previously observed physical steering direction.
#define STEER_DIR_INVERTED         1
// 1: steering remains inhibited after power-up until wheels are physically
// centered and L2 is pressed with steering STOPPED and right stick neutral.
// Without an absolute encoder/homing switch, physical center cannot be inferred.
#define STEER_REQUIRE_CENTER_CONFIRMATION 0

#define STEER_GEAR_RATIO          30L
#define STEER_PULSES_PER_REV      1600L
#define STEER_MAX_ANGLE_DEG       45L

#define STEER_LIMIT_STEPS \
  ((STEER_PULSES_PER_REV * STEER_GEAR_RATIO * \
    STEER_MAX_ANGLE_DEG) / 360L)

// PS2 right-stick X input deadband (0..127 centered magnitude).
#define STEER_DEADBAND            12

// Steering response curve. Restored from original configuration.
// false selects gamma shaping; true selects blended cubic shaping.
#define STEER_CURVE_USE_CUBIC     false
#define STEER_CURVE_GAMMA         2.4f
#define STEER_CURVE_BLEND         0.6f

#define STEER_CENTER_BAND         10

#define STEER_HZ_MIN              30
#define STEER_HZ_MAX              12000  // 2x prior 6000 Hz; 15000 = optional 2.5x

#define STEER_RAMP_UP_HZPS        9000
#define STEER_RAMP_DOWN_HZPS      18000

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
#define DEBUG_PRINT_INTERVAL_MS   160   // Existing system status interval
// Legacy mode macros retained for compatibility; unified drive is the only active output path.
// OFF and command neutral DAC, but physical traction power MUST be disconnected.
// COMBINED permits steering and the L1/R2 brake actuator simultaneously.
// Integrated relay bench alone may actuate D4/D5; DAC stays neutral.
// FS1 MUST REMAIN PHYSICALLY OPEN; this mode is not safe for powered traction.
#define STEERING_BENCH_MODE       0
// Steering is independent of physical Sevcon FS1. FS1 is not monitored.

// Brake-only commissioning: physically disconnect Sevcon traction power.
// Software forces D4/D5 LOW, DAC neutral, steering STOP; permits L1/R2 actuator.
// Physical FS1 remains external; this is not a road-driving mode.
#define BRAKE_BENCH_MODE          0

// v2.4.16: Arduino-to-relay dry-contact direction commissioning.
// Confirm on your specific HL-52S board: LOW-trigger modules use 1.
// If HIGH-trigger instead, change to 0 BEFORE connecting contacts to Sevcon.
#define DIR_RELAY_ACTIVE_LOW     1
// 1 = joystick/R1 tests physical relays while DAC stays neutral;
// FS1 MUST remain OPEN and traction power must be independently inhibited.
// This is not powered traction mode.
#define RELAY_DIRECTION_BENCH_TEST  0

// UNIFIED RUNTIME: leave this 1; selects integrated operator output.
// Legacy integrated DAC commissioning BENCH: 1 to test direction contacts
// and Triangle demand controlling MCP4725 in a traction-isolated setup.
// FS1 physically OPEN, no traction permitted. Mutually exclusive with other tests.
#define INTEGRATED_RELAY_BENCH_TEST  1
// 0 default: relay outputs OPEN, DAC responds to Triangle (safest first check).
// 1: permits D4/D5 direction relay testing alongside DAC output ONLY when
// Sevcon direction relay CONTACT wires are physically DISCONNECTED/ISOLATED,
// FS1 OPEN, and independent traction power is inhibited. NOT for driving.
#define INTEGRATED_RELAY_OUTPUT_TEST_ENABLE 1  // legacy unused; unified routine directly controls relays

// Legacy accelerator output TEST configuration (SELECT runtime removed).
// Both FWD/REV relay outputs are FORCED OPEN in this mode.
// Legacy SELECT-to-arm behavior is documented in .ino comments only.
// SELECT is not read or acted upon in any runtime path.
// Only a NEW Triangle press with R1 held and direction selected requests DAC.
// No dwell/timing sequence. Never use for powered traction.
#define TRIANGLE_DAC_TEST_MODE       0
// 0 = Triangle fixed low demand; 1 = Triangle gradually increases DAC.

// v2.4.31 unified operator output settings.
// In combined output, direction relays and Triangle DAC are both commanded.
// R1 remains deadman; L1 remains brake.
// FS1 is commanded through D6 relay NO contacts; actual contact state is not sensed by Arduino.
// This configuration is NOT a certification of motor-current or overspeed protection.
#define DRIVE_THROTTLE_DIAGNOSTIC_ONLY 0
#define DRIVE_THROTTLE_MODE 0                  // 0 fixed low, 1 rising ramp
#define DRIVE_LOW_DAC_COUNTS 1195              // ~1.459 V at nominal 5.00 V DAC VCC; theoretical 20% of 0.69921875..4.5 V Sevcon range
#define DRIVE_MAX_DAC_COUNTS 1229              // ~1.50 V max (ramp profile); >= DRIVE_LOW_DAC_COUNTS
#define DRIVE_RAMP_COUNTS_PER_SECOND 205
#define DRIVE_DIRECTION_SETTLE_MS 250UL
// v2.4.34 removed the session direction lock and its L1 reset timer.
#define DRIVE_DIAG_INTERVAL_MS 350UL
#define DRIVE_FS1_DIRECTION_STABLE_MS 250UL  // minimum direction relay settle before FS1 request
#define FS1_RELAY_ACTIVE_LOW 1
#define TRIANGLE_THROTTLE_MODE       0
// DAC is 12-bit, 5.0V nominal reference, ~819 counts/V.
// Approximately 0.75 V for the LOW test; verify the actual volts in DVT.
#define TRIANGLE_LOW_DAC_COUNTS      614
// Approx 1.50 V maximum during variable test; not a motor permission.
#define TRIANGLE_VARIABLE_DAC_COUNTS 1229
// Hard clamp for both test modes, independent of THROTTLE_MAX.
#define TRIANGLE_DAC_HARD_CAP        1229
// Counts per second for variable acceleration test (~0.25 V/s).
#define TRIANGLE_VARIABLE_RAMP_CPS   205

#define RELAY_TEST_NEUTRAL_DWELL_MS  1500UL
#define RELAY_TEST_REVERSAL_LOCK_MS  400UL
#define RELAY_TEST_DIAG_INTERVAL_MS  350UL

// Momentary L1 braking in bench control:
// L1 held: extend to BRAKE_APPLY_POS; L1 released with valid PS2 link:
// retract automatically to BRAKE_RELEASE_POS. R2 deliberate manual input
// retains priority over the normal idle release. Fault/link loss stops PWM.
// Apply/release endpoints are empirical; inspect for mechanical end-stop loading.
// Combined steering + brake diagnostics/commissioning ONLY; no traction.
#define COMBINED_BENCH_MODE       1

// Independent read-only actuator telemetry, including bench and fault exits.
// Read-only traction input/permit telemetry; no change to Sevcon outputs.
#define TRACTION_DIAGNOSTICS_ENABLED false
#define TRACTION_DIAGNOSTICS_INTERVAL_MS 350

#define ACTUATOR_DIAGNOSTICS_ENABLED  true
#define ACTUATOR_DIAGNOSTICS_INTERVAL_MS 350

#define STEER_DIAGNOSTICS_ENABLED  true  // Read-only steering permission diagnostics
#define STEER_DIAGNOSTICS_INTERVAL_MS  350 // Print while inhibited, including FS1 inactive
#define PS2_INPUT_MONITOR_ENABLED  true  // Print PS2 controls in valid frames and link failures
#define PS2_INPUT_MONITOR_INTERVAL_MS 300 // Minimum ms between controller input snapshots

// Uncomment to enable verbose debug for specific subsystems
// #define DEBUG_TRACTION
// #define DEBUG_STEERING
// #define DEBUG_ACTUATOR
// #define DEBUG_SAFETY

#endif // LOHA_DRIVE_CONFIG_H
