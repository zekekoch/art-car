// Stand-in for M1 when testing M2 Safety on a breadboard.
// Toggles HEARTBEAT (pin 28) at 100 Hz, so the watchdog sees a rising edge every 10 ms.
// Serial commands: g = run, s = stop (pin left where it was), h = hold high, l = hold low.

const int HEARTBEAT = 28;
bool running = false;
bool level = false;
elapsedMicros sinceToggle;

void setup() {
  pinMode(HEARTBEAT, OUTPUT);
  digitalWrite(HEARTBEAT, LOW);
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(115200);
}

void loop() {
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'g') { running = true;  Serial.println("heartbeat running"); }
    if (c == 's') { running = false; Serial.println("heartbeat stopped"); }
    if (c == 'h') { running = false; level = true;  digitalWrite(HEARTBEAT, HIGH); Serial.println("held high"); }
    if (c == 'l') { running = false; level = false; digitalWrite(HEARTBEAT, LOW);  Serial.println("held low"); }
  }
  if (running && sinceToggle >= 5000) {   // 5 ms per half cycle
    sinceToggle = 0;
    level = !level;
    digitalWrite(HEARTBEAT, level);
  }
  digitalWrite(LED_BUILTIN, running);
}
