# Pass marks for Test 3: solve order ("velocity as order of importance") and the residual gate (confidence_test3.py)

Written 2026-12-22 by Fable before Test 3 code was run on any seed. Separate from Tests 1 and 2.
Solve order is a hypothesis about procedure, not about confidence: loud does not mean correctly identified.

## Setup
Three parts per slot, same stereo place: A (bass, loud), B (an octave or octave+fifth above A, 3-9 dB down), C (quiet, 12-20 dB below A, on teeth it shares with A, there in half the slots). Pitches and recipes are given; levels and whether C is there are not.
Scored seeds 8000-8039 (40 items x 8 slots). No development seeds: the temperature is the one frozen in Test 1, and the gate thresholds below are fixed here.
"Level" here is level in the mix. It is not note velocity: channel gain, pump and mastering sit between the two.

## Procedures
Orders: loudest first, clearest first (loudest relative to what overlaps it on its own teeth), random, quietest first. Each: plain peel; with a re-fit of earlier parts after each pull; with the gate; with gate and re-fit. Plus the joint solve (all parts in one fit, no order).

## The gate (fixed in advance)
After a part X is pulled:
1. Over-subtraction: X's teeth that no not-yet-pulled part touches ("clear teeth") predict, through X's skyline, how much X should hold on its shared teeth. If X took more than 2x that power (3 dB), the gate trips. Action: re-estimate X together with the overlapping parts in one fit.
2. Under-subtraction: evidence for X's fingerprint left in the residual, minus the same for a fingerprint one semitone off (chance baseline). If above 3 nats, the gate trips. Action: pull X once more from the residual.
3. If X has no clear teeth, the gate says "cannot judge". Every later claim made in that slot has its audio evidence halved. The same happens if a tripped gate is still tripped after its action.
This is a held-out-teeth check, not a held-out-notes check: slots here hold one note per part. Said in advance.

## Marks
| # | Claim | Pass (= supported) if |
|---|---|---|
| V1 | Loudest first beats quietest first (plain peel) | quiet-part (C) error lower, item-bootstrap 95% interval of the difference excludes 0, and false finds of C not higher |
| V2 | The joint solve is at least as good as the best ordered plain peel | C error not higher (interval of the difference includes 0 or favours joint) and false finds not higher |
| V3 | The gate earns its place | loudest-first with gate has lower C error than without (interval excludes 0) and false finds not higher |
| V4 | Later confidence reflects earlier error | false finds of C <= 10% for the joint solve and for every gated procedure |
| V5 | Re-fit helps | C error lower with re-fit than plain (interval excludes 0) for at least 3 of the 4 orders |

## Reported without a mark
C error, B error, false finds, misses and calibration error for all 17 procedures; how often each gate rule trips; clearest-first against loudest-first.
C error = error power of the estimated C waveform over true C power, in dB, on slots where C is there.
False find = P(C there) >= 0.5 on a slot where C is absent.
