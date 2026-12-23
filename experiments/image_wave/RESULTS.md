# A picture carried through the wave: results
Claude (Fable 5.2) for Mac, 2026-12-22. Made-up music only. Marks: `PASS_MARKS.md` (the flat-field marks were added after the first run's results were seen, before the flat-field run). Code: `image_wave.py`, `flat_fields.py`. One change after the runs: a graph title was reworded and the first script rerun; numbers unchanged.

## What was run
A 64x64 picture, one row per block with its own check, carried as a spread code 30 dB under 17 seconds of made-up music at 2,000 bits a second. The decoder plays its model of the music, takes it off, and reads the rest. Time runs down the picture.

## Seen
| Case | Sunset picture, rows passing | Flat fields, pixels matching (black / orange / checkerboard) |
|---|---|---|
| Carrier alone | 64 of 64 | not run |
| Exact project | 64 of 64 | 100% / 100% / 100% |
| Four planted mistakes | 48 of 64; all 16 broken rows sit on a planted mistake; all 46 other rows pass | 90.6% / 90.5% / 90.6%; 0 wrong pixels outside the planted windows |
| No model of the music | 0 of 64 | 2.1% / 2.7% / 2.3% |
| After MP3 152k, exact model | 1 of 64 | 87.3% / 87.9% / 87.1% |
| After MP3 152k, model through the same MP3 | 64 of 64 | 100% / 100% / 100% |
| Dead pipe (silence in) | not run | 100% / 0% / 0% |
| Stuck pipe (orange everywhere) | not run | 0% / 100% / 50% |

Every mark passed. Rows broken by each planted mistake: bass 1 dB loud 4, one lead note missing 2, bass filter left out 7, lead one sample late 3. The smallest mistake left an error 26 dB under the music and still broke rows.
MP3 with the exact model, by carrier level: 30 dB under 1 of 64 rows, 20 dB under 61, 10 dB under 64. The MP3 leftover measured 26 dB under the music.

## What it shows
- The damage is a map: a wrong row is a moment where the decoder's model of the music is wrong.
- Mac's flat fields work as he said. On a flat picture any off-colour pixel is the pipe. Solid black alone can be fooled by a dead pipe and solid colour by a stuck one; the checkerboard catches both.
- Putting the MP3 step inside the model (compare MP3 to MP3) took the picture from 1 row to all 64.

## What it does not show
- The decoder was handed the right project everywhere except the planted mistakes. Nothing here was learned from audio.
- The map says when the model is wrong, not which dial is wrong.
- The MP3 result used the exact music and the exact encoder. A different encoder or a slightly wrong model was not tried.
- One made-up song, one encoder, one bitrate. No real music.

## Added 20:54: the null test (Mac: "does silence read as silence, spectrally and by FLAC checksum?")
Code: `null_test.py`. The FLAC check compares the audio hash of each leftover with the hash of digital silence, at 16 bits.
| What went in | What came out | Same FLAC hash as silence |
|---|---|---|
| Music with nothing carried, exact model taken off | exactly zero | yes (10,346 bytes, same as silence) |
| Silence through the spectrum and back | exactly zero | yes |
| Music through the spectrum and back, minus the music | 2e-16, under one 16-bit step | yes |
| Silence through MP3 152k | exactly zero, same length | yes |
| Music, nothing carried, through MP3, exact model taken off | a leftover 26.0 dB under the music | **no** (340,440 bytes) |
| Same, but the model also goes through the same MP3 | exactly zero | yes |

Two things the null test exposed:
1. **The decoder has no "nothing here" answer.** Given silence it returns a solid black picture with 0 of 64 rows passing. The row checks catch it, but it never says "no signal". A carrier-strength reading separates the cases: 0.000 on nothing, 0.065 with a picture present.
2. **The MP3 leftover reads as a faint signal.** With nothing carried, the leftover after MP3 gives a carrier strength of 0.014, about a fifth of a real picture's. So the codec is the one place where nothing does not read as nothing.
Not verified: other encoders or bitrates; hashes at more than 16 bits.

## In this repository
Graphs: `figures/image_wave/`. Result files sit beside the code. To run from this folder: `python3 image_wave.py out`, then `python3 flat_fields.py out`, then `python3 null_test.py`. Needs NumPy, SciPy, matplotlib and ffmpeg with an MP3 encoder. Made-up music only; no recording is used or included.
