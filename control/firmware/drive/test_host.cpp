// Host tests for drive_logic.h. Run: make test
#include "drive_logic.h"
#include <cstdio>
#include <cstdlib>

static int fails = 0, checks = 0;
#define CHECK(cond, ...) do { checks++; if (!(cond)) { fails++; printf("FAIL line %d: ", __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

// Runs the logic in 1 ms passes from t0 to t1 (exclusive) with fixed inputs; returns the last output.
struct Sim {
  DriveLogic d;
  uint32_t t = 1000;
  DriveOut out;
  DriveOut run(uint32_t ms, bool fwd, bool rev, bool healthy = true) {
    for (uint32_t i = 0; i < ms; i++) out = d.step({t++, fwd, rev, healthy});
    return out;
  }
};

static void sequence() {
  Sim s;
  s.run(10, false, false);
  DriveOut o = s.run(1, true, false);
  CHECK(o.fwd && !o.rev && !o.fs1 && o.demand == 0, "press: FWD closes first, FS1 open, throttle neutral");
  o = s.run(249, true, false);                 // passes at 1 to 249 ms after the press
  CHECK(o.fwd && !o.fs1, "FS1 still open at 249 ms");
  o = s.run(1, true, false);
  CHECK(o.fs1 && o.demand == 0, "FS1 closes at 250 ms with throttle at neutral");
  o = s.run(199, true, false);
  CHECK(o.fs1 && o.demand == 0, "throttle neutral until 200 ms after FS1");
  o = s.run(1, true, false);
  CHECK(o.demand > 0.19f && o.demand < 0.21f, "throttle at the 20%% cap 200 ms after FS1 (got %.2f)", o.demand);
}

static void releaseAndDebounce() {
  Sim s;
  s.run(10, false, false);
  s.run(600, true, false);
  // A 14 ms dropout (the PS2 pad's habit) keeps drive and reports a glitch.
  DriveOut o = s.run(14, false, false);
  CHECK(o.fwd && o.fs1 && o.demand > 0, "short dropout keeps drive");
  CHECK(o.reason == DriveReason::ReleaseDebounce, "reason shows the debounce");
  o = s.run(1, true, false);
  CHECK(o.glitch && o.glitchMs == 14, "glitch reported, %u ms", (unsigned)o.glitchMs);
  CHECK(o.fwd && o.fs1 && o.demand > 0, "drive carries on after the glitch");
  // A real release drops everything after 100 ms.
  o = s.run(100, false, false);                // passes at 0 to 99 ms after the release
  CHECK(o.fwd && o.fs1, "still driving 99 ms into a release");
  o = s.run(1, false, false);
  CHECK(!o.fwd && !o.rev && !o.fs1 && o.demand == 0, "all off 100 ms after release");
}

static void inhibitIsImmediate() {
  Sim s;
  s.run(10, false, false);
  s.run(600, true, false);
  DriveOut o = s.run(1, true, false, false);
  CHECK(!o.fwd && !o.fs1 && o.demand == 0, "inhibit drops all three on the same pass");
  CHECK(o.reason == DriveReason::Inhibited, "reason Inhibited");
  // Health back with the button still held: no drive until released.
  o = s.run(500, true, false);
  CHECK(!o.fwd && o.reason == DriveReason::ReleaseButtons, "button held through an inhibit does nothing");
  s.run(10, false, false);
  o = s.run(1, true, false);
  CHECK(o.fwd, "a fresh press drives again");
}

static void heldAtBoot() {
  Sim s;
  DriveOut o = s.run(1000, true, false);
  CHECK(!o.fwd && o.reason == DriveReason::ReleaseButtons, "a button held at boot never drives");
}

static void bothButtons() {
  Sim s;
  s.run(10, false, false);
  s.run(600, true, false);
  DriveOut o = s.run(1, true, true);
  CHECK(!o.fwd && !o.rev && !o.fs1 && o.demand == 0, "both buttons stop at once, no debounce");
  CHECK(o.reason == DriveReason::BothHeld, "reason BothHeld");
}

static void reverseLockout() {
  Sim s;
  s.run(10, false, false);
  s.run(600, true, false);
  // Release forward, then press reverse within 1.2 s.
  s.run(150, false, false);                    // released and debounced; drive ended
  DriveOut o = s.run(500, false, true);
  CHECK(!o.rev && o.reason == DriveReason::ReverseLockout, "reverse refused inside the lockout");
  o = s.run(1000, false, true);
  CHECK(!o.rev, "a refused press stays refused after the lockout runs out");
  s.run(10, false, false);
  o = s.run(1, false, true);
  CHECK(o.rev && !o.fs1, "fresh reverse press after the lockout closes REV");
  // Same direction again is never locked out.
  Sim s2;
  s2.run(10, false, false);
  s2.run(600, true, false);
  s2.run(150, false, false);
  o = s2.run(1, true, false);
  CHECK(o.fwd, "forward again right away is allowed");
}

static void timerWrap() {
  Sim s;
  s.t = 0xFFFFFFFFu - 300;                     // millis() wraps every 49.7 days
  s.run(10, false, false);
  DriveOut o = s.run(500, true, false);
  CHECK(o.fwd && o.fs1 && o.demand > 0, "sequence completes across the millis() wrap");
}

static void throttleMap() {
  ThrottleMap m;
  CHECK(m.code(0) == 410, "demand 0 = idle 410 (got %u)", m.code(0));
  CHECK(m.code(0.2f) == 704, "20%% = 704 counts, 0.86 V (got %u)", m.code(0.2f));
  CHECK(m.code(1.0f) == 1229, "100%% = 1229, 1.50 V (got %u)", m.code(1.0f));
  CHECK(m.code(5.0f) == 1229, "over 1 clamps to the cap");
  CHECK(m.code(-1.0f) == 410, "negative is idle");
}

int main() {
  sequence();
  releaseAndDebounce();
  inhibitIsImmediate();
  heldAtBoot();
  bothButtons();
  reverseLockout();
  timerWrap();
  throttleMap();
  printf("%d checks, %d failed\n", checks, fails);
  return fails ? 1 : 0;
}
