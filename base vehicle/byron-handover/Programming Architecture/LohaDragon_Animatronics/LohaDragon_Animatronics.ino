/*****************************************************************************************
 * LohaDragon_Animatronics.ino - v2.1.0
 * Arduino Mega 2560 + PS2 Wireless Controller #2
 *
 * Changes from v2.0.0:
 * - Rec #1: CL86T ALM fault monitoring + ENA hard-disable
 * - Rec #3: CL86T DIR setup time enforcement in StepperAxis
 * - Rec #4: Per-axis feedback calibration constants
 * - Rec #5: Serial diagnostics with toggle combo
 * - Rec #6: Inter-Mega e-stop output driven on fault/lockout
 * - Rec #7: PI controller with anti-windup in ActuatorLinear
 * - Feedback fault detection propagated to SafetyManager
 *
 * Dependencies:
 * - PS2X_lib (PS2X) library
 *****************************************************************************************/

#include <Arduino.h>
#include "LD_Config.h"
#include "Utils.h"
#include "ControlModel.h"
#include "InputPS2.h"
#include "Safety.h"
#include "ActuatorLinear.h"
#include "StepperAxis.h"
#include "RelayManager.h"
#include "Sequencer.h"
#if USE_SERIAL_DIAG
  #include "Diagnostics.h"
#endif

// ======================= Global objects ============================
InputPS2        g_ps2;
SafetyManager   g_safety;

// Rec #4: Per-axis calibrated feedback ranges passed to constructor
ActuatorLinear  g_neckA("NeckA", NECK_A_PWM_PIN, NECK_A_DIR_PIN, NECK_A_FB_PIN,
                         NECK_A_FB_MIN, NECK_A_FB_MAX);
ActuatorLinear  g_neckB("NeckB", NECK_B_PWM_PIN, NECK_B_DIR_PIN, NECK_B_FB_PIN,
                         NECK_B_FB_MIN, NECK_B_FB_MAX);
ActuatorLinear  g_neckC("NeckC", NECK_C_PWM_PIN, NECK_C_DIR_PIN, NECK_C_FB_PIN,
                         NECK_C_FB_MIN, NECK_C_FB_MAX);

StepperAxis     g_neckD("NeckD", NECK_D_STEP_PIN, NECK_D_DIR_PIN);
StepperAxis     g_neckE("NeckE", NECK_E_STEP_PIN, NECK_E_DIR_PIN);

#if USE_TAIL_ZONE
ActuatorLinear  g_tailExt("TailExt", TAIL_EXT_PWM_PIN, TAIL_EXT_DIR_PIN, TAIL_EXT_FB_PIN,
                           TAIL_EXT_FB_MIN, TAIL_EXT_FB_MAX);
#endif

RelayManager    g_relays;
Sequencer       g_seq;

#if USE_SERIAL_DIAG
Diagnostics     g_diag;
#endif

// Control state
SystemState     g_state = SystemState::BOOT;
ControlPage     g_page  = ControlPage::PAGE_NECK;
bool            g_overlayEnabled = false;

// Targets (the only "truth" that actuators follow)
Targets         g_targets;
Targets         g_neutralTargets;

// Timing
static uint32_t g_lastLoopUs = 0;
static uint32_t g_lastSeqUs  = 0;

// ====================== Forward declarations =======================
static void enterState(SystemState s);
static void handleStateMachine(const InputSnapshot& in, uint32_t nowMs);
static void updatePageAndToggles(const InputSnapshot& in);
static void applyMixer(const InputSnapshot& in, uint32_t nowMs);
static void applyManualNeck(const InputSnapshot& in);
static void applyManualTail(const InputSnapshot& in);
static void applyManualEffects(const InputSnapshot& in, uint32_t nowMs);
static void applyPresetsAndInstantActions(const InputSnapshot& in);
static void applySequenceOverlay(uint32_t nowMs);
static void pushTargetsToHardware(uint32_t nowUs, uint32_t nowMs);
static void stopAllOutputs();
static void checkFeedbackFaults();

