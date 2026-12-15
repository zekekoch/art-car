// Utils.h
#pragma once
#include <Arduino.h>
#include <math.h>

static inline float clampf(float v, float lo, float hi) {
  return (v < lo) ? lo : (v > hi) ? hi : v;
}
static inline float clamp01(float v) { return clampf(v, 0.0f, 1.0f); }

static inline int wrapInt(int v, int lo, int hi) {
  const int span = (hi - lo + 1);
  while (v < lo) v += span;
  while (v > hi) v -= span;
  return v;
}

static inline float applyDeadband(float x, float db) {
  if (fabsf(x) < db) return 0.0f;
  // rescale outside deadband to keep full-range feel
  const float sign = (x >= 0) ? 1.0f : -1.0f;
  const float ax = fabsf(x);
  const float y = (ax - db) / (1.0f - db);
  return sign * clampf(y, 0.0f, 1.0f);
}

static inline float expo(float x, float gamma) {
  const float sign = (x >= 0) ? 1.0f : -1.0f;
  const float ax = fabsf(x);
  return sign * powf(ax, gamma);
}
