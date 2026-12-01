// Safety.h - v2.1.0
// Rec #1: CL86T ALM fault monitoring
// Rec #6: Inter-Mega e-stop output driven on fault/lockout
#pragma once
#include <Arduino.h>
#include "LD_Config.h"
#include "InputPS2.h"

enum class FaultCode : uint8_t {
  NONE = 0,
  PS2_TIMEOUT,
  HARD_ESTOP,
  FB_RANGE,        // actuator feedback out of physical range
  STEPPER_FAULT,   // Rec #1: CL86T ALM signal active
  OTHER
};

class SafetyManager {
public:
  void begin() {
    // Hard E-stop I/O
    pinMode(ESTOP_HARDWIRED_IN_PIN, INPUT_PULLUP);
    pinMode(ESTOP_HARDWIRED_OUT_PIN, OUTPUT);
    setEstopOutput(false);  // not faulted at init

#if USE_CL86T_FAULT_PINS
    // CL86T ALM inputs - external pull-up recommended; enable internal as backup
    pinMode(CL86T_D_ALM_PIN, INPUT_PULLUP);
    pinMode(CL86T_E_ALM_PIN, INPUT_PULLUP);
#endif

#if USE_CL86T_ENABLE_PINS
    // CL86T ENA outputs - start disabled until MANUAL state
    pinMode(CL86T_D_ENA_PIN, OUTPUT);
    pinMode(CL86T_E_ENA_PIN, OUTPUT);
    setStepperEnable(false);
#endif
  }

  void update(const InputSnapshot& in, uint32_t nowMs) {
    (void)in;

    // ---- Hard E-Stop input from Drive Mega or panel switch ----
    const bool hard = (digitalRead(ESTOP_HARDWIRED_IN_PIN) == ESTOP_ACTIVE_LEVEL);
    if (hard) {
      _hardEstop = true;
      latchFault(FaultCode::HARD_ESTOP);
    } else {
      _hardEstop = false;
    }

    // ---- Rec #1: CL86T driver alarm monitoring ----
#if USE_CL86T_FAULT_PINS
    bool dAlm = (digitalRead(CL86T_D_ALM_PIN) == CL86T_ALM_ACTIVE);
    bool eAlm = (digitalRead(CL86T_E_ALM_PIN) == CL86T_ALM_ACTIVE);
    if (dAlm || eAlm) {
      _stepperFault = true;
      _stepperFaultD = dAlm;
      _stepperFaultE = eAlm;
      latchFault(FaultCode::STEPPER_FAULT);
    }
#endif

    (void)nowMs;
  }

  // ---- PS2 link status (set externally from main loop) ----
  bool ps2LinkOk() const { return _ps2LinkOk; }
  void setPs2LinkOk(bool ok) { _ps2LinkOk = ok; }

  // ---- E-Stop ----
  bool hardEstopActive() const { return _hardEstop; }

  // ---- Stepper driver faults ----
  bool stepperFaultActive() const { return _stepperFault; }
  bool stepperFaultD() const { return _stepperFaultD; }
  bool stepperFaultE() const { return _stepperFaultE; }

  // ---- Fault latch ----
  bool faultLatched() const { return _fault != FaultCode::NONE; }
  FaultCode faultCode() const { return _fault; }

  void latchFault(FaultCode c) {
    if (_fault == FaultCode::NONE) _fault = c;
  }

  void tryClearFaults(uint32_t /*nowMs*/) {
    if (_hardEstop) return;           // can't clear while e-stop held
#if USE_CL86T_FAULT_PINS
    // Re-read ALM pins - if driver recovered, allow clear
    bool dAlm = (digitalRead(CL86T_D_ALM_PIN) == CL86T_ALM_ACTIVE);
    bool eAlm = (digitalRead(CL86T_E_ALM_PIN) == CL86T_ALM_ACTIVE);
    if (dAlm || eAlm) return;         // driver still faulted
    _stepperFault = false;
    _stepperFaultD = false;
    _stepperFaultE = false;
#endif
    _fault = FaultCode::NONE;
  }

  // ---- Rec #6: Inter-Mega e-stop output ----
  // Call from enterState() when entering FAULT or SAFE_LOCKOUT
  void setEstopOutput(bool faulted) {
    if (faulted) {
      // Assert e-stop to Drive Mega
      digitalWrite(ESTOP_HARDWIRED_OUT_PIN,
                   (ESTOP_ACTIVE_LEVEL == LOW) ? LOW : HIGH);
    } else {
      // De-assert: safe / operational
      digitalWrite(ESTOP_HARDWIRED_OUT_PIN,
                   (ESTOP_ACTIVE_LEVEL == LOW) ? HIGH : LOW);
    }
  }

  // ---- Rec #1: CL86T ENA control ----
  void setStepperEnable(bool en) {
#if USE_CL86T_ENABLE_PINS
    uint8_t level = en ? CL86T_ENA_ACTIVE : !CL86T_ENA_ACTIVE;
    digitalWrite(CL86T_D_ENA_PIN, level);
    digitalWrite(CL86T_E_ENA_PIN, level);
#else
    (void)en;
#endif
  }

private:
  bool _ps2LinkOk = true;
  bool _hardEstop = false;
  bool _stepperFault = false;
  bool _stepperFaultD = false;
  bool _stepperFaultE = false;
  FaultCode _fault = FaultCode::NONE;
};