// ============================== setup ==============================
void setup() {
  Serial.begin(115200);
  delay(100);

  // Relays
  g_relays.begin();
  g_relays.registerRelay(RelayId::HORN, RELAY_HORN_PIN, /*activeHigh=*/true);
  g_relays.registerRelay(RelayId::SMOKE, RELAY_SMOKE_PIN, /*activeHigh=*/true);

#if USE_TAIL_ZONE
  g_relays.registerRelay(RelayId::TAIL_END_1, TAIL_END_RELAY1_PIN, true);
  g_relays.registerRelay(RelayId::TAIL_END_2, TAIL_END_RELAY2_PIN, true);

  pinMode(TAIL_HYD_UP_PIN, OUTPUT);
  pinMode(TAIL_HYD_DOWN_PIN, OUTPUT);
  digitalWrite(TAIL_HYD_UP_PIN, LOW);
  digitalWrite(TAIL_HYD_DOWN_PIN, LOW);
#endif

  pinMode(TORSO_HYD_PIN, OUTPUT);
  digitalWrite(TORSO_HYD_PIN, LOW);

  // Rec #1 + #6: Safety manager initializes e-stop I/O, ALM pins, ENA pins
  g_safety.begin();

  // Actuators
  g_neckA.begin();
  g_neckB.begin();
  g_neckC.begin();
  g_neckD.begin();
  g_neckE.begin();

#if USE_TAIL_ZONE
  g_tailExt.begin();
#endif

  // PS2
  g_ps2.begin(PS2_CLK_PIN, PS2_CMD_PIN, PS2_ATT_PIN, PS2_DAT_PIN);

  // Neutral targets
  g_neutralTargets = Targets::neutralDefaults();
  g_targets = g_neutralTargets;

  // Sequencer
  g_seq.begin();

#if USE_SERIAL_DIAG
  g_diag.begin();
#endif

  enterState(SystemState::BOOT);
}

// =============================== loop ==============================
void loop() {
  const uint32_t nowUs = micros();
  const uint32_t nowMs = millis();

  // Fixed-rate control loop
  const uint32_t loopPeriodUs = (uint32_t)(1000000UL / LOOP_HZ);
  if ((uint32_t)(nowUs - g_lastLoopUs) < loopPeriodUs) {
    // Still run stepper ticking between control frames for pulse continuity
    g_neckD.tick(nowUs);
    g_neckE.tick(nowUs);
#if USE_TAIL_ZONE
    g_tailExt.tick(nowMs);
#endif
    return;
  }
  g_lastLoopUs = nowUs;

  // Input update
  InputSnapshot in = g_ps2.poll(nowMs);

  // Propagate PS2 link status to safety manager
  bool linkOk = g_ps2.linkOk(nowMs);
  g_safety.setPs2LinkOk(linkOk);
  if (!linkOk) {
    g_safety.latchFault(FaultCode::PS2_TIMEOUT);
  }

  // Safety update (hardwired e-stop + CL86T ALM)
  g_safety.update(in, nowMs);

  // Check actuator feedback faults and propagate
  checkFeedbackFaults();

#if USE_SERIAL_DIAG
  // Rec #5: Check diagnostics toggle (SELECT held + START pressed)
  g_diag.checkToggle(in.selectHeld, in.startPressed);
#endif

  // State machine
  handleStateMachine(in, nowMs);

  // Update outputs
  pushTargetsToHardware(nowUs, nowMs);

#if USE_SERIAL_DIAG
  // Rec #5: Periodic diagnostics dump
  g_diag.print(nowMs, g_state, g_page, g_overlayEnabled, g_safety,
               g_neckA, g_neckB, g_neckC, g_neckD, g_neckE,
#if USE_TAIL_ZONE
               g_tailExt,
#endif
               g_targets);
#endif
}

// ======================= Feedback fault check ======================
static void checkFeedbackFaults() {
  // If any actuator reports out-of-range feedback, latch a safety fault
  if (!g_neckA.feedbackOk() || !g_neckB.feedbackOk() || !g_neckC.feedbackOk()) {
    g_safety.latchFault(FaultCode::FB_RANGE);
  }
#if USE_TAIL_ZONE
  if (!g_tailExt.feedbackOk()) {
    g_safety.latchFault(FaultCode::FB_RANGE);
  }
#endif
}

