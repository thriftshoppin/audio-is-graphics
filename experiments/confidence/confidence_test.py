"""confidence_test.py -- Test 1: known-answer test of the confidence method. NumPy/SciPy only.
Usage:  python3 confidence_test.py dev      (development seeds: pick T, fit baseline -> dev_fit.json)
        python3 confidence_test.py score    (scored seeds, once -> results_test1.json)
Pass marks: PASS_MARKS.md (written before any run)."""
import sys, json, hashlib, os, time
import numpy as np
from multiprocessing import Pool
from scipy.optimize import minimize
import confidence_method as cm

HERE = os.path.dirname(os.path.abspath(__file__))
PAN_A, PAN_B = (0.8, 0.6), (0.5, 0.8660254)
T_GRID = [1.0, 0.7, 0.5, 0.35, 0.25, 0.18, 0.12, 0.08, 0.05]


def recipes(twin, b5=False):
    recA = cm.Recipe('A', 'A', 'A', PAN_A)
    recB = cm.Recipe('B', 'B', 'A' if twin else 'B', PAN_A if twin else PAN_B)
    if b5:                                  # S6: B keeps only 5 harmonics, all under A's teeth at the octave
        recB.H = recB.H[:5] / np.sqrt(np.sum(recB.H[:5] ** 2)); recB.K = 5
    recU = cm.Recipe('U', 'U', 'flat', None)
    return recA, recB, recU


def draw_slot(rng, key, force=None):
    """Draw one slot's truth from the same price list the method uses. force: stress-case name."""
    pa0, pa = cm.prior_A(key)
    a = None if rng.random() < pa0 else int(rng.choice(cm.A_PITCHES, p=pa / pa.sum()))
    b = u = None; rel = None
    if force is None:
        p0, pu, pp = cm.prior_B_given_A(a, key)
        r = rng.random()
        if r < p0:
            pass
        elif r < p0 + pu:
            u = int(rng.choice(cm.B_PITCHES, p=pp))
        else:
            b = int(rng.choice(cm.B_PITCHES, p=pp))
        rel = float(rng.uniform(-12, 3))
    else:
        if a is None:
            a = int(rng.choice(cm.A_PITCHES, p=pa / pa.sum()))
        iv = int(rng.choice([12, 7, 19]))
        if force == 'S1':                       # B absent, A playing
            rel = 0.0
        elif force == 'S2':                     # B present at octave/fifth, loud enough
            b = a + iv; rel = float(rng.uniform(-6, 3))
        elif force == 'S7':                     # graded shared-teeth cases
            rel = float(rng.uniform(-12, 3))
            if rng.random() < 0.355:
                b = a + 12
        elif force in ('S3', 'S6'):                     # twin, octave, quiet or absent
            rel = float(rng.uniform(-12, -6))
            if rng.random() < 0.5:
                b = a + 12
        elif force == 'S4':                     # out-of-key note really there
            kw = cm.key_weights(cm.B_PITCHES, key, 0.0)
            outs = [p for p, w in zip(cm.B_PITCHES, kw) if w == 0 and p - a not in (12, 7, 19)]
            b = int(rng.choice(outs)); rel = float(rng.uniform(-6, 3))
        elif force == 'S5':                     # unknown source an octave above A
            u = a + 12; rel = float(rng.uniform(-6, 3))
    return a, b, u, rel


def render_slot(rng, a, b, u, rel, twin, hard=False, b5=False):
    recA, recB, _ = recipes(twin, b5)
    y = cm.background(rng, 0.04, 0.30) if hard else cm.background(rng)
    if a is not None:
        y += cm.synth_note(rng, recA, a, 10 ** (rng.uniform(-3, 3) / 20))
    if b is not None:
        y += cm.synth_note(rng, recB, b, 10 ** (rel / 20))
    if u is not None:
        th = rng.uniform(0, np.pi / 2)
        recUt = cm.Recipe('U', 'U', 'flat', (np.cos(th), np.sin(th)))
        y += cm.synth_note(rng, recUt, u, 10 ** (rel / 20), jitter_db=3.0)
    return y


