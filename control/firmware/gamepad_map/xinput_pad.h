// A USBHost_t36 driver for a wired XInput (Xbox 360 protocol) gamepad, such as
// the 8BitDo SN30 Pro USB in its X-input mode (VID:PID 045E:028E).
//
// USBHost_t36's own JoystickController (Teensyduino 1.59, package 1.62.0) claims
// this gamepad but mis-parses it: it runs Switch Pro stick calibration over the
// sticks, which zeroes them, and stores the left trigger in axis 6 while flagging
// axis 4. This driver reads the 20-byte report as it is.
//
// Report, from the interrupt IN endpoint:
//   byte 0      0x00 (report type)
//   byte 1      0x14 (length, 20)
//   bytes 2-3   buttons, little-endian
//   byte 4      left trigger, 0 to 255
//   byte 5      right trigger, 0 to 255
//   bytes 6-13  left X, left Y, right X, right Y: signed 16-bit, little-endian,
//               up and right positive
//   bytes 14-19 unused by the protocol

#pragma once
#include <USBHost_t36.h>

class XInputPad : public USBDriver {
public:
  static const int REPORT_LEN = 20;

  struct State {
    uint16_t buttons;
    uint8_t  lt, rt;
    int16_t  lx, ly, rx, ry;
    uint8_t  raw[REPORT_LEN];
  };

  XInputPad(USBHost &host) { init(); }

  // True once since the last report arrived. Fills s with the latest state.
  bool read(State &s) {
    __disable_irq();
    bool f = fresh_;
    fresh_ = false;
    s = state_;
    __enable_irq();
    return f;
  }
  uint32_t reports() { return reports_; }

protected:
  bool claim(Device_t *dev, int type, const uint8_t *d, uint32_t len) override {
    if (type != 1 || len < 9 + 7) return false;                       // interface level only
    if (d[5] != 0xFF || d[6] != 0x5D || d[7] != 0x01) return false;   // XInput gamepad interface
    uint32_t i = 9;
    while (i + 2 <= len && d[i] >= 2) {
      // endpoint descriptor, interrupt, IN
      if (d[i] == 7 && d[i + 1] == 5 && i + 7 <= len && (d[i + 2] & 0x80) && (d[i + 3] & 3) == 3) {
        uint32_t size = d[i + 4] | (d[i + 5] << 8);
        if (size > sizeof(rxbuf_)) return false;
        rxsize_ = size;
        rxpipe_ = new_Pipe(dev, 3, d[i + 2] & 15, 1, size, d[i + 6]);
        if (!rxpipe_) return false;
        rxpipe_->callback_function = rx_callback;
        memset(&state_, 0, sizeof(state_));
        fresh_ = false;
        reports_ = 0;
        queue_Data_Transfer(rxpipe_, rxbuf_, rxsize_, this);
        return true;
      }
      i += d[i];
    }
    return false;
  }

  void disconnect() override { rxpipe_ = nullptr; }

private:
  void init() {
    contribute_Pipes(mypipes_, sizeof(mypipes_) / sizeof(Pipe_t));
    contribute_Transfers(mytransfers_, sizeof(mytransfers_) / sizeof(Transfer_t));
    contribute_String_Buffers(mystrbufs_, sizeof(mystrbufs_) / sizeof(strbuf_t));
    driver_ready_for_device(this);
  }

  static void rx_callback(const Transfer_t *t) {
    if (t->driver) ((XInputPad *)(t->driver))->rx_data(t);
  }

  void rx_data(const Transfer_t *t) {
    const uint8_t *b = (const uint8_t *)t->buffer;
    uint32_t n = t->length - ((t->qtd.token >> 16) & 0x7FFF);          // bytes received
    if (n >= 14 && b[0] == 0x00) {
      State s;
      memset(&s, 0, sizeof(s));
      memcpy(s.raw, b, n < (uint32_t)REPORT_LEN ? n : REPORT_LEN);
      s.buttons = b[2] | (b[3] << 8);
      s.lt = b[4];
      s.rt = b[5];
      s.lx = (int16_t)(b[6]  | (b[7]  << 8));
      s.ly = (int16_t)(b[8]  | (b[9]  << 8));
      s.rx = (int16_t)(b[10] | (b[11] << 8));
      s.ry = (int16_t)(b[12] | (b[13] << 8));
      state_ = s;
      fresh_ = true;
      reports_++;
    }
    queue_Data_Transfer(rxpipe_, rxbuf_, rxsize_, this);
  }

  Pipe_t *rxpipe_ = nullptr;
  uint32_t rxsize_ = 0;
  uint8_t rxbuf_[64];
  State state_;   // read with interrupts off
  volatile bool fresh_ = false;
  volatile uint32_t reports_ = 0;
  Pipe_t mypipes_[2] __attribute__((aligned(32)));
  Transfer_t mytransfers_[4] __attribute__((aligned(32)));
  strbuf_t mystrbufs_[1];
};
