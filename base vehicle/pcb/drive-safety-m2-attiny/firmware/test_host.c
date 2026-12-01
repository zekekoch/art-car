// Desktop test of the M2 decision logic: cc -Wall -o test_host test_host.c && ./test_host
// Models the hardware around the chip: +5V_SAFE is high when EN is high and the loop is closed.
#include <stdio.h>
#include "m2_logic.h"

static m2_t s;
static int hb_period = 0;      // ms between rising edges; 0 = no heartbeat
static int estop_closed = 1, neutral = 0, q2_shorted = 0;
static long t = 0, hb_next = 0, apply_total = 0, en_fell_at = -1;
static int fails = 0;

static void run(int ms) {
    for (int i = 0; i < ms; i++, t++) {
        if (hb_period && t >= hb_next) { m2_hb_edge(&s); hb_next = t + hb_period; }
        m2_hb_ms(&s);
        int loop_b = !neutral, loop_c = loop_b && estop_closed;
        m2_in_t in = { loop_c, loop_b, loop_c && (m2_out_en(&s) || q2_shorted) };
        int was = m2_out_en(&s);
        m2_tick(&s, in);
        if (was && !m2_out_en(&s)) en_fell_at = t;
        apply_total += m2_out_apply(&s);
    }
}
static void expect(const char *what, int ok) {
    printf("%-72s %s\n", what, ok ? "ok" : "FAIL");
    if (!ok) fails++;
}
static void fresh(int wdt) { m2_in_t in0 = { 1, 1, 0 }; m2_init(&s, wdt, in0); t = hb_next = apply_total = 0; en_fell_at = -1;
                             hb_period = 0; estop_closed = 1; neutral = 0; q2_shorted = 0; }

int main(void) {
    fresh(0); run(500);
    expect("boot with no heartbeat: EN stays low, no apply", !m2_out_en(&s) && apply_total == 0);
    hb_period = 10; hb_next = t; run(200);
    expect("100 Hz heartbeat: EN comes up", m2_out_en(&s));

    long stop = t; hb_period = 0; run(100);
    expect("heartbeat stops: EN low within 45 ms", !m2_out_en(&s) && en_fell_at - stop <= 45);
    run(4000);
    expect("  and the brake is applied for 3 s", apply_total == APPLY_MS);
    hb_period = 10; hb_next = t; run(500);
    expect("heartbeat returns: still off (latched)", !m2_out_en(&s) && s.latched);
    estop_closed = 0; run(50); estop_closed = 1; apply_total = 0; run(500);
    expect("e-stop cycled: latch clears, EN comes back, no extra apply", m2_out_en(&s) && apply_total == 0);

    estop_closed = 0; run(4000);
    expect("e-stop pressed while running: EN low, 3 s apply", !m2_out_en(&s) && apply_total == APPLY_MS);
    estop_closed = 1; apply_total = 0; run(500);
    expect("e-stop released: EN returns without a latch or apply", m2_out_en(&s) && apply_total == 0);

    neutral = 1; run(4000);
    expect("switched to neutral: EN low, no apply at all", !m2_out_en(&s) && apply_total == 0);
    neutral = 0; run(500);
    expect("back to drive, all healthy: EN returns, no apply", m2_out_en(&s) && apply_total == 0);

    estop_closed = 0; run(1000); long before = apply_total;
    neutral = 1; run(20); long during = apply_total; run(3000);
    expect("neutral during an apply pulse ends it within 10 ms", before > 900 && during - before <= 10 && apply_total == during);
    neutral = 0; apply_total = 0; run(4000);
    expect("back to drive with the e-stop still pressed: no apply, EN low", !m2_out_en(&s) && apply_total == 0);
    estop_closed = 1; run(500);

    hb_period = 2; hb_next = t; apply_total = 0; run(200);
    expect("heartbeat far too fast (500 Hz): EN drops", !m2_out_en(&s));
    hb_period = 10; hb_next = t; estop_closed = 0; run(50); estop_closed = 1; run(500);
    expect("  recovers after a normal heartbeat and an e-stop cycle", m2_out_en(&s));
    hb_period = 60; hb_next = t; run(500);
    expect("heartbeat too slow (17 Hz): EN drops", !m2_out_en(&s));

    fresh(0); q2_shorted = 1; hb_period = 10; run(500);
    expect("Q2 shorted at boot: self-test fails, EN never raised", s.hard_fault && !m2_out_en(&s));

    fresh(1); hb_period = 10; run(4000);
    expect("after this chip's own watchdog reset: latched off, brake applied", !m2_out_en(&s) && apply_total == APPLY_MS);

    printf(fails ? "\n%d FAILED\n" : "\nall passed\n", fails);
    return fails != 0;
}