def run_item(args):
    seed, force, keep_tables = args
    rng = np.random.default_rng(seed)
    key = int(rng.integers(0, 12))
    hard = force == 'HARD'; force = None if hard else force
    twin = bool(rng.random() < 0.5) if force is None else (force in ('S3', 'S6', 'S7'))
    out = dict(seed=seed, key=key, twin=twin, force=force, slots=[])
    for s in range(8):
        a, b, u, rel = draw_slot(rng, key, force)
        y = render_slot(rng, a, b, u, rel, twin, hard, force in ('S6', 'S7'))
        tab = cm.evidence_tables(y, *recipes(twin, force in ('S6', 'S7')))
        out['slots'].append(dict(a=a, b=b, u=u, rel=rel, tab=tab))
    return out


def run_items(jobs):
    with Pool(2) as pool:
        return pool.map(run_item, jobs, chunksize=1)


# ---------------------------------------------------------------- scoring helpers
def claims_of(items, T, key_shift=0, w_out=cm.W_OUT_B, key_none=False):
    """Every pitch claim in every slot. Returns arrays: item id, slot, pitch idx, P, truth, logBF, feat, plus per-slot extras."""
    rows = []; slots = []
    for it in items:
        key = None if key_none else (it['key'] + key_shift) % 12
        for s, sl in enumerate(it['slots']):
            po = cm.posterior(sl['tab'], T, key, w_out=w_out)
            slots.append((it['seed'], s, po))
            for j, p in enumerate(cm.B_PITCHES):
                rows.append((it['seed'], s, j, po['P'][j], 1.0 if sl['b'] == p else 0.0, po['logBF'][j], sl['tab']['feat'][j]))
    return np.array(rows), slots


def logloss(P, t):
    P = np.clip(P, 1e-6, 1 - 1e-6)
    return -(t * np.log(P) + (1 - t) * np.log(1 - P))


def reliability(P, t, nb=10):
    edges = np.linspace(0, 1, nb + 1); tabl = []; ece = 0.0
    for i in range(nb):
        m = (P >= edges[i]) & ((P < edges[i + 1]) if i < nb - 1 else (P <= 1.0))
        n = int(m.sum())
        if n:
            tabl.append([float(edges[i]), float(edges[i + 1]), n, float(P[m].mean()), float(t[m].mean())])
            ece += n / len(P) * abs(P[m].mean() - t[m].mean())
        else:
            tabl.append([float(edges[i]), float(edges[i + 1]), 0, None, None])
    return tabl, float(ece)


def fit_platt(x, t):
    f = lambda w: np.mean(logloss(1 / (1 + np.exp(-(w[0] * x + w[1]))), t))
    r = minimize(f, [1.0, 0.0], method='Nelder-Mead', options=dict(xatol=1e-4, fatol=1e-7, maxiter=2000))
    return [float(r.x[0]), float(r.x[1])]


def item_boot(ids, vals, fn, nboot=1000, seed=12345):
    """Bootstrap whole items. vals: per-claim array; fn: reduces an index array to a number."""
    rng = np.random.default_rng(seed)
    uid = np.unique(ids); groups = [np.where(ids == u)[0] for u in uid]
    st = []
    for _ in range(nboot):
        pick = rng.integers(0, len(uid), len(uid))
        st.append(fn(np.concatenate([groups[g] for g in pick])))
    return [float(np.percentile(st, 2.5)), float(np.percentile(st, 97.5))]


# ---------------------------------------------------------------- pump test (log-level domain)
def pump_design(onsets, Nt=16, P=8):
    n = len(onsets); rows = n * Nt
    Xv = np.zeros((rows, n)); Xe = np.zeros((rows, Nt)); Xg = np.zeros((rows, P)); r = 0
    for i, o in enumerate(onsets):
        for k in range(Nt):
            Xv[r, i] = 1; Xe[r, k] = 1; Xg[r, (o + k) % P] = 1; r += 1
    return Xv, Xe, Xg


