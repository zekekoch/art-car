// M2 Safety, ATtiny84A: LED lamp test. BENCH ONLY.
//
// Lights the four chip-driven LEDs one at a time, then all together, and repeats:
//   heartbeat (green, PB1) -> safe (green, via EN/PA3) -> apply (yellow, PA7) -> fault (red, PB0) -> all on -> off
// The loop LED is hard-wired to the e-stop and neutral links, so it stays on throughout while both links are in.
// The safe LED lights only if the loop is closed, because Q2 takes its supply from LOOP_C.
//
// WARNING: this ignores the heartbeat. It raises EN, which powers +5V_SAFE (the Sevcon PhotoMOS supply),
// and raises APPLY (the brake actuator request to M5). Never run it with M3 or M5 connected.
// Reflash the real firmware afterwards:  make flash
//
// Build and flash:  make lamptest
#include <avr/io.h>
#include <avr/wdt.h>
#include <util/delay.h>

#define STEP_MS 500

static void show(uint8_t hb, uint8_t safe, uint8_t apply, uint8_t fault) {
    uint8_t a = 0, b = 0;
    if (safe)  a |= _BV(PA3);
    if (apply) a |= _BV(PA7);
    if (hb)    b |= _BV(PB1);
    if (fault) b |= _BV(PB0);
    PORTA = a;
    PORTB = b;
}

int main(void) {
    MCUSR = 0;               // the real firmware leaves the watchdog running; turn it off
    wdt_disable();

    PORTA = 0;
    DDRA  = _BV(PA3) | _BV(PA7);
    PORTB = 0;
    DDRB  = _BV(PB0) | _BV(PB1);

    for (;;) {
        show(1, 0, 0, 0); _delay_ms(STEP_MS);
        show(0, 1, 0, 0); _delay_ms(STEP_MS);
        show(0, 0, 1, 0); _delay_ms(STEP_MS);
        show(0, 0, 0, 1); _delay_ms(STEP_MS);
        show(1, 1, 1, 1); _delay_ms(2 * STEP_MS);
        show(0, 0, 0, 0); _delay_ms(STEP_MS);
    }
}
