STEERING UPDATE — bench commissioning only, traction power physically isolated

1. Physical output direction reversed via STEER_DIR_INVERTED=1.
2. On EACH power-up, steering is disabled until center is confirmed.
3. With power isolated, locate the midpoint between verified safe physical end positions and position the wheels there. Do not force the gearbox or linkage.
4. Establish PS2 link; right stick neutral, steering stopped; press L2 once. Serial monitor: STEER CENTER CONFIRMED / zeroOK=1.
5. Briefly nudge right stick to confirm wheels turn RIGHT; nudge left to confirm LEFT. If opposite, set STEER_DIR_INVERTED=0.
6. Verify physically safe and symmetric left/right movements at low speed before permitting full travel.
7. R3 auto-center uses the L2-confirmed zero and does not detect true physical center.

CRITICAL: 45-degree logical limit calculates only 6000 pulses each way with assumed 1600 pulses/rev and 30:1 gearing, yet reported 720 degrees of actual shaft motion conflicts with that model. STOP and verify actual hardware and physical stops; do not rely on 45-degree limit for safety until reconciled. No limit switches or absolute position feedback exist; missed steps or manually rotated shaft invalidate software position.
No change to Sevcon, FS1, DAC, braking or PS2 traction controls. The package was not compiled against the physical target libraries.
