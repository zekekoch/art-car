// RelayManager.h
#pragma once
#include <Arduino.h>

enum class RelayId : uint8_t {
  HORN=0,
  SMOKE=1,
  TAIL_END_1=2,
  TAIL_END_2=3,
  COUNT=4
};

class RelayManager {
public:
  void begin() {
    for (int i=0;i<(int)RelayId::COUNT;i++) {
      _pin[i] = 255;
      _activeHigh[i] = true;
      _state[i] = false;
      _timeoutMs[i] = 0;
      _onSinceMs[i] = 0;
      _watchdogMs[i] = 0;
    }
  }

  void registerRelay(RelayId id, uint8_t pin, bool activeHigh) {
    int i = (int)id;
    _pin[i] = pin;
    _activeHigh[i] = activeHigh;
    pinMode(pin, OUTPUT);
    writePin(i, false);
  }

  void set(RelayId id, bool on, uint32_t nowMs) {
    int i = (int)id;
    if (_pin[i] == 255) return;
    _state[i] = on;
    if (on) {
      if (_onSinceMs[i] == 0) _onSinceMs[i] = nowMs;
    } else {
      _onSinceMs[i] = 0;
      _watchdogMs[i] = 0;
    }
    writePin(i, on);
  }

  void setWithWatchdog(RelayId id, bool on, uint32_t nowMs, uint32_t maxOnMs) {
    int i = (int)id;
    _watchdogMs[i] = maxOnMs;
    set(id, on, nowMs);
  }

  void toggleWithTimeout(RelayId id, uint32_t nowMs, uint32_t timeoutMs) {
    int i = (int)id;
    bool newState = !_state[i];
    _timeoutMs[i] = newState ? timeoutMs : 0;
    set(id, newState, nowMs);
  }

  void allOff() {
    uint32_t nowMs = millis();
    for (int i=0;i<(int)RelayId::COUNT;i++) {
      if (_pin[i] != 255) set((RelayId)i, false, nowMs);
    }
  }

  void tick(uint32_t nowMs) {
    for (int i=0;i<(int)RelayId::COUNT;i++) {
      if (_pin[i] == 255) continue;

      // Timeout (toggle-with-timeout)
      if (_state[i] && _timeoutMs[i] > 0 && _onSinceMs[i] > 0) {
        if ((nowMs - _onSinceMs[i]) >= _timeoutMs[i]) {
          set((RelayId)i, false, nowMs);
        }
      }

      // Watchdog (force off if continuous on too long)
      if (_state[i] && _watchdogMs[i] > 0 && _onSinceMs[i] > 0) {
        if ((nowMs - _onSinceMs[i]) >= _watchdogMs[i]) {
          set((RelayId)i, false, nowMs);
        }
      }
    }
  }

private:
  uint8_t _pin[(int)RelayId::COUNT];
  bool    _activeHigh[(int)RelayId::COUNT];
  bool    _state[(int)RelayId::COUNT];
  uint32_t _timeoutMs[(int)RelayId::COUNT];
  uint32_t _onSinceMs[(int)RelayId::COUNT];
  uint32_t _watchdogMs[(int)RelayId::COUNT];

  void writePin(int i, bool on) {
    uint8_t pin = _pin[i];
    if (pin == 255) return;
    bool level = _activeHigh[i] ? on : !on;
    digitalWrite(pin, level ? HIGH : LOW);
  }
};
