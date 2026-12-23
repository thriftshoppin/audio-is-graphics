"""confidence_test3.py -- Test 3: solve order and the residual gate. NumPy/SciPy only.
Usage: python3 confidence_test3.py [seed_offset]   (no offset = scored seeds 8000-8039)
Pass marks: PASS_MARKS_T3.md."""
import sys, json, os, time, itertools
import numpy as np
from multiprocessing import Pool
import confidence_method as cm
from confidence_test import reliability, item_boot

HERE = os.path.dirname(os.path.abspath(__file__))
PAN = (0.70710678, 0.70710678)
REC = {'A': cm.Recipe('A', 'A', 'A', PAN), 'B': cm.Recipe('B', 'B', 'B', PAN), 'C': cm.Recipe('C', 'C', 'flat', PAN)}
LEV = list(range(-33, 9, 3))            # level grid, dB re the current signal's R0
OVER_X, UNDER_NATS = 2.0, 3.0           # gate thresholds, fixed in PASS_MARKS_T3.md


def teeth(name, pitch):
    f = cm.midi_hz(pitch) * np.arange(1, REC[name].K + 1)
    return f[f < cm.F_HI - 20]


def comp(name, pitch):
    raw, rv = cm.component(REC[name], pitch, 0.0)
    return ((name, pitch), raw, rv)


def render_est(name, pitch, c):
    y = np.zeros(cm.N)
    for k, f in enumerate(teeth(name, pitch)):
        y += np.real(c[k] * cm.atom_time(f, REC[name].env, 0.0))
    return np.stack([PAN[0] * y, PAN[1] * y])


def multi_fit(sig, parts, T):
    """Joint fit of several parts on a signal. Returns best levels, posterior-mean amplitudes per part,
    and the tempered log evidence summed over the level grid (per-combination array)."""
    sm = cm.SlotModel(sig, [comp(n, p) for n, p in parts])
    idx = np.concatenate([sm.idx[i] for i in range(len(parts))])
    Gs = sm.G[np.ix_(idx, idx)]; bs = sm.b[idx]
    combos = list(itertools.product(range(len(LEV)), repeat=len(parts)))
    S = np.zeros((len(combos), len(idx)))
    for ci, cb in enumerate(combos):
        S[ci] = np.sqrt(np.concatenate([sm.amps2([LEV[l]])[0] * sm.rv[i] for i, l in enumerate(cb)]))
    M = S[:, :, None] * Gs[None] * S[:, None, :] + np.eye(len(idx))[None]
    u = S * bs[None]
    L = np.linalg.cholesky(M)
    logdet = 2 * np.sum(np.log(np.real(np.diagonal(L, axis1=1, axis2=2))), axis=1)
    x = np.linalg.solve(M, u[..., None])[..., 0]
    delta = np.real(np.sum(np.conj(u) * x, axis=1)) - logdet
    best = int(np.argmax(delta))
    c = S[best] * x[best]
    out, p = [], 0
    for i in range(len(parts)):
        n = len(sm.idx[i]); out.append(c[p:p + n]); p += n
    return delta.reshape([len(LEV)] * len(parts)), out, cm._lse(T * delta) - len(parts) * np.log(len(LEV))


def pull(sig, part, T):
    d, c, lev = multi_fit(sig, [part], T)
    return render_est(part[0], part[1], c[0]), c[0], lev        # lev = tempered log evidence "part there" vs "nothing"


def shared_mask(part, others):
    f = teeth(*part); m = np.zeros(len(f), bool)
    for o in others:
        fo = teeth(*o)
        m |= np.min(np.abs(f[:, None] - fo[None, :]), axis=1) < 6.0
    return m


def gate_check(part, c, resid, pending, T):
    """Returns (status, detail). status: 'ok', 'over', 'under', 'cannot_judge'."""
    H = REC[part[0]].H[:len(c)]
    sh = shared_mask(part, pending) if pending else np.zeros(len(c), bool)
    if pending and (~sh).sum() == 0:
        return 'cannot_judge', None
    if sh.any():
        g2 = np.sum(np.abs(c[~sh]) ** 2) / np.sum(H[~sh] ** 2)
        idx = np.sum(np.abs(c[sh]) ** 2) / (g2 * np.sum(H[sh] ** 2) + 1e-30)
        if idx > OVER_X:
            return 'over', float(idx)
    _, _, lev = pull(resid, part, T)
    _, _, lev_off = pull(resid, (part[0], part[1] + 1), T)
    if lev - lev_off > UNDER_NATS:
        return 'under', float(lev - lev_off)
    return 'ok', None


