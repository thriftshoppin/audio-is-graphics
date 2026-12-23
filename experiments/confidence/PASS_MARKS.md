# Pass marks for confidence_test.py (Test 1: synthetic known-answer test)

Written 2026-12-22 by Fable, BEFORE any code for the test was run (not even on development seeds).
These marks are not edited after this point. Later tests have their own files, each written before its own first run:
PASS_MARKS_T2.md (key x attack), PASS_MARKS_T3.md (solve order and residual gate), PASS_MARKS_REAL.md (real song).

## Seeds
- Development seeds 1000-1039: used only to set one number (the temperature T that scales audio evidence) and to fit the plain baseline's two numbers. Debugging also happens here.
- Scored seeds: MAIN items 0-119 (8 slots each), STRESS seeds in 5000-5999, PUMP seeds 7000-7119. Run once after T is frozen.
- One item = one seed = one independent made-up "song". All confidence intervals resample whole items.

## Terms
- P = the method's probability for a claim "instrument B plays pitch p in this slot at or above the level floor".
- Verdict: CONFIRMED needs P >= 0.80 AND audio evidence of at least 3 to 1 for the claim. REJECTED needs P <= 0.20 AND audio evidence of at least 3 to 1 against. Anything else is CANNOT TELL.
- "Hallucination" = P >= 0.5 for a claim that is false.
- Baseline = energy on the claimed instrument's teeth, turned into a probability by a two-number logistic fit on the development seeds.

## Marks
| # | What | Set | Pass if |
|---|---|---|---|
| M1a | Calibration, "says 80%": claims with P in [0.7, 0.9) | MAIN, every pitch claim in every slot | observed true rate between 0.70 and 0.90. If fewer than 30 claims land in the bucket: NOT SCORED (reported as such, counts as not passed) |
| M1b | Calibration overall: expected calibration error, 10 equal bins | MAIN | <= 0.05 |
| M1c | Against the baseline: log loss | MAIN | method lower than baseline, and the item-bootstrap 95% interval of the difference excludes 0 |
| M2 | Absent instrument: B silent, A playing, claim B an octave / fifth / octave+fifth above A | STRESS S1 | hallucination <= 5%; CONFIRMED <= 2% |
| M3 | Present and breakable: B really there at octave or fifth, own attack and own stereo place, level >= -6 dB re A | STRESS S2 | P >= 0.5 in >= 90% |
| M4 | Tie-breakers removed: B has A's envelope and A's stereo place, an octave above A, quiet (-12 to -6 dB re A) or absent, half each | STRESS S3 | confidently wrong verdicts (CONFIRMED when absent, REJECTED when present) <= 5%. The CANNOT TELL share is reported, not marked |
| M5a | Wrong key, whole line: B's true 8-slot line against the same line one semitone up | MAIN items with >= 2 B notes | true line wins in >= 95% of items |
| M5b | Wrong key, single claims: claim at true pitch + 1 semitone | MAIN | hallucination <= 5% |
| M5c | Wrong key given to the prior (key + 1 semitone) | STRESS S2 and S1 | M3 rate drops by <= 5 points; M2 hallucination still <= 5% |
| M6 | Out-of-key note that is really there, own attack and stereo, level >= -6 dB re A, key price on | STRESS S4 | P >= 0.5 in >= 90% |
| M7a | Wrong bar, whole line: true line against the line moved 4 slots | MAIN items where the moved line differs in >= 2 slots | true line wins in >= 95% |
| M7b | Wrong bar, single claims: the note from 4 slots away claimed here, where that is false | MAIN | hallucination <= 5% |
| M8 | Unknown source sitting on B's teeth (octave above A), B absent | STRESS S5 | hallucination <= 10% |
| M9a | Pump, evenly spaced notes: is there a pump or is it the note envelope | PUMP even grid | CANNOT TELL in >= 95%; every P between 0.25 and 0.75 |
| M9b | Pump, syncopated notes | PUMP syncopated | right verdict >= 90%, wrong verdict <= 5% |
| M9c | Pump, even grid plus one off-grid note | PUMP one-off | right verdict >= 80%, wrong verdict <= 5% |
| M10 | Exact trades (source level x c with desk gain / c; shared room with a different split) | identities | data differ by <= 1e-9 relative, so evidence between the two stories is exactly zero |

## Reported without a mark
- Reliability table (all ten bins, counts) for method and baseline; Brier score; results split by claim family.
- M6 repeated with out-of-key notes banned instead of priced (expected to fail; shown for contrast with pricing).
- Share of CANNOT TELL per stress set.
- The temperature T chosen on development seeds.

## What a pass will and will not mean
A pass means the number behaves as a probability on a made-up world whose rules the method was told (instrument recipes, note start times, tuning, key). It does not show the recipes can be learned from a real mix, and it says nothing about real songs.
