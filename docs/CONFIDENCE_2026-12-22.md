# What does confidence attach to?
2026-12-22 | Question from Lehman (Mac) McLemore | Answered and tested by Claude (Fable 5.2) | AI-assisted research; see LICENSE

Status words: PROVEN (algebra, or exact to machine precision), MEASURED (run for this note; code and results in `experiments/confidence/`), GUESSED.

## The question
The project has many views of a mix: the harmonic comb, attacks, stereo, repeats, the key. It had no defined thing for a confidence value to be *about*, and no scale that could be checked. This note defines both, tests them on made-up audio with known answers, and reports what failed.

## Short answer
1. Confidence attaches to a **claim about an event**: "source S plays note p from t0 to t1 at or above level L", judged against **named rivals**. The rivals always include "S is absent" and "something unknown is there instead".
2. The number is **how much better the claim's whole story predicts audio it was not fitted to than the best rival story does**. That is the evidence. It comes from audio only.
3. Musical rules (key, usual intervals, kind of instrument) are a **price list** in a separate column. A price alone can never confirm a claim.
4. A tooth (one harmonic over one stretch of time) is where the data lives, not where the claim lives.
5. When two stories predict the same audio the evidence is exactly zero and the answer is **cannot tell**.

Tested: it refuses well and it ranks well. It is **not yet a calibrated probability**; that mark failed.

## Why not one confidence per tooth
PROVEN. On a tooth two sources share, with the same envelope and stereo place, the mix holds one complex number X = a + b. Any split (a + d, b - d) gives the same X. No data from that tooth prefers a split. In `confidence_method.py` this appears as two identical columns in the fitting matrix; the algebra only sees their sum.
So a shared tooth can only be settled from the source's other teeth, other notes and its recipe. The note is the smallest thing evidence can support. The split of a shared tooth is a derived amplitude with an interval, not a fact with its own confidence. "How much cancelled" inside one shared cell is not observable from that cell.
MEASURED: a presence claim with no stated level cannot be refuted, because a source far under another on the same teeth predicts the same audio as "absent". Every presence claim therefore carries a level floor.

## The object
A claim has: the source and its identity level; pitch, start, end; a level floor; the recipe used and where it was learned (never the audio being scored); the rival set; the window scored.
Identity has three levels, each with its own answer: **band** (the kind of instrument, judged relative to what else plays), **shade** (the exact sound: skyline, envelope, stereo place), and **note**. Band can be CONFIRMED while shade is CANNOT TELL. Never force the shade.
A **story** is a complete explanation of the window, all sources at once. Claims are compared through stories, because one source's teeth cannot be scored without saying what else sits on them.

## The scale

    evidence(C) = log [ p(window | C) / p(window | not C) ]     audio only
    price(C)    = log [ prior(C) / prior(not C) ]               key, intervals, band rules, base rates
    confidence  = 1 / (1 + exp(-(evidence + price)))

- Anything a story fits must be fitted on other audio. If nothing is fitted to the window, predictive probability and marginal likelihood are the same number. In the test, levels are a grid that is summed, not fitted.
- One temperature T multiplies the evidence (0.35, set on development seeds only), because a model simpler than the world is over-confident on paper.
- Verdict: CONFIRMED needs confidence >= 0.80 **and** evidence >= log 3. REJECTED needs confidence <= 0.20 **and** evidence <= -log 3. Otherwise CANNOT TELL. The second condition stops a strong prior from manufacturing certainty.
- Earned means: over independent items, claims given 80% are right about 80% of the time. Passes of one loop are not independent items.

## How the views combine
They are not voters. Comb, skyline, attack, stereo and repeats are parts of one forward model predicting the same cells. Each cell is counted once, in one likelihood. Multiplying a comb confidence by an attack confidence by a stereo confidence counts the same samples three times.
- Comb: which cells should hold energy. Breaks wrong pitch, wrong key, wrong bar.
- Skyline: predicted power per tooth. Helps only as far as the recipe is known.
- Attack / envelope: the time shape of each tooth. Breaks shared teeth when shapes or start times differ.
- Stereo: left/right gains. Breaks shared teeth when places differ and are known.
- Repeats: more windows under one recipe. Beat noise, not model error.
- Key, intervals, band: price only, and only independent if not read from the bars being scored.
Roll-up: a note story predicts all its teeth at once (no tooth-to-note roll-up). Lines are compared as whole lines against whole rival lines with the recipe held fixed. Error bars count independent items.

