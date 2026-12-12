// drive_logic.h: the drive state machine for the Teensy drive firmware.
//
// Pure C++ with no Arduino calls, so test_host.cpp can run it on a laptop. It is the button-drive logic
// from the Mega build that ran the car (loha-drive, v2.4.37 plus the 100 ms release debounce flashed
// on 10 November 2026), rewritten from that code's behaviour, not copied line by line.
//
// Each pass the caller fills DriveIn and calls DriveLogic::step(). It then writes the outputs in this
// order: throttle first when it drops to neutral, then FS1, then FWD and REV (sevcon.h does this).
//
// What it does:
//   - Forward button = FWD, reverse button = REV, both or neither = stop.
//   - On a press: the direction contact closes, then FS1 DIR_TO_FS1_MS later, then the throttle
//     leaves neutral FS1_TO_THROTTLE_MS after that. FS1 always closes with the throttle at neutral.
//   - "healthy" false (link lost, SAFE_OK low, neutral, brake held, a fault, a failed DAC write) drops
//     throttle, FS1 and direction on the same pass, and the buttons must then be released before they
//     work again, so a button held through an inhibit never starts drive.
//   - A plain release takes effect after RELEASE_DEBOUNCE_MS. The PS2 pad dropped single frames; a USB
//     pad may not, but the debounce costs nothing and stays.
//   - The opposite direction is refused while driving and for REVERSE_LOCKOUT_MS after drive ends, and a
//     refused press stays refused until that button is released. This is a timer: nothing here knows
//     whether the car has stopped.

#pragma once
#include <stdint.h>

struct DriveConfig {
  uint32_t dirToFs1Ms = 250;          // direction contact settles before FS1
  uint32_t fs1ToThrottleMs = 200;     // throttle held at neutral after FS1 closes
  uint32_t releaseDebounceMs = 100;
  uint32_t reverseLockoutMs = 1200;
  float demand = 0.20f;               // throttle demand while driving, 0 to 1 (starting cap, Zeke 4 Dec 2026)
};

struct DriveIn {
  uint32_t now;                       // ms, wraps safely
  bool fwdBtn, revBtn;
  bool healthy;
};

enum class DriveReason : uint8_t {
  Accepted, NoButton, BothHeld, Inhibited, ReleaseButtons, ReverseLockout, ReleaseDebounce
};

struct DriveOut {
  bool fwd = false, rev = false, fs1 = false;
  float demand = 0;                   // 0 = throttle at neutral
  DriveReason reason = DriveReason::NoButton;
  bool glitch = false;                // a release came back within the debounce this pass
  uint32_t glitchMs = 0;
};

class DriveLogic {
 public:
  DriveConfig cfg;