def sequential(y, parts, order, T, refit, gate):
    est = {}; amp = {}; levC = None; Tc = T; trips = []
    cpart = [p for p in parts if p[0] == 'C'][0]
    for step, X in enumerate(order):
        r = y - sum(est.values()) if est else y.copy()
        Teff = Tc if X[0] == 'C' else T
        est[X], amp[X], lev = pull(r, X, Teff)
        if X[0] == 'C':
            levC = lev
        if gate:
            pending = list(order[step + 1:])
            st, det = gate_check(X, amp[X], r - est[X], pending, T)
            if st != 'ok':
                trips.append(st)
            if st == 'over':
                ov = [o for o in pending if shared_mask(X, [o]).any()]
                _, cs, _ = multi_fit(r, [X] + ov, T)
                est[X] = render_est(X[0], X[1], cs[0]); amp[X] = cs[0]
                st2, _ = gate_check(X, amp[X], r - est[X], pending, T)
                if st2 == 'over':
                    Tc = T / 2
            elif st == 'under':
                e2, c2, _ = pull(r - est[X], X, T)
                est[X] = est[X] + e2; amp[X] = amp[X] + c2
            elif st == 'cannot_judge':
                Tc = T / 2
                if X[0] == 'C':            # C's own claim was made with no way to check it
                    _, _, levC = pull(r, X, Tc)
        if refit and step > 0:
            for Z in order[:step + 1]:
                rz = y - sum(v for k_, v in est.items() if k_ != Z)
                est[Z], amp[Z], lev = pull(rz, Z, Tc if Z[0] == 'C' else T)
                if Z[0] == 'C':
                    levC = lev
    return est, levC, trips


def joint(y, parts, T):
    cpart = [p for p in parts if p[0] == 'C'][0]; ab = [p for p in parts if p[0] != 'C']
    d3, c3, l3 = multi_fit(y, ab + [cpart], T)
    d2, c2, l2 = multi_fit(y, ab, T)
    levC = l3 - l2
    est = {p: render_est(p[0], p[1], c) for p, c in zip(ab + [cpart], c3)}
    return est, levC, []


def run_item(seed):
    rng = np.random.default_rng(seed); T = json.load(open(os.path.join(HERE, 'dev_fit.json')))['T']
    out = []
    for s in range(8):
        a = int(rng.choice(cm.A_PITCHES)); b = a + int(rng.choice([12, 19]))
        cp = a + 24 if rng.random() < 0.5 else (a + 19 if b == a + 12 else a + 12)
        c_there = bool(rng.random() < 0.5)
        relB = float(rng.uniform(-9, -3)); relC = float(rng.uniform(-20, -12))
        parts = [('A', a), ('B', b), ('C', cp)]
        true = {('A', a): cm.synth_note(rng, REC['A'], a, 10 ** (rng.uniform(-2, 2) / 20)),
                ('B', b): cm.synth_note(rng, REC['B'], b, 10 ** (relB / 20)),
                ('C', cp): cm.synth_note(rng, REC['C'], cp, 10 ** (relC / 20))}
        y = cm.background(rng) + true[('A', a)] + true[('B', b)] + (true[('C', cp)] if c_there else 0)
        # orders
        lv = {}
        for p in parts:
            d, _, _ = multi_fit(y, [p], T); lv[p] = LEV[int(np.argmax(d))]
        clar = {}
        for p in parts:
            ov = 1e-6
            for o in parts:
                if o != p:
                    fo = teeth(*o); fp = teeth(*p)
                    hit = np.min(np.abs(fo[:, None] - fp[None, :]), axis=1) < 6.0
                    ov += 10 ** (lv[o] / 10) * np.sum(REC[o[0]].H[:len(fo)][hit] ** 2)
            clar[p] = 10 ** (lv[p] / 10) / ov
        orders = dict(loudest=parts, quietest=parts[::-1], clearest=sorted(parts, key=lambda p: -clar[p]),
                      random=[parts[i] for i in rng.permutation(3)])
        res = {}
        procs = [('joint', None, False, False)] + [(f"{o}{'+refit' if rf else ''}{'+gate' if g else ''}", o, rf, g)
                                                   for o in orders for rf in (False, True) for g in (False, True)]
        for name, o, rf, g in procs:
            est, levC, trips = joint(y, parts, T) if o is None else sequential(y, parts, orders[o], T, rf, g)
            P = 1 / (1 + np.exp(-levC))
            errC = float(10 * np.log10(np.sum((est[('C', cp)] - true[('C', cp)]) ** 2) / np.sum(true[('C', cp)] ** 2))) if c_there else None
            errB = float(10 * np.log10(np.sum((est[('B', b)] - true[('B', b)]) ** 2) / np.sum(true[('B', b)] ** 2)))
            res[name] = dict(P=float(P), errC=errC, errB=errB, trips=trips)
        out.append(dict(seed=seed, c_there=c_there, relC=relC, order_clearest=[p[0] for p in orders['clearest']], res=res))
    return out


