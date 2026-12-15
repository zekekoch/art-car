// Diagnostics.h - v2.1.0
// Rec #5: Serial diagnostics - periodic status dump for bench testing.
// Toggle on/off with SELECT+START held simultaneously.
// Output: state, page, actuator feedback, stepper rates, relay states, faults.
#pragma once
#include <Arduino.h>
#include "LD_Config.h"
#include "ControlModel.h"
#include "Safety.h"
#include "ActuatorLinear.h"
#include "StepperAxis.h"
#include "RelayManager.h"

#if USE_SERIAL_DIAG

class Diagnostics {
public:
  void begin() {
    DIAG_SERIAL.begin(DIAG_BAUD);
    _enabled = false;
    _lastPrintMs = 0;
  }

  // Check for toggle combo: SELECT held + START pressed
  void checkToggle(bool selectHeld, bool startPressed) {
#if DIAG_TOGGLE_COMBO
    if (selectHeld && startPressed) {
      _enabled = !_enabled;
      DIAG_SERIAL.print(F("[DIAG] "));
      DIAG_SERIAL.println(_enabled ? F("ON") : F("OFF"));
    }
#endif
  }

  bool enabled() const { return _enabled; }
  void setEnabled(bool en) { _enabled = en; }

  void print(uint32_t nowMs,
             SystemState state, ControlPage page, bool overlayEnabled,
             const SafetyManager& safety,
             ActuatorLinear& neckA, ActuatorLinear& neckB, ActuatorLinear& neckC,
             StepperAxis& neckD, StepperAxis& neckE,
#if USE_TAIL_ZONE
             ActuatorLinear& tailExt,
#endif
             const Targets& tgt)
  {
    if (!_enabled) return;

    const uint32_t periodMs = 1000UL / DIAG_HZ;
    if ((nowMs - _lastPrintMs) < periodMs) return;
    _lastPrintMs = nowMs;

    // ---- Header: state / page / fault ----
    DIAG_SERIAL.print(F("t="));
    DIAG_SERIAL.print(nowMs);

    DIAG_SERIAL.print(F(" st="));
    printState(state);

    DIAG_SERIAL.print(F(" pg="));
    printPage(page);

    DIAG_SERIAL.print(F(" ov="));
    DIAG_SERIAL.print(overlayEnabled ? '1' : '0');

    // ---- Faults ----
    DIAG_SERIAL.print(F(" flt="));
    printFault(safety.faultCode());

    if (safety.hardEstopActive())  DIAG_SERIAL.print(F(" ESTOP"));
    if (!safety.ps2LinkOk())       DIAG_SERIAL.print(F(" PS2LOST"));
#if USE_CL86T_FAULT_PINS
    if (safety.stepperFaultD())    DIAG_SERIAL.print(F(" ALM_D"));
    if (safety.stepperFaultE())    DIAG_SERIAL.print(F(" ALM_E"));
#endif

    // ---- Actuator feedback (raw ADC) ----
    DIAG_SERIAL.print(F(" fb:"));
    DIAG_SERIAL.print(neckA.lastFeedbackRaw()); DIAG_SERIAL.print(',');
    DIAG_SERIAL.print(neckB.lastFeedbackRaw()); DIAG_SERIAL.print(',');
    DIAG_SERIAL.print(neckC.lastFeedbackRaw());
#if USE_TAIL_ZONE
    DIAG_SERIAL.print(',');
    DIAG_SERIAL.print(tailExt.lastFeedbackRaw());
#endif

    // ---- Feedback faults ----
    if (!neckA.feedbackOk()) DIAG_SERIAL.print(F(" FB_A!"));
    if (!neckB.feedbackOk()) DIAG_SERIAL.print(F(" FB_B!"));
    if (!neckC.feedbackOk()) DIAG_SERIAL.print(F(" FB_C!"));
#if USE_TAIL_ZONE
    if (!tailExt.feedbackOk()) DIAG_SERIAL.print(F(" FB_T!"));
#endif

    // ---- Targets ----
    DIAG_SERIAL.print(F(" tA="));
    DIAG_SERIAL.print(tgt.neckA_pos, 2);
    DIAG_SERIAL.print(F(" tB="));
    DIAG_SERIAL.print(tgt.neckB_pos, 2);
    DIAG_SERIAL.print(F(" tC="));
    DIAG_SERIAL.print(tgt.neckC_pos, 2);

    // ---- Stepper rates ----
    DIAG_SERIAL.print(F(" sD="));
    DIAG_SERIAL.print((int)neckD.currentRate());
    DIAG_SERIAL.print(F(" sE="));
    DIAG_SERIAL.print((int)neckE.currentRate());

    // ---- Tail ----
#if USE_TAIL_ZONE
    DIAG_SERIAL.print(F(" tT="));
    DIAG_SERIAL.print(tgt.tailExt_pos, 2);
    DIAG_SERIAL.print(F(" hU="));
    DIAG_SERIAL.print(tgt.tailHydUp ? '1' : '0');
    DIAG_SERIAL.print(F(" hD="));
    DIAG_SERIAL.print(tgt.tailHydDown ? '1' : '0');
#endif

    DIAG_SERIAL.println();
  }

private:
  bool _enabled;
  uint32_t _lastPrintMs;

  void printState(SystemState s) {
    switch (s) {
      case SystemState::BOOT:          DIAG_SERIAL.print(F("BOOT")); break;
      case SystemState::SAFE_LOCKOUT:  DIAG_SERIAL.print(F("LOCK")); break;
      case SystemState::MANUAL:        DIAG_SERIAL.print(F("MAN"));  break;
      case SystemState::FAULT:         DIAG_SERIAL.print(F("FLT"));  break;
      default:                         DIAG_SERIAL.print('?');       break;
    }
  }

  void printPage(ControlPage p) {
    switch (p) {
      case ControlPage::PAGE_NECK:    DIAG_SERIAL.print(F("NECK")); break;
      case ControlPage::PAGE_TAIL:    DIAG_SERIAL.print(F("TAIL")); break;
      case ControlPage::PAGE_EFFECTS: DIAG_SERIAL.print(F("FX"));   break;
      default:                        DIAG_SERIAL.print('?');       break;
    }
  }

  void printFault(FaultCode f) {
    switch (f) {
      case FaultCode::NONE:          DIAG_SERIAL.print(F("OK"));    break;
      case FaultCode::PS2_TIMEOUT:   DIAG_SERIAL.print(F("PS2"));   break;
      case FaultCode::HARD_ESTOP:    DIAG_SERIAL.print(F("ESTOP")); break;
      case FaultCode::FB_RANGE:      DIAG_SERIAL.print(F("FB"));    break;
      case FaultCode::STEPPER_FAULT: DIAG_SERIAL.print(F("STEP"));  break;
      case FaultCode::OTHER:         DIAG_SERIAL.print(F("OTH"));   break;
      default:                       DIAG_SERIAL.print('?');        break;
    }
  }
};

#endif // USE_SERIAL_DIAG
