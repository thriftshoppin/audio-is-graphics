# Pass marks for Test 2: "key conditioned on attack" (confidence_test2.py)

Written 2026-12-22 by Fable before Test 2 code was run on any seed. Separate from Test 1; Test 1's marks are untouched.
This test checks a stated hypothesis from Mac. It can come out "not supported".

## The hypothesis, in two readings
- Reading 1 (order of operations): judge the attack on the candidate's own harmonics at the candidate's own start time, and apply the key price to that event. Against it: the same three clues added as separate terms (harmonics without shape, a key price, and a broadband "something started" detector).
- Reading 2 (statistics): how strongly the key applies depends on the attack. That can only help if the music really has that link. So it is tested in two made-up worlds: IND (pitch choice has nothing to do with when the note starts) and INT (notes starting on the slot are strongly in key, notes starting late are free).

## Variants (same engine, same stereo place for both instruments so stereo gives no help)
a harmonics only | b + key | c + broadband attack term | d + key + broadband attack term (separate terms) | e event model with key | f event model without key | e2 event model with attack-dependent key price.
Controls on e: key one semitone wrong; candidate start times moved 50 ms off the true ones.
Each variant gets its own temperature, fitted on development seeds of the same world (2000-2011 IND, 2100-2111 INT). Scored seeds: 3000-3039 IND, 3100-3139 INT. Intervals resample whole items.
Speed-up used in this test only: for each slot only the two best bass pitches (plus "bass absent") are carried into the joint table.

## Marks
| # | Claim | Pass (= supported) if |
|---|---|---|
| K1 | Reading 1: e beats d | IND world: log loss of e lower than d, item-bootstrap 95% interval of the difference excludes 0, and top-1 accuracy of e not lower than d |
| K2 | The gain in K1 is really about attack timing | moving the candidate start times off by 50 ms loses at least half of the e-minus-d log-loss gain |
| K3 | Key adds something inside the event model: e beats f | IND world: log loss of e lower than f, interval excludes 0 |
| K4 | The gain in K3 is really the key | with the wrong key, at least half of the e-minus-f gain is lost |
| K5 | Reading 2 where the link exists: e2 beats e | INT world: log loss lower, interval excludes 0 |
| K6 | Reading 2 where the link does not exist: e2 does not beat e | IND world: e2 not lower than e with an interval that excludes 0 |
| K7 | Out-of-key note that is really there stays possible (level >= -6 dB re A) | P >= 0.5 in >= 90% under e (IND) and under e2 (INT) |

Mac's statement as relayed ("holds only if (e) beats (d) on fresh items, and a wrong key or shifted attacks remove the gain") = K1 and K2 and K4 all pass.

## Reported without a mark
- Log loss, Brier, calibration error and top-1 accuracy for every variant in both worlds.
- Two instruments attacking together on an octave or fifth: accuracy when B has its own attack shape against when B has A's shape (timing cannot help in either; shape can only help in the first).
- How much of e's gain over d comes without any key (f against c).

## Limits stated in advance
Made-up worlds only. Whether real music has the INT link is a fact about music, not something this test can show. Note start candidates are three fixed times; real onsets must be detected.