// ========================= State machine ===========================
static void enterState(SystemState s) {
  g_state = s;

  switch (g_state) {
    case SystemState::BOOT:
      stopAllOutputs();
      g_targets = g_neutralTargets;
      g_safety.setEstopOutput(true);       // Rec #6: assert e-stop during boot
      g_safety.setStepperEnable(false);    // Rec #1: drivers disabled at boot
      g_state = SystemState::SAFE_LOCKOUT;
      break;

    case SystemState::SAFE_LOCKOUT:
      stopAllOutputs();
      g_targets = g_neutralTargets;
      g_seq.stop();
      g_safety.setEstopOutput(true);       // Rec #6: assert e-stop in lockout
      g_safety.setStepperEnable(false);    // Rec #1: disable steppers
      break;

    case SystemState::MANUAL:
      g_safety.setEstopOutput(false);      // Rec #6: de-assert e-stop
      g_safety.setStepperEnable(true);     // Rec #1: enable steppers
      break;

    case SystemState::FAULT:
      stopAllOutputs();
      g_seq.stop();
      g_safety.setEstopOutput(true);       // Rec #6: assert e-stop on fault
      g_safety.setStepperEnable(false);    // Rec #1: hard-disable steppers
      break;
  }
}

static void handleStateMachine(const InputSnapshot& in, uint32_t nowMs) {
  // Global transitions: PS2 lost or hard E-stop
  if (!g_safety.ps2LinkOk() || g_safety.hardEstopActive()) {
    if (g_state != SystemState::SAFE_LOCKOUT) {
      enterState(SystemState::SAFE_LOCKOUT);
    }
    return;
  }

  // START long-press => E-stop
  if (in.startHeldMs >= 1500) {
    enterState(SystemState::SAFE_LOCKOUT);
    return;
  }

  // Fault latch
  if (g_safety.faultLatched()) {
    if (g_state != SystemState::FAULT) {
      enterState(SystemState::FAULT);
    }
  }

  switch (g_state) {
    case SystemState::SAFE_LOCKOUT:
      if (in.startPressed) {
        g_safety.tryClearFaults(nowMs);
        if (!g_safety.faultLatched()) {
          // Also clear actuator feedback fault latches so they can retry
          g_neckA.clearFbFault();
          g_neckB.clearFbFault();
          g_neckC.clearFbFault();
#if USE_TAIL_ZONE
          g_tailExt.clearFbFault();
#endif
          enterState(SystemState::MANUAL);
        }
      }
      break;

    case SystemState::FAULT:
      if (in.startPressed) {
        g_safety.tryClearFaults(nowMs);
        enterState(SystemState::SAFE_LOCKOUT);
      }
      break;

    case SystemState::MANUAL: {
      updatePageAndToggles(in);

      if (in.crossPressed) {
        g_targets = g_neutralTargets;
        g_seq.stop();
      }

      applyPresetsAndInstantActions(in);
      applyMixer(in, nowMs);

#if USE_SEQUENCE_OVERLAY
      if (g_overlayEnabled) {
        applySequenceOverlay(nowMs);
      }
#endif

#if USE_DEADMAN
      if (!in.deadmanHeld) {
        if (DEADMAN_RELEASE_BEHAVIOR_ABORT_TO_NEUTRAL) {
          g_seq.stop();
          g_targets = Targets::rampToward(g_targets, g_neutralTargets, 0.15f);
        }
      }
#endif
    } break;

    case SystemState::BOOT:
    default:
      enterState(SystemState::SAFE_LOCKOUT);
      break;
  }
}

// ====================== Pages & Toggles ============================
static void updatePageAndToggles(const InputSnapshot& in) {
  // Overlay toggle (SELECT alone, not during diag toggle)
  if (in.selectPressed && !in.startPressed) {
    g_overlayEnabled = !g_overlayEnabled;
  }

  // Page change: hold SELECT + Dpad Left/Right
  if (in.selectHeld && (in.dpadLeftPressed || in.dpadRightPressed)) {
    int delta = in.dpadRightPressed ? +1 : -1;
    g_page = (ControlPage)wrapInt((int)g_page + delta, 0, (int)ControlPage::PAGE_COUNT - 1);
  }
}

// ====================== Mixer: manual mapping ======================
static void applyMixer(const InputSnapshot& in, uint32_t nowMs) {
  switch (g_page) {
    case ControlPage::PAGE_NECK:   applyManualNeck(in); break;
    case ControlPage::PAGE_TAIL:   applyManualTail(in); break;
    case ControlPage::PAGE_EFFECTS:applyManualEffects(in, nowMs); break;
    default: break;
  }

  // Universal effects on any page
  applyManualEffects(in, nowMs);
}

