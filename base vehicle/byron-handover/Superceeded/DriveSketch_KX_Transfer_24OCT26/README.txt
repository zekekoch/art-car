Loha Dragon v2.4.34 — Direction unlock / persistent lock removed

Direction relay map: FWD D5, REV D6, FS1 D4; active-LOW.
Triangle DAC target unchanged: 1195 counts, approximately 1.459V for a 5V reference.

CHANGES
- Removed armDirectionLock and the L1-held reset requirement entirely from the active unified direction routine.
- Direction selection no longer remains blocked by a previous Forward selection.
- Retained neutral DAC prior to direction selection, FS1-open switching, and physical D4 R1/FS1 sequencing.
- Retained requirement to release and press Triangle again after FS1 authorization.
- Preserved brake, fault, and PS2-link inhibit checks.
- Updated legacy FS1=EXTERNAL diagnostics to FS1=GPIO_D4.
- Direction diagnostic prefix: UNIFIED_DRIVE_2434_DIRECTION_UNLOCK.

SAFETY: The motor speed is NOT verified by this sketch. A direct joystick reversal can
select the opposite relay after breaking the earlier contact, even if the motor is still
spinning. DO NOT RUN POWERED TRACTION with this revision until a verified stopped-state
interlock or equivalent independent safety mechanism has been installed and tested.

No arduino-cli or hardware compile/test was available. Static checks only.
