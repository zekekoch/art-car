// InputPS2.h
#pragma once
#include <Arduino.h>
#include "LD_Config.h"
#include "Utils.h"

struct InputSnapshot {
  // Normalized analogs
  float lx = 0, ly = 0, rx = 0, ry = 0;  // -1..+1
  float l2 = 0, r2 = 0;                  // 0..1

  // Buttons (edge)
  bool startPressed=false, selectPressed=false;
  bool trianglePressed=false, circlePressed=false, squarePressed=false, crossPressed=false;
  bool dpadUpPressed=false, dpadDownPressed=false, dpadLeftPressed=false, dpadRightPressed=false;
  bool l3Pressed=false;

  // Holds
  bool selectHeld=false;
  bool r1Held=false, l1Held=false;
  bool r3Held=false;
  uint16_t startHeldMs=0;

  // Convenience labels
  bool deadmanHeld=false;
  bool fineHeld=false;
};

class InputPS2 {
public:
  void begin(uint8_t clk, uint8_t cmd, uint8_t att, uint8_t dat);
  InputSnapshot poll(uint32_t nowMs);

  bool linkOk(uint32_t nowMs) const { return (nowMs - _lastOkMs) <= PS2_LINK_TIMEOUT_MS; }
  const InputSnapshot& lastSnapshot() const { return _snap; }

private:
  InputSnapshot _snap{};
  uint32_t _lastPollMs = 0;
  uint32_t _lastOkMs   = 0;

  // For edge detection
  uint16_t _btnPrev = 0;
  uint16_t _btnNow  = 0;

  // Start press timing
  bool _startDown = false;
  uint32_t _startDownMs = 0;

  // PS2 library handle (opaque in header; defined in cpp)
};