static void applyManualNeck(const InputSnapshot& in) {
  float speedScale = 1.0f;
  if (in.fineHeld) speedScale *= 0.35f;
  speedScale *= (0.6f + 0.4f * in.r2);
  speedScale *= (1.0f - 0.5f * in.l2);

  const float pitchCmd = -in.ly;
  const float heaveCmd = -in.ry;
  const float yawCmd   =  in.lx;

  const float a = 1.0f * pitchCmd + 0.6f * heaveCmd;
  const float b = 0.7f * pitchCmd + 0.6f * heaveCmd;
  const float c = 0.4f * pitchCmd + 0.6f * heaveCmd;

  g_targets.neckA_pos = clamp01(g_targets.neckA_pos + a * 0.010f);
  g_targets.neckB_pos = clamp01(g_targets.neckB_pos + b * 0.010f);
  g_targets.neckC_pos = clamp01(g_targets.neckC_pos + c * 0.010f);

  g_targets.neckD_rate = yawCmd * STEPPER_RATE_MAX_STEPS_S * speedScale;
  g_targets.neckE_rate = yawCmd * (STEPPER_RATE_MAX_STEPS_S * 0.6f) * speedScale;

  // Nudges (Dpad) with bounded trim
  if (in.dpadUpPressed)    g_targets.neckPitchTrim += 0.02f;
  if (in.dpadDownPressed)  g_targets.neckPitchTrim -= 0.02f;
  if (in.dpadLeftPressed)  g_targets.neckYawTrim   -= 0.02f;
  if (in.dpadRightPressed) g_targets.neckYawTrim   += 0.02f;

  // Clamp trims to prevent unbounded accumulation
  g_targets.neckPitchTrim = clampf(g_targets.neckPitchTrim, -0.15f, +0.15f);
  g_targets.neckYawTrim   = clampf(g_targets.neckYawTrim,   -0.15f, +0.15f);

  // Apply trims
  g_targets.neckA_pos = clamp01(g_targets.neckA_pos + g_targets.neckPitchTrim * 0.01f);
  g_targets.neckB_pos = clamp01(g_targets.neckB_pos + g_targets.neckPitchTrim * 0.01f);
  g_targets.neckC_pos = clamp01(g_targets.neckC_pos + g_targets.neckPitchTrim * 0.01f);
  g_targets.neckD_rate += g_targets.neckYawTrim * 300.0f;
}

static void applyManualTail(const InputSnapshot& in) {
#if !USE_TAIL_ZONE
  (void)in;
#else
  const float extCmd = -in.ly;
  g_targets.tailExt_pos = clamp01(g_targets.tailExt_pos + extCmd * 0.010f);

  g_targets.tailHydUp   = (in.ry >  0.25f);
  g_targets.tailHydDown = (in.ry < -0.25f);

  if (in.lx > 0.25f)       g_targets.tailEndDir = TailEndDir::DIR_1;
  else if (in.lx < -0.25f) g_targets.tailEndDir = TailEndDir::DIR_2;
  else                      g_targets.tailEndDir = TailEndDir::STOP;

  if (in.dpadUpPressed)   g_targets.tailExt_pos = clamp01(g_targets.tailExt_pos + 0.03f);
  if (in.dpadDownPressed) g_targets.tailExt_pos = clamp01(g_targets.tailExt_pos - 0.03f);
#endif
}

static void applyManualEffects(const InputSnapshot& in, uint32_t nowMs) {
  if (in.r3Held) g_relays.set(RelayId::HORN, true, nowMs);
  else           g_relays.set(RelayId::HORN, false, nowMs);

  if (in.l3Pressed) {
    g_relays.toggleWithTimeout(RelayId::SMOKE, nowMs, SMOKE_MAX_ON_MS);
  }
}

