# make            build m2_safety.hex
# make test       run the logic test on this computer
# make fuses      set the brown-out detector (once per chip)
# make flash      program the chip
AVR ?= $(HOME)/Library/Arduino15/packages/arduino/tools/avr-gcc/7.3.0-atmel3.6.1-arduino7/bin/
PROGRAMMER ?= usbasp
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
	avrdude -c $(PROGRAMMER) -p t84 -U lfuse:w:0x62:m -U hfuse:w:0xDD:m -U efuse:w:0xFF:m
flash: m2_safety.hex
	avrdude -c $(PROGRAMMER) -p t84 -U flash:w:$<:i
clean:
	rm -f m2_safety.elf m2_safety.hex test_host
.PHONY: all test fuses flash clean
