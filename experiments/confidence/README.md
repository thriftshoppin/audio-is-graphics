# Confidence experiments (2026-12-22)

Synthetic, known-answer tests of one question: what does a confidence value attach to, and is the number earned?
Write-up: `docs/CONFIDENCE_2026-12-22.md`. Graphs: `figures/confidence/`.

No audio is used or included. Everything here is made-up signals from fixed seeds.

## Files
| File | What |
|---|---|
| `confidence_method.py` | the method: rival stories for one slot of stereo audio, evidence, price list, verdict |
| `confidence_test.py` | Test 1: the confidence number against known answers |
| `confidence_test2.py` | Test 2: key in relation to attack |
| `confidence_test3.py` | Test 3: solve order and the residual check |
| `make_graphs.py` | draws the graphs from the result files (matplotlib) |
| `PASS_MARKS.md`, `PASS_MARKS_ADDENDUM.md`, `PASS_MARKS_T2.md`, `PASS_MARKS_T3.md` | pass marks, each written before the run it judges |
| `dev_fit.json` | the one temperature (0.35) and the baseline's two numbers, from development seeds only |
| `results_test1.json`, `results_test2.json`, `results_test3.json` | results of the scored runs |

Two sentences in the public copies of the pass-mark files were reworded to remove references to private notes. No mark was changed.
The real-song step mentioned in the write-up used a private recording. Its script, marks and per-slot results are not in this repository.

## Run
Needs Python 3 with NumPy and SciPy. matplotlib only for the graphs. Run from this folder.

```sh
python3 confidence_test.py dev     # development seeds; rewrites dev_fit.json (about 3 minutes on 2 cores)
python3 confidence_test.py score   # Test 1, scored seeds (about 40 minutes on 2 cores)
python3 confidence_test2.py        # Test 2 (about 15 minutes)
python3 confidence_test3.py        # Test 3 (about 5 minutes)
python3 make_graphs.py             # writes ./graphs
```

`score` refuses to run if `confidence_method.py` has changed since `dev_fit.json` was written.
Setting `DRY_SEED_OFFSET=100000` (Tests 1 and 2) or passing `100000` as an argument (Test 3) runs a short code check on seeds that are not scored.
