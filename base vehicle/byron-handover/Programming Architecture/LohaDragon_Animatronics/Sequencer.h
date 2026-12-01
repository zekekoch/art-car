// Sequencer.h
#pragma once
#include <Arduino.h>
#include "ControlModel.h"
#include "RelayManager.h"

enum class SequenceId : uint8_t {
  NONE=0,
  ROAR=1,
  TAIL_WHIP=2
};

struct SequenceOutput {
  Targets targets;
  float blend = 0.35f;       // overlay strength 0..1
  uint32_t relayMaskOn = 0;  // bitmask by RelayId
  uint32_t relayMaskOff = 0;
};

class Sequencer {
public:
  void begin() { stop(); }

  void start(SequenceId id) {
    _id = id;
    _active = true;
    _step = 0;
    _t0 = millis();
  }

  void stop() {
    _id = SequenceId::NONE;
    _active = false;
    _step = 0;
    _t0 = 0;
  }

  bool active() const { return _active; }

  // Returns true if it produced output on this tick
  bool tick(uint32_t nowMs, SequenceOutput& out) {
    if (!_active) return false;

    out.targets = Targets::neutralDefaults();
    out.blend = 0.35f;
    out.relayMaskOn = 0;
    out.relayMaskOff = 0;

    switch (_id) {
      case SequenceId::ROAR:
        return tickRoar(nowMs, out);
      case SequenceId::TAIL_WHIP:
        return tickTailWhip(nowMs, out);
      default:
        stop();
        return false;
    }
  }

private:
  SequenceId _id = SequenceId::NONE;
  bool _active = false;
  uint8_t _step = 0;
  uint32_t _t0 = 0;

  bool stepElapsed(uint32_t nowMs, uint32_t durMs) {
    return (nowMs - _t0) >= durMs;
  }

  void nextStep(uint32_t nowMs) {
    _step++;
    _t0 = nowMs;
  }

  bool tickRoar(uint32_t nowMs, SequenceOutput& out) {
    // 1) 250ms lift/pitch up
    // 2) 450ms yaw oscillation
    // 3) 300ms settle proud
    // 4) 800ms ramp neutral, then stop
    if (_step == 0) {
      out.targets.neckA_pos = 0.85f;
      out.targets.neckB_pos = 0.75f;
      out.targets.neckC_pos = 0.65f;
      if (stepElapsed(nowMs, 250)) nextStep(nowMs);
      return true;
    }
    if (_step == 1) {
      float phase = (nowMs % 120) / 120.0f;
      float osc = (phase < 0.5f) ? +1.0f : -1.0f;
      out.targets.neckD_rate = osc * 2600.0f;
      out.targets.neckA_pos = 0.82f;
      out.targets.neckB_pos = 0.72f;
      out.targets.neckC_pos = 0.62f;
      if (stepElapsed(nowMs, 450)) nextStep(nowMs);
      return true;
    }
    if (_step == 2) {
      out.targets.neckA_pos = 0.80f;
      out.targets.neckB_pos = 0.70f;
      out.targets.neckC_pos = 0.60f;
      if (stepElapsed(nowMs, 300)) nextStep(nowMs);
      return true;
    }
    if (_step == 3) {
      out.targets = Targets::neutralDefaults();
      out.blend = 0.25f;
      if (stepElapsed(nowMs, 800)) { stop(); }
      return true;
    }
    stop();
    return false;
  }

  bool tickTailWhip(uint32_t nowMs, SequenceOutput& out) {
    if (_step == 0) {
      out.targets.tailExt_pos = 0.85f;
      out.targets.tailHydUp = true;
      if (stepElapsed(nowMs, 200)) nextStep(nowMs);
      return true;
    }
    if (_step == 1) {
      out.targets.tailEndDir = TailEndDir::DIR_1;
      if (stepElapsed(nowMs, 150)) nextStep(nowMs);
      return true;
    }
    if (_step == 2) {
      out.targets.tailEndDir = TailEndDir::DIR_2;
      if (stepElapsed(nowMs, 150)) nextStep(nowMs);
      return true;
    }
    if (_step == 3) {
      out.targets.tailEndDir = TailEndDir::DIR_1;
      if (stepElapsed(nowMs, 150)) nextStep(nowMs);
      return true;
    }
    if (_step == 4) {
      out.targets.tailExt_pos = 0.30f;
      out.targets.tailHydUp = false;
      out.targets.tailHydDown = false;
      if (stepElapsed(nowMs, 400)) { stop(); }
      return true;
    }
    stop();
    return false;
  }
};
