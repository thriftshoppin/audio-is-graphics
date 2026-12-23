# Addendum to PASS_MARKS.md (Test 1), written before any scored run

Written 2026-12-22 by Fable. PASS_MARKS.md is unchanged. Nothing has been run on scored seeds yet.
Why: a code check on non-scored seeds (100000 and up, 10 items) showed two weaknesses in the test world, not in the marks:
1. The world is easy. Almost every probability comes out near 0 or 1, so the "says 80%" bucket (M1a) is likely to be empty and unscorable.
2. Stress set S3 is not a true tie. Instrument A stops at 10 harmonics, so an octave-up B still has clear teeth above A's top one.
These two extra sets are added. Their marks are fixed here. The original marks still stand and are still reported, including M1a if it turns out unscorable.

| # | What | Set | Pass if |
|---|---|---|---|
| M1a-h | "Says 80%" in a noisier world (background 20 dB louder: white 0.04, pink 0.30), temperature NOT refitted | MAIN-HARD, seeds 200-279 | true rate in the [0.7, 0.9) bucket between 0.70 and 0.90; fewer than 30 claims = NOT SCORED = not passed |
| M1b-h | Calibration error, same set | MAIN-HARD | <= 0.05 |
| M1c-h | Log loss against the baseline (baseline also not refitted) | MAIN-HARD | lower, item-bootstrap 95% interval excludes 0 |
| M4b | True shared-teeth case: as S3, but B has only 5 harmonics, so every B tooth sits under an A tooth, same envelope, same stereo place | STRESS S6, seeds 5500-5512 | confidently wrong verdicts <= 5%. CANNOT TELL share and the P values for present vs absent are reported, not marked |

Also reported without a mark: focus-claim calibration (claims at B's true pitch or at the octave/fifth above A) in both MAIN and MAIN-HARD.

## Second addition, still before any scored run
The code check of the first addition (non-scored seeds 100200-100205) put 1 claim of 1,152 in the 80% bucket in the noisier world too. Pitch claims in this world are mostly sharp, so middling probabilities need a population of graded hard cases.

| # | What | Set | Pass if |
|---|---|---|---|
| M1a-g | "Says 80%" on graded shared-teeth cases: as S6 (B on A's teeth only, same envelope and stereo place, an octave up), B there in 35.5% of slots (the price list's own odds of "octave above A" against "absent"), level -12 to +3 dB re A | STRESS S7, seeds 5600-5639, the octave claim in each slot (320 claims) | true rate in the [0.7, 0.9) bucket between 0.70 and 0.90; fewer than 30 claims = NOT SCORED = not passed |
| M1b-g | Calibration error on the same claims | S7 | <= 0.10 (looser than M1b because only 320 claims) |