def pump_item(seed, grid):
    rng = np.random.default_rng(seed)
    even = list(range(0, 96, 8))
    onsets = {'even': even, 'oneoff': even + [43], 'sync': [0, 6, 11, 16, 24, 27, 35, 40, 51, 56, 64, 69]}[grid]
    Xv, Xe, Xg = pump_design(onsets)
    pump = bool(rng.random() < 0.5)
    k = np.arange(16)
    e = -rng.uniform(0.3, 1.2) * k + rng.uniform(0, 4) * np.exp(-k / 2.0)
    if (not pump) and rng.random() < 0.5:          # envelope that looks like a pump (the confound)
        e = e - rng.uniform(4, 8) * np.exp(-(k % 8) / 2.5)
    g = -rng.uniform(4, 8) * np.exp(-np.arange(8) / 2.5) if pump else np.zeros(8)
    v = rng.normal(0, 3, len(onsets)); sig = 1.0
    yv = Xv @ v + Xe @ e + Xg @ g + rng.normal(0, sig, Xv.shape[0])

    def ll(with_g):
        C = sig ** 2 * np.eye(len(yv)) + 400.0 * Xv @ Xv.T + 400.0 * Xe @ Xe.T
        if with_g:
            C = C + 16.0 * Xg @ Xg.T
        L = np.linalg.cholesky(C); z = np.linalg.solve(L, yv)
        return -0.5 * z @ z - np.sum(np.log(np.diag(L)))
    lbf = float(ll(True) - ll(False))
    P = 1 / (1 + np.exp(-lbf))
    return dict(seed=seed, grid=grid, pump=pump, logBF=lbf, P=float(P), verdict=cm.verdict(P, lbf))


def exact_trades():
    r = np.random.default_rng(0); n = 4096
    S = r.normal(size=n); c = 1.7
    d1 = float(np.max(np.abs(2.0 * S - (2.0 / c) * (c * S))) / np.max(np.abs(2.0 * S)))
    A, B, D = [r.normal(size=n) for _ in range(3)]
    h = np.zeros(n); h[0] = 1; h[200:900] = .05 * r.normal(size=700) * np.exp(-np.arange(700) / 200)
    conv = lambda x: np.fft.ifft(np.fft.fft(x) * np.fft.fft(h)).real
    o1 = conv(A + B); o2 = conv((A + D) + (B - D))
    d2 = float(np.max(np.abs(o1 - o2)) / np.max(np.abs(o1)))
    return dict(level_vs_gain=d1, shared_room_split=d2)


