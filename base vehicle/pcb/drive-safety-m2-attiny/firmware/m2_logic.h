// M2 Safety decision logic, kept free of hardware access so the same code
// runs on the ATtiny84 (m2_safety.c) and in the desktop test (test_host.c).
// Call m2_hb_edge() on every rising heartbeat edge and m2_tick() once per millisecond.
#ifndef M2_LOGIC_H
#define M2_LOGIC_H
#include <stdint.h>

#define HB_MIN_MS        4     // edges closer together than this are a fault (nominal period 10 ms)
#define HB_MAX_MS        30    // no edge for longer than this is a fault
#define HB_GOOD_EDGES    5     // in-window edges needed before the heartbeat counts as alive
#define DEBOUNCE_MS      5     // loop inputs must hold this long to change state
#define APPLY_DELAY_MS   10    // wait after +5V_SAFE is dropped before deciding to apply
#define APPLY_MS         3000  // length of the brake-apply pulse
#define SELFTEST_MS      20    // +5V_SAFE must read low this long after EN goes low
#define LATCH_HEARTBEAT_LOSS 1 // 1: after a heartbeat fault, stay off until the loop is opened and closed

typedef struct {
    uint8_t loop_c;      // LOOP_C pin: neutral switch in drive AND e-stop released
    uint8_t loop_b;      // LOOP_B pin: neutral switch in drive
    uint8_t safe;        // +5V_SAFE pin
} m2_in_t;

typedef struct {
    volatile uint8_t hb_age;    // ms since the last rising edge, saturates at 255
    volatile uint8_t hb_good;   // consecutive in-window edges, saturates
    uint8_t loop_closed, in_drive;   // debounced inputs
    uint8_t cnt_c, cnt_b;
    uint8_t enabled;     // EN output
    uint8_t latched;     // heartbeat fault waiting for a loop cycle
    uint8_t hard_fault;  // +5V_SAFE was high with EN low: Q2 or Q1 has failed on
    uint8_t off_ms;      // ms since EN went low, saturates
    uint8_t pending;     // countdown to the apply decision
    uint16_t apply_ms;   // remaining apply pulse
    uint8_t hb_ok;
} m2_t;

static inline void m2_init(m2_t *s, uint8_t watchdog_reset, m2_in_t in) {
    uint8_t *p = (uint8_t *)s;
    for (uint8_t i = 0; i < sizeof(*s); i++) p[i] = 0;
    s->hb_age = 255;
    s->loop_closed = in.loop_c;      // start from the switches as they are now
    s->in_drive = in.loop_b;
    if (watchdog_reset) {            // this chip hung while it may have been enabled
        s->latched = LATCH_HEARTBEAT_LOSS;
        s->pending = APPLY_DELAY_MS;
    }
}

// Rising edge on HEARTBEAT. Runs in the INT0 interrupt on the ATtiny.
static inline void m2_hb_edge(m2_t *s) {
    uint8_t age = s->hb_age;
    s->hb_age = 0;
    if (age >= HB_MIN_MS && age <= HB_MAX_MS) {
        if (s->hb_good < 255) s->hb_good++;
    } else {
        s->hb_good = 0;
    }
}

// 1 ms timer interrupt part: age the heartbeat.
static inline void m2_hb_ms(m2_t *s) {
    if (s->hb_age < 255) s->hb_age++;
    if (s->hb_age > HB_MAX_MS) s->hb_good = 0;
}

static inline void m2_debounce(uint8_t raw, uint8_t *cnt, uint8_t *state) {
    if (raw == *state) { *cnt = 0; return; }
    if (++*cnt >= DEBOUNCE_MS) { *state = raw; *cnt = 0; }
}

// Once per millisecond from the main loop.
static inline void m2_tick(m2_t *s, m2_in_t in) {
    m2_debounce(in.loop_c, &s->cnt_c, &s->loop_closed);
    m2_debounce(in.loop_b, &s->cnt_b, &s->in_drive);
    s->hb_ok = s->hb_good >= HB_GOOD_EDGES;

    // Q2 must be off whenever EN has been low for a while.
    if (s->enabled) {
        s->off_ms = 0;
    } else {
        if (s->off_ms < 255) s->off_ms++;
        if (s->off_ms >= SELFTEST_MS && in.safe) s->hard_fault = 1;
    }

    uint8_t want = s->hb_ok && s->loop_closed && !s->latched && !s->hard_fault
                   && (s->enabled || s->off_ms >= SELFTEST_MS);
    if (s->enabled && !want) {
        s->enabled = 0;
        if (!s->hb_ok) s->latched = LATCH_HEARTBEAT_LOSS;
        s->pending = APPLY_DELAY_MS;
    } else if (!s->enabled && want) {
        s->enabled = 1;
    }

    // Opening the loop (e-stop or neutral) acknowledges a latched heartbeat fault.
    if (!s->loop_closed) s->latched = 0;

    // Decide on the apply pulse a few ms after the drop, once the neutral input has settled.
    if (s->apply_ms) s->apply_ms--;
    if (s->pending && --s->pending == 0) s->apply_ms = APPLY_MS;
    if (!s->in_drive || !in.loop_b) s->apply_ms = 0;      // never apply in neutral
}

static inline uint8_t m2_out_en(const m2_t *s)    { return s->enabled; }
static inline uint8_t m2_out_apply(const m2_t *s) { return s->apply_ms != 0; }
#endif
