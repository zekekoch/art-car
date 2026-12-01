// M2 Safety, ATtiny84A. Clock: factory default, 8 MHz internal divided by 8 = 1 MHz.
// Fuses: lfuse 0x62 (default), hfuse 0xDD (brown-out 2.7 V), efuse 0xFF.
//
// Pin  Port  Signal
//  13  PA0   LOOP_C in   (through 10k)
//  12  PA1   LOOP_B in   (through 10k)
//  11  PA2   +5V_SAFE in
//  10  PA3   EN out      high turns on Q1 and Q2
//   6  PA7   APPLY out   high tells M5 to extend the brake actuator
//   2  PB0   fault LED   on: latched heartbeat fault; blinking: self-test failed
//   3  PB1   heartbeat LED
//   5  PB2   HEARTBEAT in (INT0, rising edge)
// PA4-PA6 and RESET are left for the ISP header.
#include <avr/io.h>
#include <avr/interrupt.h>
#include <avr/wdt.h>
#include "m2_logic.h"

static m2_t st;
static volatile uint8_t tick;

ISR(TIM0_COMPA_vect) { m2_hb_ms(&st); tick = 1; }
ISR(EXT_INT0_vect)   { m2_hb_edge(&st); }

int main(void) {
    uint8_t cause = MCUSR;
    MCUSR = 0;
    wdt_enable(WDTO_120MS);              // this chip's own watchdog: a hang resets it, and reset floats EN low

    PORTA = 0;                            // outputs low, no pull-ups (external pull-downs define the inputs)
    DDRA  = _BV(PA3) | _BV(PA7);
    PORTB = 0;
    DDRB  = _BV(PB0) | _BV(PB1);

    uint8_t p0 = PINA;
    m2_in_t in0 = { (p0 >> PA0) & 1, (p0 >> PA1) & 1, (p0 >> PA2) & 1 };
    m2_init(&st, cause & _BV(WDRF), in0);

    TCCR0A = _BV(WGM01);                  // timer 0: CTC, 1 MHz / 8 / 125 = 1 kHz
    OCR0A  = 124;
    TCCR0B = _BV(CS01);
    TIMSK0 = _BV(OCIE0A);
    MCUCR |= _BV(ISC01) | _BV(ISC00);     // INT0 on the rising edge
    GIMSK |= _BV(INT0);
    sei();

    uint16_t ms = 0;
    for (;;) {
        if (!tick) continue;
        tick = 0;
        wdt_reset();
        ms++;

        uint8_t pa = PINA;                // one read, so all three inputs are from the same instant
        m2_in_t in = { (pa >> PA0) & 1, (pa >> PA1) & 1, (pa >> PA2) & 1 };
        cli();
        m2_tick(&st, in);
        sei();

        uint8_t a = PORTA & ~(_BV(PA3) | _BV(PA7));
        if (m2_out_en(&st))    a |= _BV(PA3);
        if (m2_out_apply(&st)) a |= _BV(PA7);
        PORTA = a;

        uint8_t b = 0;
        if (st.hb_ok) b |= _BV(PB1);
        if (st.hard_fault ? (ms & 128) : st.latched) b |= _BV(PB0);
        PORTB = b;
    }
}
