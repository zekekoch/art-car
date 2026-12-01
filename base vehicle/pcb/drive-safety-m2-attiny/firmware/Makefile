# make            build m2_safety.hex
# make test       run the logic test on this computer
# make fuses      set the brown-out detector (once per chip)
# make flash      program the chip
# make lamptest   BENCH ONLY: flash an LED test that ignores the heartbeat (raises EN and APPLY);
#                 never with M3 or M5 connected. Run make flash afterwards to restore the real firmware.
AVR ?= $(HOME)/Library/Arduino15/packages/arduino/tools/avr-gcc/7.3.0-atmel3.6.1-arduino7/bin/
# avrdude that ships with the Arduino IDE; set AVRDUDE=avrdude to use one on your PATH instead
AVRDUDE ?= $(HOME)/Library/Arduino15/packages/arduino/tools/avrdude/8.0.0-arduino1/bin/avrdude
PROGRAMMER ?= usbtiny
MCU = attiny84a

all: m2_safety.hex
m2_safety.elf: m2_safety.c m2_logic.h
	$(AVR)avr-gcc -mmcu=$(MCU) -DF_CPU=1000000UL -Os -Wall -Wextra -std=gnu99 -o $@ m2_safety.c
m2_safety.hex: m2_safety.elf
	$(AVR)avr-objcopy -O ihex -R .eeprom $< $@
	$(AVR)avr-size $<
test: test_host.c m2_logic.h
	cc -Wall -Wextra -o test_host test_host.c && ./test_host
fuses:
	$(AVRDUDE) -c $(PROGRAMMER) -p t84 -U lfuse:w:0x62:m -U hfuse:w:0xDD:m -U efuse:w:0xFF:m
flash: m2_safety.hex
	$(AVRDUDE) -c $(PROGRAMMER) -p t84 -U flash:w:$<:i
lamp_test.hex: lamp_test.c
	$(AVR)avr-gcc -mmcu=$(MCU) -DF_CPU=1000000UL -Os -Wall -Wextra -std=gnu99 -o lamp_test.elf lamp_test.c
	$(AVR)avr-objcopy -O ihex -R .eeprom lamp_test.elf $@
	$(AVR)avr-size lamp_test.elf
lamptest: lamp_test.hex
	$(AVRDUDE) -c $(PROGRAMMER) -p t84 -U flash:w:$<:i
clean:
	rm -f m2_safety.elf m2_safety.hex test_host lamp_test.elf lamp_test.hex
.PHONY: all test fuses flash lamptest clean