// ==================== Presets & sequences ===========================
static void applyPresetsAndInstantActions(const InputSnapshot& in) {
  if (in.trianglePressed) {
    if (g_page == ControlPage::PAGE_TAIL) {
      g_targets.tailHydUp = true;
      g_targets.tailHydDown = false;
      g_targets.tailExt_pos = 0.85f;
    } else {
      g_targets.neckA_pos = 0.80f;
      g_targets.neckB_pos = 0.70f;
      g_targets.neckC_pos = 0.60f;
    }
  }

  if (in.circlePressed) {
    if (g_page == ControlPage::PAGE_TAIL) {
      g_targets.tailHydUp = false;
      g_targets.tailHydDown = true;
      g_targets.tailExt_pos = 0.15f;
    } else {
      g_targets.neckA_pos = 0.35f;
      g_targets.neckB_pos = 0.30f;
      g_targets.neckC_pos = 0.25f;
    }
  }

  if (in.squarePressed) {
#if USE_SEQUENCE_OVERLAY
    if (g_overlayEnabled) {
      if (g_page == ControlPage::PAGE_TAIL) g_seq.start(SequenceId::TAIL_WHIP);
      else                                 g_seq.start(SequenceId::ROAR);
    }
#endif
  }
}

static void applySequenceOverlay(uint32_t nowMs) {
  if (!g_seq.active()) return;

  SequenceOutput so;
  if (!g_seq.tick(nowMs, so)) return;

  g_targets = Targets::blend(g_targets, so.targets, so.blend);

  for (int i = 0; i < (int)RelayId::COUNT; i++) {
    if (so.relayMaskOn & (1UL << i))  g_relays.set((RelayId)i, true, nowMs);
    if (so.relayMaskOff & (1UL << i)) g_relays.set((RelayId)i, false, nowMs);
  }
}

// ==================== Output application ===========================
static void pushTargetsToHardware(uint32_t nowUs, uint32_t nowMs) {
  const bool motionAllowed =
    (g_state == SystemState::MANUAL) &&
    !g_safety.faultLatched() &&
    g_safety.ps2LinkOk() &&
    !g_safety.hardEstopActive() &&
#if USE_CL86T_FAULT_PINS
    !g_safety.stepperFaultActive() &&
#endif
#if USE_DEADMAN
    (g_ps2.lastSnapshot().deadmanHeld) &&
#else
    true &&
#endif
    true;

  if (!motionAllowed) {
    stopAllOutputs();
    g_relays.tick(nowMs);
    return;
  }

  // Linear actuators
  g_neckA.setTarget01(g_targets.neckA_pos);
  g_neckB.setTarget01(g_targets.neckB_pos);
  g_neckC.setTarget01(g_targets.neckC_pos);

  g_neckA.tick(nowMs);
  g_neckB.tick(nowMs);
  g_neckC.tick(nowMs);

#if USE_TAIL_ZONE
  g_tailExt.setTarget01(g_targets.tailExt_pos);
  g_tailExt.tick(nowMs);

  digitalWrite(TAIL_HYD_UP_PIN,   g_targets.tailHydUp   ? TAIL_HYD_ACTIVE_LEVEL : !TAIL_HYD_ACTIVE_LEVEL);
  digitalWrite(TAIL_HYD_DOWN_PIN, g_targets.tailHydDown  ? TAIL_HYD_ACTIVE_LEVEL : !TAIL_HYD_ACTIVE_LEVEL);

  if (g_targets.tailEndDir == TailEndDir::DIR_1) {
    g_relays.setWithWatchdog(RelayId::TAIL_END_1, true,  nowMs, TAIL_END_MAX_ON_MS);
    g_relays.set(RelayId::TAIL_END_2, false, nowMs);
  } else if (g_targets.tailEndDir == TailEndDir::DIR_2) {
    g_relays.setWithWatchdog(RelayId::TAIL_END_2, true,  nowMs, TAIL_END_MAX_ON_MS);
    g_relays.set(RelayId::TAIL_END_1, false, nowMs);
  } else {
    g_relays.set(RelayId::TAIL_END_1, false, nowMs);
    g_relays.set(RelayId::TAIL_END_2, false, nowMs);
  }
#endif

  // Steppers
  g_neckD.setTargetRate(g_targets.neckD_rate);
  g_neckE.setTargetRate(g_targets.neckE_rate);
  g_neckD.tick(nowUs);
  g_neckE.tick(nowUs);

  // Relays tick (timeouts)
  g_relays.tick(nowMs);
}

static void stopAllOutputs() {
  g_neckA.stop();
  g_neckB.stop();
  g_neckC.stop();
#if USE_TAIL_ZONE
  g_tailExt.stop();
  digitalWrite(TAIL_HYD_UP_PIN, LOW);
  digitalWrite(TAIL_HYD_DOWN_PIN, LOW);
#endif
  g_neckD.stop();
  g_neckE.stop();
  g_relays.allOff();
}