def main():
    off = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    n = 40 if off == 0 else 4
    t0 = time.time()
    with Pool(2) as pool:
        slots = [s for it in pool.map(run_item, [off + 8000 + i for i in range(n)], chunksize=1) for s in it]
    names = list(slots[0]['res'].keys()); ids = np.array([s['seed'] for s in slots]); there = np.array([s['c_there'] for s in slots])
    R = dict(procs={}, marks={}, n_slots=len(slots), n_c_there=int(there.sum()))
    E = {}
    for nm in names:
        P = np.array([s['res'][nm]['P'] for s in slots]); eC = np.array([min(s['res'][nm]['errC'], 10.0) if s['c_there'] else np.nan for s in slots])
        eB = np.array([s['res'][nm]['errB'] for s in slots]); E[nm] = (P, eC)
        _, ece = reliability(P, there.astype(float))
        tr = [t for s in slots for t in s['res'][nm]['trips']]
        R['procs'][nm] = dict(errC_mean_dB=float(np.nanmean(eC)), errC_median_dB=float(np.nanmedian(eC)), errB_mean_dB=float(eB.mean()),
                              false_finds=float(np.mean(P[~there] >= 0.5)), misses=float(np.mean(P[there] < 0.5)), ece=ece,
                              gate_trips={k: tr.count(k) for k in ('over', 'under', 'cannot_judge')})

    def dC(n1, n2):
        e1, e2 = E[n1][1], E[n2][1]; m = there
        return float(np.nanmean(e1) - np.nanmean(e2)), item_boot(ids[m], e1[m], lambda ix: e1[m][ix].mean() - e2[m][ix].mean())
    ff = lambda nm: R['procs'][nm]['false_finds']
    d, ci = dC('loudest', 'quietest')
    R['marks']['V1'] = dict(diff_dB=d, ci95=ci, ff_loudest=ff('loudest'), ff_quietest=ff('quietest'), passed=bool(ci[1] < 0 and ff('loudest') <= ff('quietest')))
    plain = ['loudest', 'clearest', 'random', 'quietest']; bestp = min(plain, key=lambda nm: R['procs'][nm]['errC_mean_dB'])
    d, ci = dC('joint', bestp)
    R['marks']['V2'] = dict(best_plain=bestp, diff_dB=d, ci95=ci, ff_joint=ff('joint'), ff_best_plain=ff(bestp), passed=bool(ci[0] <= 0 and ff('joint') <= ff(bestp)))
    d, ci = dC('loudest+gate', 'loudest')
    R['marks']['V3'] = dict(diff_dB=d, ci95=ci, ff_gate=ff('loudest+gate'), ff_plain=ff('loudest'), passed=bool(ci[1] < 0 and ff('loudest+gate') <= ff('loudest')))
    gated = ['joint'] + [nm for nm in names if 'gate' in nm]
    R['marks']['V4'] = dict(false_finds={nm: ff(nm) for nm in gated}, passed=bool(all(ff(nm) <= 0.10 for nm in gated)))
    v5 = {o: dC(o + '+refit', o) for o in plain}
    R['marks']['V5'] = dict(diffs=v5, passed=bool(sum(v[1][1] < 0 for v in v5.values()) >= 3))
    R['info'] = dict(clearest_vs_loudest=dC('clearest', 'loudest'),
                     clearest_order_counts={k: sum('-'.join(s['order_clearest']) == k for s in slots) for k in set('-'.join(s['order_clearest']) for s in slots)})
    R['seconds'] = time.time() - t0
    json.dump(R, open(os.path.join(HERE, 'results_test3.json' if off == 0 else 'dry_test3.json'), 'w'), indent=1)
    for nm in names: print(f"{nm:24s}", R['procs'][nm])
    for k, v in R['marks'].items(): print(k, 'PASS' if v['passed'] else 'FAIL', v)
    print(R['info'], R['seconds'])


if __name__ == '__main__':
    main()
