// ControlModel.h
#pragma once
#include <Arduino.h>

enum class SystemState : uint8_t {
  BOOT,
  SAFE_LOCKOUT,
  MANUAL,
  FAULT
};

enum class ControlPage : uint8_t {
  PAGE_NECK = 0,
  PAGE_TAIL = 1,
  PAGE_EFFECTS = 2,
  PAGE_COUNT = 3
};

enum class TailEndDir : uint8_t { STOP=0, DIR_1=1, DIR_2=2 };

struct Targets {
  // Linear axes normalized 0..1 (map to calibrated ADC range in ActuatorLinear)
  float neckA_pos = 0.5f;
  float neckB_pos = 0.5f;
  float neckC_pos = 0.5f;

  // Steppers rate (steps/sec)
  float neckD_rate = 0.0f;
  float neckE_rate = 0.0f;

  // Trims (normalized)
  float neckPitchTrim = 0.0f;
  float neckYawTrim   = 0.0f;

  // Tail
  float tailExt_pos = 0.5f;
  bool  tailHydUp = false;
  bool  tailHydDown = false;
  TailEndDir tailEndDir = TailEndDir::STOP;

  static Targets neutralDefaults() {
    Targets t;
    t.neckA_pos = 0.5f; t.neckB_pos = 0.5f; t.neckC_pos = 0.5f;
    t.neckD_rate = 0.0f; t.neckE_rate = 0.0f;
    t.tailExt_pos = 0.5f;
    t.tailHydUp = false; t.tailHydDown = false;
    t.tailEndDir = TailEndDir::STOP;
    return t;
  }

  static Targets blend(const Targets& base, const Targets& overlay, float alpha) {
    Targets out = base;
    alpha = (alpha < 0) ? 0 : (alpha > 1) ? 1 : alpha;

    out.neckA_pos = base.neckA_pos*(1-alpha) + overlay.neckA_pos*alpha;
    out.neckB_pos = base.neckB_pos*(1-alpha) + overlay.neckB_pos*alpha;
    out.neckC_pos = base.neckC_pos*(1-alpha) + overlay.neckC_pos*alpha;

    out.neckD_rate = base.neckD_rate*(1-alpha) + overlay.neckD_rate*alpha;
    out.neckE_rate = base.neckE_rate*(1-alpha) + overlay.neckE_rate*alpha;

    out.tailExt_pos = base.tailExt_pos*(1-alpha) + overlay.tailExt_pos*alpha;

    // Digital: overlay wins if it asserts anything (simple policy)
    out.tailHydUp   = overlay.tailHydUp   ? true : base.tailHydUp;
    out.tailHydDown = overlay.tailHydDown ? true : base.tailHydDown;
    out.tailEndDir  = (overlay.tailEndDir != TailEndDir::STOP) ? overlay.tailEndDir : base.tailEndDir;

    return out;
  }

  static Targets rampToward(const Targets& cur, const Targets& tgt, float step01) {
    Targets out = cur;
    const float s = clampf(step01, 0.0f, 1.0f);
    out.neckA_pos = cur.neckA_pos + (tgt.neckA_pos - cur.neckA_pos)*s;
    out.neckB_pos = cur.neckB_pos + (tgt.neckB_pos - cur.neckB_pos)*s;
    out.neckC_pos = cur.neckC_pos + (tgt.neckC_pos - cur.neckC_pos)*s;
    out.tailExt_pos = cur.tailExt_pos + (tgt.tailExt_pos - cur.tailExt_pos)*s;
    out.neckD_rate = cur.neckD_rate + (tgt.neckD_rate - cur.neckD_rate)*s;
    out.neckE_rate = cur.neckE_rate + (tgt.neckE_rate - cur.neckE_rate)*s;
    out.tailHydUp = tgt.tailHydUp;
    out.tailHydDown = tgt.tailHydDown;
    out.tailEndDir = tgt.tailEndDir;
    return out;
  }
};
