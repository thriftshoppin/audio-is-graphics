# Exact repeats (2026-12-27)

Lifts programmed drums out of a mix by subtraction instead of masking. Write-up: `docs/RESEARCH_UPDATE_2026-12-27.md`.

No recording is used or included. `known_answer.py` makes its own track, so every part has a true answer.

| File | What |
|---|---|
| `exact_repeats.py` | the method: average the hits on the beat grid, subtract, then read the music under each hit from its neighbours |
| `known_answer.py` | the made-up track, the marks and the score |
| `results.json` | the first run, unchanged since |

## Marks and result
The marks were written in the script before the first run.

| Mark | Result | |
|---|---|---|
| Music at least 10 dB clear of the drums | 7.0 (it went in at -7.7) | **missed** |
| Kick at least 10 dB clear | 16.6 | passed |
| Parts add back to the input below -100 dB | -168 | passed |
| Hits knocked off the grid score at least 6 dB worse on the music | 14.3 worse | passed |

Clap 18.4 and hats 3.2, from -12.5 and -15.8. Averages of four seeds. Adding back proves nothing was lost. It does not prove each part holds the right sound.

## Run
Python 3 with NumPy and SciPy, about a minute.

```sh
python3 known_answer.py
```