  DriveOut step(const DriveIn &in) {
    DriveOut o;
    const uint32_t now = in.now;

    if (!in.healthy) waitForRelease_ = true;
    else if (!in.fwdBtn && !in.revBtn) waitForRelease_ = false;

    const int8_t pressed = (in.fwdBtn == in.revBtn) ? 0 : (in.fwdBtn ? 1 : -1);
    int8_t requested = waitForRelease_ ? 0 : pressed;

    // Release debounce: hold the direction accepted last pass until no button has read pressed for
    // releaseDebounceMs. Only a plain release is debounced; an inhibit, both buttons or the other
    // button act on this pass.
    bool debouncing = false;
    if (in.healthy && requested == 0 && lastRequested_ != 0 && !in.fwdBtn && !in.revBtn) {
      if (!releasePending_) { releasePending_ = true; releaseSeenAt_ = now; }
      if ((uint32_t)(now - releaseSeenAt_) < cfg.releaseDebounceMs) { requested = lastRequested_; debouncing = true; }
    } else {
      if (releasePending_ && requested != 0 && requested == lastRequested_) {
        o.glitch = true; o.glitchMs = now - releaseSeenAt_;
      }
      releasePending_ = false;
    }

    // Reverse lockout.
    if (lockedOutDir_ != 0 && requested != lockedOutDir_) lockedOutDir_ = 0;
    if (requested != 0 && requested == -lastDriveDir_ &&
        (!driveIdle_ || (uint32_t)(now - driveIdleSince_) < cfg.reverseLockoutMs)) {
      lockedOutDir_ = requested;
    }
    const bool reverseLocked = (lockedOutDir_ != 0 && requested == lockedOutDir_);
    if (reverseLocked) requested = 0;
    lastRequested_ = requested;

    if (!in.healthy || requested == 0) {
      dir_ = 0; fs1_ = false; dirSince_ = 0;
    } else {
      if (requested != dir_) { dir_ = requested; fs1_ = false; dirSince_ = now; dirSet_ = true; }
      const bool settled = dirSet_ && (uint32_t)(now - dirSince_) >= cfg.dirToFs1Ms;
      if (settled && !fs1_) { fs1_ = true; fs1Since_ = now; }
    }
    if (dir_ == 0) dirSet_ = false;

    o.fwd = dir_ == 1;
    o.rev = dir_ == -1;
    o.fs1 = fs1_;
    o.demand = (fs1_ && (uint32_t)(now - fs1Since_) >= cfg.fs1ToThrottleMs) ? clampDemand(cfg.demand) : 0.0f;

    // When drive last ended, for the reverse lockout.
    if (dir_ != 0) { lastDriveDir_ = dir_; driveIdle_ = false; }
    else if (!driveIdle_) { driveIdle_ = true; driveIdleSince_ = now; }

    o.reason = !in.healthy ? DriveReason::Inhibited
             : waitForRelease_ ? DriveReason::ReleaseButtons
             : reverseLocked ? DriveReason::ReverseLockout
             : debouncing ? DriveReason::ReleaseDebounce
             : pressed == 0 ? (in.fwdBtn ? DriveReason::BothHeld : DriveReason::NoButton)
             : DriveReason::Accepted;
    return o;
  }

  static float clampDemand(float d) { return d < 0 ? 0 : (d > 1 ? 1 : d); }

 private:
  bool waitForRelease_ = true;        // a button held at boot never starts drive
  int8_t lastRequested_ = 0;
  bool releasePending_ = false;
  uint32_t releaseSeenAt_ = 0;
  int8_t lockedOutDir_ = 0;
  int8_t lastDriveDir_ = 0;
  bool driveIdle_ = true;
  uint32_t driveIdleSince_ = 0;
  int8_t dir_ = 0;                    // 1 forward, -1 reverse, 0 none
  bool dirSet_ = false;
  uint32_t dirSince_ = 0;
  bool fs1_ = false;
  uint32_t fs1Since_ = 0;
};

// Throttle demand (0 to 1) to an MCP4725 code on M3. The Sevcon maps throttle (Sevcon pin 19) linearly
// from its start voltage to its end voltage (0x2910: about 0.7 V and 1.5 V as Byron commissioned it).
// Demand 0 gives the idle code instead, which sits below the start voltage. Defaults: M3's DAC at
// 5.00 V; idle 410 counts (0.50 V, the Mega's idle and what was measured on 3 Dec 2026).
struct ThrottleMap {
  float vStart = 0.70f, vEnd = 1.50f, vdd = 5.00f;
  uint16_t idleCode = 410;
  uint16_t maxCode = 1229;            // hard cap, 1.50 V: never past the end voltage

  uint16_t code(float demand) const {
    demand = DriveLogic::clampDemand(demand);
    if (demand <= 0) return idleCode;
    float v = vStart + demand * (vEnd - vStart);
    long c = (long)(v / vdd * 4095.0f + 0.5f);
    if (c > maxCode) c = maxCode;
    if (c < idleCode) c = idleCode;
    return (uint16_t)c;
  }
};
