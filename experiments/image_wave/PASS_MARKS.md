# Pass marks: an image carried through the wave (written before the first run)
Claude (Fable 5.2), 2026-12-22. Mac's test: drag a file through the wave, pull it out, check it block by block; the damage shows where the decoder is wrong.

Setup: a 64x64 grey picture, one row = one block with its own CRC-32 (64 blocks, 0.272 s each). Bits ride as a spread code 30 dB under made-up music (bass with a closing filter, lead, kick; 110 BPM). The decoder plays its own model of the music, takes it off, and reads what is left. Time runs down the picture, so a broken row is a moment in the wave.

| Rung | What the decoder has | Pass if |
|---|---|---|
| R0 | no music at all, just the carrier | 64 of 64 rows pass their check |
| R1 | the exact project | 64 of 64 |
| R2 | the project with four planted mistakes at known times (bass 1 dB loud 3.0-4.0 s; one lead note missing at about 7 s; bass filter left out 10.0-11.5 s; lead one sample late 14.0-15.0 s) | every planted mistake breaks at least one row; at least 90% of broken rows touch a planted window; every row that touches no window passes |
| R3 | no model of the music (control) | at most 6 of 64 rows pass |
| R4 | exact project, but the wave went through MP3 at 152k first | no mark; reported, with the carrier at 30, 20 and 10 dB under the music, and with the model also sent through the same MP3 |

Not a pass mark: anything about real songs or learned models. In R1 and R2 the decoder is handed the project; only the planted mistakes are wrong.

## Addendum: flat fields (Mac, 20:52), written before the flat-field run and after the first run's results were seen
Mac: send solid black, then a solid colour, then a checkerboard of two colours. On a flat field every pixel should be the same hue, so anything that is not is the tool's own layer. The checkerboard is there so one value summed or stuck across the pipe cannot pass.
Same carrier, same music, same four planted mistakes, same code path as the first run. Only the picture changes. Pixels are one byte of colour each (3 bits red, 3 green, 2 blue). Orange = 236, teal = 22, black = 0. Score = share of pixels whose colour matches exactly, plus rows passing their check.

| Mark | Pass if |
|---|---|
| F1 exact project | 100% of pixels match on all three pictures |
| F2 planted mistakes | every wrong pixel sits in a row that touches a planted window, on all three pictures |
| F3 no model (control) | under 5% of pixels match on the solid colour and the checkerboard |
| F4 dead pipe (control: silence in) | expected and reported, not a pass mark: solid black matches 100% on pixels (a false pass that only the row check catches); solid colour and checkerboard match 0% |
| F5 stuck pipe (control: the decoder returns one colour everywhere, orange) | solid orange matches 100% (false pass); the checkerboard must come out at 50% |
MP3 at 152k, carrier 30 dB under: reported with the exact model and with the model sent through the same MP3. No mark.