## Ambiguity table
| Pair | The trade | What breaks it | Otherwise |
|---|---|---|---|
| Note envelope vs pump | y = v_n + e(age) + g(song time); with notes evenly spaced at the pump's period, any shape of that period moves freely between e and g. Exact. MEASURED | one off-grid note; a second source through the same pump | tie; report e + g as one curve |
| Shared room vs source | O = (1+H)(A+B) sees only the sum; exact, PROVEN (4e-16) | separate sends; a dry passage | the split is not helped by the room |
| Source level vs desk gain | level x c, gain / c; exact, PROVEN (1e-16) | nothing; anchor by convention | claim relative levels only |
| Velocity vs level in the mix | gain, pump and mastering also change level | the skyline change that comes with velocity, within one source | relative only |
| Octave part on a lower part's teeth | X_2k = a_2k + b_k | different start, shape or known place; a smooth lower skyline; clear teeth above the lower part's top tooth | tie. MEASURED: 100% "cannot tell" |
| Fifth | every 2nd upper tooth on every 3rd lower tooth | the upper part's clear odd teeth | tie only under the noise |
| Hollow (square-like) lower part at the octave | its even teeth are near zero by recipe | attack or stereo only | must say cannot tell. Not tested |
| Skyline vs channel EQ | H_k x c_k, EQ / c_k | several pitches of one source | tie for a one-pitch source |
| Onset vs channel delay | onset - d, delay + d | another source on the same clock | convention |

## Method tested
`confidence_method.py`. One 0.4 s stereo slot. Each source partial is an envelope-shaped sinusoid with random phase (complex Gaussian amplitude, variance from the skyline and a level on a grid), scaled by the source's left/right gains. Noise floor: running median of the slot's own spectrum. Log evidence of a story against noise only: u^H M^-1 u - log det M with M = I + D^1/2 G D^1/2. Stories: instrument A absent or at one of 12 pitches, crossed with instrument B absent, at one of 24 pitches, or an unknown harmonic source (flat skyline, free stereo) at one of 24 pitches.
The method is told the recipes, the note start times, the tuning and the key. Learning them is not tested.

## Results (MEASURED; pass marks were written before each run)
All marks: `figures/confidence/6_all_marks.png`.

**Test 1, the number.** 120 made-up songs, 23,040 pitch claims, plus a noisier set and stress sets.
- Absent instrument: 0% false finds of 312. Wrong key: 0% of 538. Wrong bar: 0% of 528. Unknown source on the claimed teeth: 0% of 104. Present at octave or fifth with its own attack and place: 100% found of 104. Out-of-key note that is really there: 100% found when priced, 73% when banned.
- True shared teeth: 100% "cannot tell" of 104, none confidently wrong. Pump vs envelope on an even grid: 100% "cannot tell"; with one off-grid note or syncopation: 100% right.
- **Failed: calibration at 80%.** In the normal world 0 claims landed between 0.7 and 0.9 (unscorable). On graded hard cases, 32 claims did and all 32 were true (allowed: 70-90%); calibration error 0.238 against a mark of 0.10. The number sorted those cases perfectly (all 89 claims given 0.4 or more were true; 10% of the 231 given less) but is squeezed toward the prior.
- Graphs: `1_calibration.png`, `2_known_answer_cases.png`, `3_cannot_tell.png`.

**Test 2, key in relation to attack.** 40 songs per world.
- Harmonics, key and a broadband attack detector as separate terms: 67% of slots right. One event model that judges the attack on the candidate's own harmonics at its own start time: 99.7%. Moving candidate starts 50 ms off: back to 67%.
- Key inside the event model: no measurable effect (log-loss difference -0.00008, interval includes 0). A wrong key cost nothing. A key price that depends on the attack did not help significantly even in a world built so that it should.
- So "key conditioned on attack" is **not supported as stated**. The supported part is attack-on-own-teeth. The world was easy for the event model, which left the key little room; a harder world could differ.
- Graph: `4_key_and_attack.png`.

**Test 3, solve order and a residual check.** Three parts on shared teeth, the quiet one present in half of 320 slots.
- Joint solve (overlapping parts fitted together): quiet-part error -17.8 dB, false finds 2.5%.
- Loudest first, plain peel: -0.5 dB, 37%. Random: +0.4 dB, 79%. Quietest first: +2.1 dB, 100%.
- So loudest first beats the other orders, and every peel is far worse than the joint solve.
- **Failed:** the residual check as specified. It cleaned the pulled parts (middle-part error -0.9 to -19.6 dB) and raised false finds on the quiet part from 37% to 58%. The leftover from an imperfect pull imitates a quiet part, and the check did not pass that uncertainty on.
- Graph: `5_peel_order.png`.

