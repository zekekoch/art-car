Loha Dragon v2.4.35 Steering 6Turn — extended-limit bench revision

CHANGE ONLY: STEER_MAX_ANGLE_DEG from 540L to 1080L, increasing software limits from +/-72000 to +/-144000 commanded pulses.
At nominal 30:1 and 1600 pulses per motor revolution this corresponds to +/-1080 deg from center, 2160 deg end-to-end (6 output revolutions).
Unchanged: steering direction inversion=1; max pulse rate=12000 Hz; acceleration/deceleration, joystick, braking, traction, FS1 logic.
IMPORTANT: No additional hardware limit sensing is present. Position is derived from pulses, not an actual shaft encoder. Do not command an unsafe mechanical range. Physically isolate traction and verify clearances before testing.
If you meant 1080 degrees total END-TO-END, return to previous 540L setting.
Always open the .ino from this sketch folder and keep the LohaDriveConfig.h in the same folder.