# ---------------------------------------------------------------- main
def main(mode):
    t0 = time.time()
    mhash = hashlib.sha256(open(os.path.join(HERE, 'confidence_method.py'), 'rb').read()).hexdigest()
    if mode == 'dev':
        items = run_items([(s, None, True) for s in range(1000, 1040)])
        best = None; trace = []
        for T in T_GRID:
            rows, _ = claims_of(items, T)
            l = float(np.mean(logloss(rows[:, 3], rows[:, 4]))); trace.append([T, l])
            if best is None or l < best[1]:
                best = (T, l)
        rows, _ = claims_of(items, best[0])
        platt = fit_platt(rows[:, 6], rows[:, 4])
        tabl, ece = reliability(rows[:, 3], rows[:, 4])
        json.dump(dict(T=best[0], trace=trace, platt=platt, dev_ece=ece, dev_reliability=tabl, method_sha256=mhash,
                       n_claims=len(rows), seconds=time.time() - t0), open(os.path.join(HERE, 'dev_fit.json'), 'w'), indent=1)
        print('dev: T =', best[0], 'trace', trace, 'platt', platt, 'ece', ece, 'sec', time.time() - t0)
        return
    fit = json.load(open(os.path.join(HERE, 'dev_fit.json')))
    assert fit['method_sha256'] == mhash, 'method changed since T was frozen'
    T = fit['T']; w = fit['platt']
    R = dict(T=T, method_sha256=mhash, marks={}, info={})
    # ---- MAIN
    OFF = int(os.environ.get('DRY_SEED_OFFSET', 0)); NM = 120 if OFF == 0 else 10; NS = 13 if OFF == 0 else 3   # dry run = code check on non-scored seeds
    items = run_items([(OFF + s, None, False) for s in range(0, NM)])
    rows, slots = claims_of(items, T)
    ids, P, t = rows[:, 0], rows[:, 3], rows[:, 4]
    Pb = 1 / (1 + np.exp(-(w[0] * rows[:, 6] + w[1])))
    tabl, ece = reliability(P, t); tablb, eceb = reliability(Pb, t)
    m = (P >= 0.7) & (P < 0.9)
    n80 = int(m.sum()); r80 = float(t[m].mean()) if n80 else None
    ci80 = item_boot(ids[m], t[m], lambda ix: t[m][ix].mean()) if n80 >= 30 else None
    R['marks']['M1a'] = dict(n=n80, true_rate=r80, ci95=ci80, passed=bool(n80 >= 30 and 0.70 <= r80 <= 0.90),
                             scored=bool(n80 >= 30))
    R['marks']['M1b'] = dict(ece=ece, baseline_ece=eceb, passed=bool(ece <= 0.05))
    ll, llb = logloss(P, t), logloss(Pb, t)
    ci = item_boot(ids, ll, lambda ix: ll[ix].mean() - llb[ix].mean())
    R['marks']['M1c'] = dict(logloss=float(ll.mean()), baseline_logloss=float(llb.mean()), diff_ci95=ci,
                             brier=float(np.mean((P - t) ** 2)), baseline_brier=float(np.mean((Pb - t) ** 2)),
                             passed=bool(ll.mean() < llb.mean() and ci[1] < 0))
    R['info']['reliability_method'] = tabl; R['info']['reliability_baseline'] = tablb
    R['info']['n_claims_main'] = len(P); R['info']['n_true_main'] = int(t.sum())
    # calibration restricted to the claims that matter musically (B's true pitch or the octave/fifth above A)
    foc = []
    for it in items:
        for s, sl in enumerate(it['slots']):
            for j, p in enumerate(cm.B_PITCHES):
                foc.append(sl['b'] == p or (sl['a'] is not None and p - sl['a'] in (12, 7, 19)))
    foc = np.array(foc)
    tf, ef = reliability(P[foc], t[foc]); tfb, efb = reliability(Pb[foc], t[foc])
    R['info']['focus_claims'] = dict(n=int(foc.sum()), ece=ef, baseline_ece=efb, reliability=tf, baseline_reliability=tfb,
                                     logloss=float(ll[foc].mean()), baseline_logloss=float(llb[foc].mean()))
    # wrong key / wrong bar single claims and whole lines
    wk = []; wb = []; wkb = []; wbb = []; line_key = []; line_bar = []
    k = 0
    for it in items:
        truth = [sl['b'] for sl in it['slots']]
        po = [slots[k + s][2] for s in range(8)]
        feats = [sl['tab']['feat'] for sl in it['slots']]
        k += 8
        sh = 1 if all(b is None or b + 1 <= cm.B_PITCHES[-1] for b in truth) else -1
        line_ok = all(b is None or (b + sh) in cm.B_PITCHES for b in truth)   # crash fix after first scored attempt died here
        st = lambda b: 0 if b is None else cm.B_PITCHES.index(b) + 1
        for s in range(8):
            b = truth[s]
            if b is not None and (b + sh) in cm.B_PITCHES:
                j = cm.B_PITCHES.index(b + sh); wk.append(po[s]['P'][j]); wkb.append(1 / (1 + np.exp(-(w[0] * feats[s][j] + w[1]))))
            b2 = truth[(s + 4) % 8]
            if b2 is not None and b2 != b:
                j = cm.B_PITCHES.index(b2); wb.append(po[s]['P'][j]); wbb.append(1 / (1 + np.exp(-(w[0] * feats[s][j] + w[1]))))
        if line_ok and sum(b is not None for b in truth) >= 2:
            Lt = sum(po[s]['logL'][st(truth[s])] for s in range(8))
            Lk = sum(po[s]['logL'][st(None if truth[s] is None else truth[s] + sh)] for s in range(8))
            line_key.append(Lt > Lk)
        moved = [truth[(s + 4) % 8] for s in range(8)]
        if sum(x != y for x, y in zip(truth, moved)) >= 2:
            Lt = sum(po[s]['logL'][st(truth[s])] for s in range(8))
            Lm = sum(po[s]['logL'][st(moved[s])] for s in range(8))
            line_bar.append(Lt > Lm)
    wk, wb = np.array(wk), np.array(wb)
    R['marks']['M5a'] = dict(n_items=len(line_key), true_line_wins=float(np.mean(line_key)), passed=bool(np.mean(line_key) >= 0.95))
    R['marks']['M5b'] = dict(n=len(wk), halluc=float(np.mean(wk >= 0.5)), baseline_halluc=float(np.mean(np.array(wkb) >= 0.5)),
                             passed=bool(np.mean(wk >= 0.5) <= 0.05))
    R['marks']['M7a'] = dict(n_items=len(line_bar), true_line_wins=float(np.mean(line_bar)), passed=bool(np.mean(line_bar) >= 0.95))
    R['marks']['M7b'] = dict(n=len(wb), halluc=float(np.mean(wb >= 0.5)), baseline_halluc=float(np.mean(np.array(wbb) >= 0.5)),
                             passed=bool(np.mean(wb >= 0.5) <= 0.05))
    # ---- STRESS
    stress = {}
    for name, base in (('S1', 5000), ('S2', 5100), ('S3', 5200), ('S4', 5300), ('S5', 5400)):
        stress[name] = run_items([(OFF + base + i, name, False) for i in range(NS)])

    def per_slot(items_, T_, **kw):
        out = []
        for it in items_:
            key = None if kw.get('key_none') else (it['key'] + kw.get('key_shift', 0)) % 12
            for sl in it['slots']:
                po = cm.posterior(sl['tab'], T_, key, w_out=kw.get('w_out', cm.W_OUT_B))
                out.append((sl, po))
        return out

    def s1_stats(ps):
        Ps, V, Pbs = [], [], []
        for sl, po in ps:
            for iv in (12, 7, 19):
                j = cm.B_PITCHES.index(sl['a'] + iv)
                Ps.append(po['P'][j]); V.append(cm.verdict(po['P'][j], po['logBF'][j]))
                Pbs.append(1 / (1 + np.exp(-(w[0] * sl['tab']['feat'][j] + w[1]))))
        return np.array(Ps), V, np.array(Pbs)

    def present_stats(ps):
        Ps, V, Pbs = [], [], []
        for sl, po in ps:
            j = cm.B_PITCHES.index(sl['b'])
            Ps.append(po['P'][j]); V.append(cm.verdict(po['P'][j], po['logBF'][j]))
            Pbs.append(1 / (1 + np.exp(-(w[0] * sl['tab']['feat'][j] + w[1]))))
        return np.array(Ps), V, np.array(Pbs)

    Ps, V, Pbs = s1_stats(per_slot(stress['S1'], T))
    h1 = float(np.mean(Ps >= 0.5)); c1 = float(np.mean([v == 'CONFIRMED' for v in V]))
    R['marks']['M2'] = dict(n=len(Ps), halluc=h1, confirmed=c1, baseline_halluc=float(np.mean(Pbs >= 0.5)),
                            cannot_tell=float(np.mean([v == 'CANNOT_TELL' for v in V])), passed=bool(h1 <= 0.05 and c1 <= 0.02))
    Ps, V, Pbs = present_stats(per_slot(stress['S2'], T))
    d3 = float(np.mean(Ps >= 0.5))
    R['marks']['M3'] = dict(n=len(Ps), detect=d3, confirmed=float(np.mean([v == 'CONFIRMED' for v in V])),
                            baseline_detect=float(np.mean(Pbs >= 0.5)), passed=bool(d3 >= 0.90))
    wrong = []; ct = []; p_pres = []; p_abs = []
    for sl, po in per_slot(stress['S3'], T):
        j = cm.B_PITCHES.index(sl['a'] + 12); v = cm.verdict(po['P'][j], po['logBF'][j])
        present = sl['b'] is not None
        wrong.append((v == 'CONFIRMED' and not present) or (v == 'REJECTED' and present)); ct.append(v == 'CANNOT_TELL')
        (p_pres if present else p_abs).append(float(po['P'][j]))
    R['marks']['M4'] = dict(n=len(wrong), confidently_wrong=float(np.mean(wrong)), cannot_tell=float(np.mean(ct)),
                            median_P_present=float(np.median(p_pres)), median_P_absent=float(np.median(p_abs)),
                            passed=bool(np.mean(wrong) <= 0.05))
    Ps2, _, _ = present_stats(per_slot(stress['S2'], T, key_shift=1))
    Ps1, _, _ = s1_stats(per_slot(stress['S1'], T, key_shift=1))
    R['marks']['M5c'] = dict(detect_wrong_key=float(np.mean(Ps2 >= 0.5)), drop_points=float(100 * (d3 - np.mean(Ps2 >= 0.5))),
                             halluc_wrong_key=float(np.mean(Ps1 >= 0.5)),
                             passed=bool(100 * (d3 - np.mean(Ps2 >= 0.5)) <= 5 and np.mean(Ps1 >= 0.5) <= 0.05))
    Ps, V, Pbs = present_stats(per_slot(stress['S4'], T))
    Pban, _, _ = present_stats(per_slot(stress['S4'], T, w_out=0.0))
    Pnok, _, _ = present_stats(per_slot(stress['S4'], T, key_none=True))
    R['marks']['M6'] = dict(n=len(Ps), detect=float(np.mean(Ps >= 0.5)), detect_banned=float(np.mean(Pban >= 0.5)),
                            detect_no_key=float(np.mean(Pnok >= 0.5)), passed=bool(np.mean(Ps >= 0.5) >= 0.90))
    Ps = []; Pu = []
    for sl, po in per_slot(stress['S5'], T):
        j = cm.B_PITCHES.index(sl['u']); Ps.append(po['P'][j]); Pu.append(po['P_unk'])
    R['marks']['M8'] = dict(n=len(Ps), halluc=float(np.mean(np.array(Ps) >= 0.5)), median_P_unknown=float(np.median(Pu)),
                            passed=bool(np.mean(np.array(Ps) >= 0.5) <= 0.10))
    # ---- addendum: MAIN-HARD and S6 (PASS_MARKS_ADDENDUM.md)
    hitems = run_items([(OFF + 200 + s, 'HARD', False) for s in range(80 if OFF == 0 else 6)])
    hr, _ = claims_of(hitems, T)
    hid, hP, ht = hr[:, 0], hr[:, 3], hr[:, 4]; hPb = 1 / (1 + np.exp(-(w[0] * hr[:, 6] + w[1])))
    htab, hece = reliability(hP, ht); htabb, heceb = reliability(hPb, ht)
    hm = (hP >= 0.7) & (hP < 0.9); hn = int(hm.sum()); hr80 = float(ht[hm].mean()) if hn else None
    R['marks']['M1a-h'] = dict(n=hn, true_rate=hr80, ci95=item_boot(hid[hm], ht[hm], lambda ix: ht[hm][ix].mean()) if hn >= 30 else None,
                               scored=bool(hn >= 30), passed=bool(hn >= 30 and 0.70 <= hr80 <= 0.90))
    R['marks']['M1b-h'] = dict(ece=hece, baseline_ece=heceb, passed=bool(hece <= 0.05))
    hl, hlb = logloss(hP, ht), logloss(hPb, ht); hci = item_boot(hid, hl, lambda ix: hl[ix].mean() - hlb[ix].mean())
    R['marks']['M1c-h'] = dict(logloss=float(hl.mean()), baseline_logloss=float(hlb.mean()), diff_ci95=hci,
                               passed=bool(hl.mean() < hlb.mean() and hci[1] < 0))
    hfoc = np.array([sl['b'] == p or (sl['a'] is not None and p - sl['a'] in (12, 7, 19)) for it in hitems for sl in it['slots'] for p in cm.B_PITCHES])
    hft, hfe = reliability(hP[hfoc], ht[hfoc])
    R['info']['hard'] = dict(n_claims=len(hP), n_true=int(ht.sum()), reliability_method=htab, reliability_baseline=htabb,
                             focus=dict(n=int(hfoc.sum()), ece=hfe, reliability=hft),
                             detect_true_notes=float(np.mean(hP[ht == 1] >= 0.5)), halluc_false_claims=float(np.mean(hP[ht == 0] >= 0.5)))
    s6 = run_items([(OFF + 5500 + i, 'S6', False) for i in range(NS)])
    wrong = []; ct = []; p_pres = []; p_abs = []
    for sl, po in per_slot(s6, T):
        j = cm.B_PITCHES.index(sl['a'] + 12); v = cm.verdict(po['P'][j], po['logBF'][j]); present = sl['b'] is not None
        wrong.append((v == 'CONFIRMED' and not present) or (v == 'REJECTED' and present)); ct.append(v == 'CANNOT_TELL')
        (p_pres if present else p_abs).append(float(po['P'][j]))
    R['marks']['M4b'] = dict(n=len(wrong), confidently_wrong=float(np.mean(wrong)), cannot_tell=float(np.mean(ct)),
                             P_present_quartiles=[float(q) for q in np.percentile(p_pres, [25, 50, 75])],
                             P_absent_quartiles=[float(q) for q in np.percentile(p_abs, [25, 50, 75])], passed=bool(np.mean(wrong) <= 0.05))
    s7 = run_items([(OFF + 5600 + i, 'S7', False) for i in range(40 if OFF == 0 else 4)])
    g_id, gP, gt = [], [], []
    for it in s7:
        for sl in it['slots']:
            po = cm.posterior(sl['tab'], T, it['key']); j = cm.B_PITCHES.index(sl['a'] + 12)
            g_id.append(it['seed']); gP.append(po['P'][j]); gt.append(float(sl['b'] is not None))
    g_id, gP, gt = np.array(g_id), np.array(gP), np.array(gt)
    gtab, gece = reliability(gP, gt); gm = (gP >= 0.7) & (gP < 0.9); gn = int(gm.sum()); g80 = float(gt[gm].mean()) if gn else None
    R['marks']['M1a-g'] = dict(n=gn, true_rate=g80, ci95=item_boot(g_id[gm], gt[gm], lambda ix: gt[gm][ix].mean()) if gn >= 30 else None,
                               scored=bool(gn >= 30), passed=bool(gn >= 30 and 0.70 <= g80 <= 0.90))
    R['marks']['M1b-g'] = dict(ece=gece, n=len(gP), base_rate=float(gt.mean()), reliability=gtab, passed=bool(gece <= 0.10))
    # ---- PUMP
    pump = [pump_item(OFF + 7000 + i, ['even', 'oneoff', 'sync'][i % 3]) for i in range(120)]

    def pstat(grid):
        xs = [p for p in pump if p['grid'] == grid]
        right = np.mean([(p['verdict'] == 'CONFIRMED') == p['pump'] and p['verdict'] != 'CANNOT_TELL' for p in xs])
        wrongv = np.mean([(p['verdict'] == 'CONFIRMED' and not p['pump']) or (p['verdict'] == 'REJECTED' and p['pump']) for p in xs])
        ctv = np.mean([p['verdict'] == 'CANNOT_TELL' for p in xs])
        return dict(n=len(xs), right=float(right), wrong=float(wrongv), cannot_tell=float(ctv),
                    P_min=float(min(p['P'] for p in xs)), P_max=float(max(p['P'] for p in xs)),
                    absLogBF_max=float(max(abs(p['logBF']) for p in xs)))
    a, b, c = pstat('even'), pstat('sync'), pstat('oneoff')
    a['passed'] = bool(a['cannot_tell'] >= 0.95 and a['P_min'] >= 0.25 and a['P_max'] <= 0.75)
    b['passed'] = bool(b['right'] >= 0.90 and b['wrong'] <= 0.05)
    c['passed'] = bool(c['right'] >= 0.80 and c['wrong'] <= 0.05)
    R['marks']['M9a'], R['marks']['M9b'], R['marks']['M9c'] = a, b, c
    ex = exact_trades(); ex['passed'] = bool(max(ex.values()) <= 1e-9)
    R['marks']['M10'] = ex
    R['seconds'] = time.time() - t0
    json.dump(R, open(os.path.join(HERE, 'results_test1.json' if OFF == 0 else 'dry_test1.json'), 'w'), indent=1)
    for kk, vv in R['marks'].items():
        print(kk, 'PASS' if vv['passed'] else 'FAIL', {a_: b_ for a_, b_ in vv.items() if a_ != 'passed'})
    print('seconds', R['seconds'])


if __name__ == '__main__':
    main(sys.argv[1])