**One real song, frozen method, nothing refitted** (private recording; no audio or song data here). A synthetic sound with a known recipe was planted at random beats.
- Found at equal level: 88.8% of 80. At 6 dB down: 77.3% of 88. Wrong key 0% of 246. Wrong bar 0.8% of 238. Log loss beat the baseline.
- **Failed:** 13.0% of 169 empty slots gave a false find (mark: 10%). Calibration error of the best guess 0.157 (mark: 0.10). Misses were confident rejections, not "cannot tell". The temperature from the made-up world is too hot for real music.
- A held-out-bars check of the song's own low line passed its four marks; this mostly measures repetition and does not identify an instrument.

## Corrections the formula sheet needs (`docs/FORMULA_SHEET.md`)
1. Add an observation model: Y = F(theta, q, D) + N, N ~ CN(0, nu(f,u)); L = -log p(Y | theta, q, D). Without a noise term a residual has no scale and cannot become a confidence.
2. Define HeldOutImprovement as the log predictive ratio against the best named rival, per independent block, with a level floor.
3. Define the statuses by that number: AMBIGUOUS when |evidence| < log 3 between claim and a rival; INSUFFICIENT_EVIDENCE when the claim's predicted energy is under the floor; CONTRADICTION when evidence <= -log 3; PASS when evidence >= log 3 and no rival is within log 3.
4. Add "absent" and "unknown" as explicit rivals. As written, eta(tau) can absorb anything for free.
5. State the shared-tooth rule beside the cross-term formula: with free starting phases a shared tooth yields only the sum.
6. Give the two-source stereo formula its conditions (signatures known and different) and its tie.
7. Replace "high canonical correlation forces AMBIGUOUS" with the null space of the forward model on the onsets actually present.
8. S_i needs a per-note performance index: Enigma(theta_i, q_{i,n}, t - t_n).
9. Keep velocity gain g(v) and desk gain apart in the text; only their product is seen.

## Structure
The sheet is narrow at its two ends, not in its middle. Below, it lacks the observation layer (item 1). Above, it lacks an existence layer: which sources and notes exist, with "absent" and "unknown" allowed and priced. A continuous fit turns a level down; it never says "absent". Order of operations supported by Tests 2 and 3: fix clock and floor; propose what exists; fit overlapping parts together; compare proposals on audio they were not fitted to; peel last, for listening.

## Limits
- Made-up audio. Recipes, note starts, tuning and key were given.
- Random phase and a loose (power-only) use of the skyline; exact tuning; at most three sources; no saturation, compression or clipping.
- One temperature did not fit both easy and hard cases, and did not carry to real music.
- One real song, planted sounds only. Nothing here identifies a real instrument.
- No listening test.

## Next step
Use planted sounds as the ruler on real audio: set the temperature on half of a song's blocks, check the percentages on the other half. Until "80%" means 80% there, confidence numbers about a song's own instruments should not be believed.

## Corrections, added 2026-12-23 (from an independent audit of the first pass, run by a different model; re-runs were small, 31 to 56 slots, so they show direction, not exact rates)
1. **"Attack took it from 67% to 99.7%" names the wrong cause.** The 67% model was not given the bass's true note shape, and most of its misses were inventing a second instrument where there was none. In the re-run, right start times alone barely helped; giving it the bass's true shape gave 56 of 56. The gain is mostly "the right note shape", not "attack timing".
2. **"Unknown source: 0 false finds" holds only when the unknown's exact recipe is on the method's list.** A saw-like stranger resembling instrument B was CONFIRMED as B in 13 of 31.
3. **"True ties came back cannot-tell" were shared-teeth cases, not true ties.** The audio does separate them: present ranked above absent about 87% of the time. The method had a clue and did not use it. This is the calibration failure seen again.
4. **Key: this test could not show a key effect.** Every scored claim was an octave, fifth or twelfth above the bass, and those prices never look at the key. "A wrong key cost nothing" is true by construction.
5. **The overall calibration mark was too easy.** A program that always answers "no" also passes it.
6. **"Wrong key 0%" and "wrong bar 0%" mostly repeat "it found the note"**, because the method allows one note per slot.
7. **Peeling "37% at best"** is the best plain peel. One variant with re-fit and the check reached 16%.
8. **On the real song, "equal level" means as loud as the whole mix in that slot.**
Held up under the audit: pass marks were fixed before the scored runs; no answer leakage was found; the disclosed crash fix was verified by hash; solving the parts together beats peeling, even after 40 re-fits; the real-song failures stand.
