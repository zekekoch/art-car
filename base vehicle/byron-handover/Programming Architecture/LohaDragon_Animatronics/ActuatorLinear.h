// ActuatorLinear.h - v2.1.0
// Rec #4: Per-axis feedback calibration (fbMin/fbMax constructor params)
// Rec #7: PI controller with integral anti-windup
// Feedback fault detection with latch
#pragma once
#include <Arduino.h>
#include "LD_Config.h"
#include "Utils.h"

class ActuatorLinear {
public:
  // Constructor now takes calibrated feedback range per-axis
  ActuatorLinear(const char* name, uint8_t pwmPin, uint8_t dirPin, uint8_t fbPin,
                 int fbMin, int fbMax,
                 float kp = ACT_DEFAULT_KP,
                 float ki = ACT_DEFAULT_KI,
                 float iMax = ACT_DEFAULT_IMAX)
    : _name(name), _pwmPin(pwmPin), _dirPin(dirPin), _fbPin(fbPin),
      _fbMin(fbMin), _fbMax(fbMax), _kp(kp), _ki(ki), _iMax(iMax) {}

  void begin() {
    pinMode(_pwmPin, OUTPUT);
    pinMode(_dirPin, OUTPUT);
    _target01 = 0.5f;
    _pwmOut = 0;
    _iAccum = 0.0f;
    _fbFault = false;
    _lastTickMs = 0;
  }

  void setTarget01(float t01) { _target01 = clamp01(t01); }

  // Returns true if feedback is within physical range; false = fault
  bool feedbackOk() const { return !_fbFault; }
  int  lastFeedbackRaw() const { return _lastFb; }
  const char* name() const { return _name; }

  void tick(uint32_t nowMs) {
    // ---- Read feedback ----
    int fb = analogRead(_fbPin);
    _lastFb = fb;

    // ---- Feedback fault detection ----
    if (fb < FB_FAULT_ADC_LO || fb > FB_FAULT_ADC_HI) {
      _fbFault = true;
      // On fault: stop output, don't chase a phantom signal
      analogWrite(_pwmPin, 0);
      _pwmOut = 0;
      _iAccum = 0.0f;
      return;
    }

    // ---- Compute dt for integral term ----
    float dt = 0.01f;  // default to 10 ms if first call
    if (_lastTickMs > 0) {
      uint32_t elapsed = nowMs - _lastTickMs;
      if (elapsed > 0 && elapsed < 500) {
        dt = elapsed / 1000.0f;
      }
    }
    _lastTickMs = nowMs;

    // ---- Map normalized target to calibrated ADC range ----
    int tgt = _fbMin + (int)((_fbMax - _fbMin) * _target01);

    // ---- Error ----
    int err = tgt - fb;

    // ---- PI controller (Rec #7) ----
    // Proportional
    float pTerm = (float)err * _kp;

    // Integral with anti-windup
    _iAccum += (float)err * dt;
    // Clamp integral accumulator to prevent windup
    _iAccum = clampf(_iAccum, -_iMax / _ki, +_iMax / _ki);
    float iTerm = _iAccum * _ki;

    float cmd = pTerm + iTerm;
    cmd = clampf(cmd, -255.0f, 255.0f);

    // ---- Direction + magnitude ----
    int desiredPwm = (int)fabsf(cmd);
    bool dir = (cmd >= 0);
    digitalWrite(_dirPin, dir ? HIGH : LOW);

    // ---- Slew-rate limit PWM to reduce jerk ----
    if (desiredPwm > _pwmOut)
      _pwmOut = min(desiredPwm, _pwmOut + LINEAR_PWM_SLEW_PER_TICK);
    else
      _pwmOut = max(desiredPwm, _pwmOut - LINEAR_PWM_SLEW_PER_TICK);

    analogWrite(_pwmPin, _pwmOut);
  }

  void stop() {
    analogWrite(_pwmPin, 0);
    _pwmOut = 0;
    _iAccum = 0.0f;  // reset integral on stop
  }

  // Reset feedback fault latch (call after verifying wiring is ok)
  void clearFbFault() { _fbFault = false; }

private:
  const char* _name;
  uint8_t _pwmPin, _dirPin, _fbPin;
  int     _fbMin, _fbMax;        // Rec #4: calibrated per-axis
  float   _kp, _ki, _iMax;      // Rec #7: PI gains

  float   _target01 = 0.5f;
  int     _pwmOut = 0;
  float   _iAccum = 0.0f;       // integral accumulator
  uint32_t _lastTickMs = 0;
  int     _lastFb = 512;        // last raw ADC reading (for diagnostics)
  bool    _fbFault = false;      // feedback out-of-range latch
};
