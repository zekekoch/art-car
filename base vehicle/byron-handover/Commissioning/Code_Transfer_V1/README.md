# Code_Transfer_V1 — Loha Dragon Arduino Mega 2560

**Prepared:** 2026-10-28  
**Purpose:** Reproducible source transfer and version reconciliation; **not a release candidate or operational approval**.

## Source-of-truth comparison

1. **Most recent generated candidate (experimental):** `LohaDragon_v2_4_35_Steering_6Turn.zip`, derived from the user's v2.4.35 geared steering sketch. The Arduino `.ino` is byte-identical to the three-turn candidate in the prior ZIP; only its accompanying configuration changes the travel limit. In this transfer copy, only the file-name-associated header notes were updated to correct an obsolete ±540° comment and warn about the driver fault. No steering/traction/brake executable statements were edited.
2. **Last user-supplied working starting point:** `Loha_Dragon_v2_4_35_GEARED_STEERING.ino` with `LohaDriveConfig(1).h`, preserved under `REFERENCE_Last_User_Supplied_v2_4_35/`. This was reported functioning in steering and at `step=0` with wheels physically centered; it is not a verified safe release.
3. **Frozen traction architecture:** v2.4.34 direction-unlock architecture locally modified. Its exact as-operated compiled binaries / hashes are not available; do not mistake any generated ZIP for an authenticated traction baseline.

## Contents

- `Code_Transfer_V1.ino` plus `LohaDriveConfig.h`: latest experimental matched pair for source archival and review. Arduino IDE folder name matches the `.ino`.
- `REFERENCE_Last_User_Supplied_v2_4_35/`: independently uploaded older baseline files. To compile this reference, copy both files into an appropriately named sketch directory; do not mix headers.
- `SOURCE_Experimental_6Turn_Unmodified.zip`: original latest generated artifact as archived, without the documentation-only changes.
- `SHA256SUMS.txt`: source transfer checksums.

## Experimental settings

| Field | Latest experimental | Last user-supplied reference |
|---|---:|---:|
| Configured angle limit each side | ±1080° | ±360° |
| Limit per side | ±144,000 commanded pulses | ±48,000 pulses |
| Maximum STEP rate | 12,000 Hz | 8,000 Hz |
| CL86T direction inversion | 1 | Not provided as named parameter |
| Initial center | software step=0; NOT sensor-referenced | software step=0; NOT sensor-referenced |

All angles are nominal gearbox-output estimates derived from 30:1 and 1600 input pulses per motor revolution. Physical wheel angles need independent measurement.

## Latest test evidence and safety hold

- Left physical stop at `step=-48936`, `angleDeg=-367.02`; **CL86T driver alarm** occurred after hard-stop contact and reset. This can invalidate software position.
- Right commanded soft limit `step=+144000`, `angleDeg=+1080`, `reason=SOFT_LIMIT`, despite wheels reported approximately centered. This was **not** a measured 1080° mechanical rotation.
- Subsequent stepper motion was reported absent; alarm state and lost physical reference not yet resolved.
- Driver alarm need not set Arduino's `fault=0x0`: no verified direct alarm input exists.

**HOLD:** Do not run the experimental six-turn build on the loaded steering system. Do not increase limits or repeatedly command motion at a physical stop. First electrically isolate traction, clear and characterize CL86T fault, verify motor/gearbox/linkage and true mechanical center, add physical position/homing or other fault-aware reference and driver alarm feedback, and establish left/right safe limits with margin. Further engineering review and bench testing required.

## Validation status

Static file/linkage checks performed (matching include, named steering settings, archive checksums). **No Arduino compiler, driver-specific toolchain or hardware test was available**. Compile and hardware tests are still pending.
