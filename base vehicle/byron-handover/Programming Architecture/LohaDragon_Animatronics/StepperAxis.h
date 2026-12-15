// StepperAxis.h - v2.1.0
// Rec #3: CL86T DIR setup time enforcement (min 5 us between DIR change and PUL edge)
#pragma once
#include <Arduino.h>
#include "LD_Config.h"
#include "Utils.h"

class StepperAxis {
public:
  StepperAxis(const char* name, uint8_t stepPin, uint8_t dirPin)
    : _name(name), _stepPin(stepPin), _dirPin(dirPin) {}

  void begin() {
    pinMode(_stepPin, OUTPUT);
    pinMode(_dirPin, OUTPUT);
    digitalWrite(_stepPin, LOW);
    _rateTarget = 0;
    _rateNow = 0;
    _phase = 0;
    _lastUs = micros();
    _lastDir = true;
    _dirChangedThisTick = false;
  }

  void setTargetRate(float stepsPerSec) {
    _rateTarget = clampf(stepsPerSec,
                          -STEPPER_RATE_MAX_STEPS_S,
                          +STEPPER_RATE_MAX_STEPS_S);
  }

  float currentRate() const { return _rateNow; }
  const char* name() const { return _name; }

  void tick(uint32_t nowUs) {
    // ---- Acceleration / slew-rate limit ----
    float dt = (nowUs - _lastUs) / 1000000.0f;
    if (dt <= 0) dt = 0.001f;
    _lastUs = nowUs;

    const float maxDelta = STEPPER_RATE_SLEW_STEPS_S2 * dt;
    float delta = _rateTarget - _rateNow;
    delta = clampf(delta, -maxDelta, +maxDelta);
    _rateNow += delta;

    // ---- Direction ----
    bool dir = (_rateNow >= 0);

    // Rec #3: Track direction changes and enforce setup time
    _dirChangedThisTick = (dir != _lastDir);
    if (_dirChangedThisTick) {
      digitalWrite(_dirPin, dir ? HIGH : LOW);
      // CL86T requires minimum DIR setup time before next PUL edge.
      // Insert explicit delay to guarantee spec compliance,
      // even if we later move to direct port writes.
      delayMicroseconds(CL86T_DIR_SETUP_US);
      _lastDir = dir;
    }

    // ---- Integrate phase and emit step pulses ----
    float rateAbs = fabsf(_rateNow);
    _phase += rateAbs * dt;

    while (_phase >= 1.0f) {
      _phase -= 1.0f;
      // Emit step pulse (minimum 2.5 us per CL86T spec)
      digitalWrite(_stepPin, HIGH);
      delayMicroseconds(3);
      digitalWrite(_stepPin, LOW);
    }
  }

  void stop() {
    _rateTarget = 0;
    _rateNow = 0;
  }

private:
  const char* _name;
  uint8_t _stepPin, _dirPin;
  float _rateTarget = 0;
  float _rateNow = 0;
  float _phase = 0;
  uint32_t _lastUs = 0;
  bool _lastDir = true;           // track last written direction
  bool _dirChangedThisTick = false;
};
