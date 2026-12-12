# Host tests for the drive logic. The sketch itself builds with arduino-cli or the Arduino IDE (Teensy 4.1).
CXX ?= c++
test: test_host
	./test_host
test_host: test_host.cpp drive_logic.h
	$(CXX) -std=c++17 -Wall -Wextra -O1 -o $@ test_host.cpp
clean:
	rm -f test_host
.PHONY: test clean
