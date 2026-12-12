// M1 Core CAN bench test, Teensy 4.1: U4 (SN65HVD230) on CAN1, Teensy pins 22 (TX) and 23 (RX).
//
// Open the Serial Monitor (any baud rate) and follow "Bench test: CAN" in M1's README.
// USB alone is enough: U4 runs from the Teensy's own 3.3 V. Nothing else on M1 is driven.
//
// The sketch starts in PIN MODE: pins 22 and 23 are plain GPIO, so U4 can be checked
// with a meter, one level at a time.
//   d   hold TX low: U4 drives the bus dominant. RX must read 0.
//   r   release TX high: bus recessive. RX must read 1. (This is where it starts.)
// Holding dominant for a minute is fine on the bench: nothing else is on the bus.
//
//   c   switch to CAN MODE at 500 kbit/s (the Sevcon's rate, docs/vehicle-facts.md).
//       Back to pin mode only by resetting the Teensy.
// In CAN mode it sends ID 0x101 every 500 ms (8 bytes: a counter, then 0x4D 0x31 = "M1"),
// prints every frame it receives, answers each 0x200 with 0x201 carrying the same data,
// and prints the error counters once a second.
//   s   stop or start the 0x101 sends
//   q   pause or resume the error report
//
// Alone on the bus (no other node), a good transceiver gives: TX errors climb to about 128
// and stop there, state "passive", flag ACK. Nobody acknowledges, and that is all.
// BIT0 or BIT1 errors, or "bus off", mean what U4 puts on the bus does not come back on RX.
//
// Needs FlexCAN_T4, which comes with Teensyduino.

#include <FlexCAN_T4.h>

const uint32_t BITRATE = 500000;
const uint8_t TX_PIN = 22, RX_PIN = 23;

FlexCAN_T4<CAN1, RX_SIZE_256, TX_SIZE_16> can1;

// CAN1 registers, read directly (i.MX RT1062 reference manual, FlexCAN chapter).
#define CAN1_ECR  (*(volatile uint32_t *)(0x401D0000 + 0x1C))   // error counters
#define CAN1_ESR1 (*(volatile uint32_t *)(0x401D0000 + 0x20))   // error and status; error flags clear on read

bool canMode = false, sending = true, quiet = false;
bool txLow = false;
uint8_t counter = 0;
uint32_t rxCount = 0, txCount = 0, txRefused = 0, echoed = 0, errFlags = 0;
elapsedMillis sinceSend, sinceReport, sinceLed;

void help() {
  Serial.println();
  Serial.println("M1 CAN bench test (U4 on CAN1, Teensy pins 22 and 23). Commands:");
  if (!canMode) {
    Serial.println("  d  TX low: bus dominant     probe To Control box (J6): CANH pin 3, CANL pin 4, GND pin 2");
    Serial.println("  r  TX high: bus recessive");
    Serial.println("  c  start CAN at 500 kbit/s (reset the Teensy to come back to pin mode)");
  } else {
    Serial.println("  s  stop or start sending 0x101 every 500 ms");
    Serial.println("  q  pause or resume the error report");
  }
  Serial.println("  ?  this list");
  Serial.println();
}

void pinReport() {
  Serial.printf("PIN MODE  TX (pin 22) %s, RX (pin 23) reads %d  -> %s\n",
                txLow ? "LOW " : "high", digitalRead(RX_PIN),
                txLow ? (digitalRead(RX_PIN) == 0 ? "dominant, RX follows: good" : "RX should be 0")
                      : (digitalRead(RX_PIN) == 1 ? "recessive, RX follows: good" : "RX should be 1"));
}

const char *state(uint32_t esr1) {
  switch ((esr1 >> 4) & 3) {
    case 0:  return "active";
    case 1:  return "passive";
    default: return "BUS OFF";
  }
}

void errReport() {
  uint32_t esr1 = CAN1_ESR1;               // reading clears the error flags...
  errFlags |= esr1;                        // ...so gather them between reports
  uint32_t ecr = CAN1_ECR;
  Serial.printf("CAN  sent %lu  received %lu  echoed %lu  refused %lu   TX errors %3lu  RX errors %3lu  %-7s",
                txCount, rxCount, echoed, txRefused, ecr & 0xFF, (ecr >> 8) & 0xFF, state(esr1));
  const struct { uint8_t bit; const char *name; } F[] = {
    {13, "ACK"}, {14, "BIT0"}, {15, "BIT1"}, {10, "STUFF"}, {11, "FORM"}, {12, "CRC"},
  };
  Serial.print("  flags:");
  bool any = false;
  for (auto &f : F) if (errFlags & (1UL << f.bit)) { Serial.printf(" %s", f.name); any = true; }
  if (!any) Serial.print(" none");
  Serial.println();
  errFlags = 0;
}

void startCan() {
  can1.begin();                            // takes pins 22 and 23 over from GPIO
  can1.setBaudRate(BITRATE);
  canMode = true;
  sinceSend = 0;
  sinceReport = 0;
  Serial.printf("CAN MODE at %lu kbit/s. Sending 0x101 every 500 ms.\n", BITRATE / 1000);
  help();
}

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  pinMode(TX_PIN, OUTPUT);
  digitalWrite(TX_PIN, HIGH);              // recessive
  pinMode(RX_PIN, INPUT);
  Serial.begin(115200);
  while (!Serial && millis() < 3000) {}
  help();
  pinReport();
}

void loop() {
  if (sinceLed > (canMode ? 150 : 500)) { sinceLed = 0; digitalToggle(LED_BUILTIN); }   // fast blink = CAN mode

  if (Serial.available()) {
    char c = Serial.read();
    if (c == '?') help();
    else if (!canMode && c == 'd') { txLow = true;  digitalWrite(TX_PIN, LOW);  delay(2); pinReport(); }
    else if (!canMode && c == 'r') { txLow = false; digitalWrite(TX_PIN, HIGH); delay(2); pinReport(); }
    else if (!canMode && c == 'c') { digitalWrite(TX_PIN, HIGH); startCan(); }
    else if (canMode && c == 's') { sending = !sending; Serial.printf("sending %s\n", sending ? "on" : "off"); }
    else if (canMode && c == 'q') quiet = !quiet;
  }

  if (!canMode) {
    if (sinceReport >= 1000) { sinceReport = 0; pinReport(); }
    return;
  }

  CAN_message_t m;
  while (can1.read(m)) {
    rxCount++;
    Serial.printf("RX  0x%03lX [%d]", m.id, m.len);
    for (int i = 0; i < m.len; i++) Serial.printf(" %02X", m.buf[i]);
    Serial.println();
    if (m.id == 0x200 && !m.flags.extended) {
      CAN_message_t e = m;
      e.id = 0x201;
      if (can1.write(e) > 0) echoed++;
    }
  }

  if (sending && sinceSend >= 500) {
    sinceSend = 0;
    CAN_message_t t;
    t.id = 0x101;
    t.len = 8;
    t.buf[0] = counter++;
    t.buf[1] = 0x4D; t.buf[2] = 0x31;      // "M1"
    for (int i = 3; i < 8; i++) t.buf[i] = 0;
    if (can1.write(t) > 0) txCount++;      // queued; counted as sent once queued
    else txRefused++;                      // every mailbox still waiting for an ACK
  }

  errFlags |= CAN1_ESR1;
  if (!quiet && sinceReport >= 1000) { sinceReport = 0; errReport(); }
}
