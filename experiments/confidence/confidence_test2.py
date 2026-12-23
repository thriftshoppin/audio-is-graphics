"""confidence_test2.py -- Test 2: is the key best used conditioned on the attack? NumPy/SciPy only.
Usage: python3 confidence_test2.py     (runs dev seeds then scored seeds; writes results_test2.json)
Pass marks: PASS_MARKS_T2.md."""
import json, os, time
import numpy as np
from multiprocessing import Pool
import confidence_method as cm
from confidence_test import logloss, reliability, item_boot, fit_platt, T_GRID

HERE = os.path.dirname(os.path.abspath(__file__))
PAN = (0.70710678, 0.70710678)
ONS = (0.0, 0.1, 0.2); ONS_SHIFT = (0.05, 0.15, 0.25)
W_OUT_INT = (0.05, 1.0, 1.0)       # INT world: key price by start time


def recs(twin_shape):
    recA = cm.Recipe('A', 'A', 'A', PAN); recB = cm.Recipe('B', 'B', 'A' if twin_shape else 'B', PAN)
    recAf = cm.Recipe('A', 'A', 'flat', PAN); recBf = cm.Recipe('B', 'B', 'flat', PAN)
    recU = cm.Recipe('U', 'U', 'flat', None)
    return recA, recB, recAf, recBf, recU


def tables_pruned(y, recA, recB, recU, onsets, keep=2):
    comps = []
    for p in cm.A_PITCHES:
        raw, rv = cm.component(recA, p, 0.0); comps.append((('A', p), raw, rv))
    for p in cm.B_PITCHES:
        for o in onsets:
            raw, rv = cm.component(recB, p, o); comps.append((('B', p, o), raw, rv))
        raw, rv = cm.component(recU, p, 0.0); comps.append((('U', p), raw, rv))
    sm = cm.SlotModel(y, comps)
    LA, LB = len(cm.A_LEVELS_DB), len(cm.B_LEVELS_DB)
    AB = np.full((13, 24, len(onsets), LA, LB), -1e6); AU = np.full((13, 24, LA, LB), -1e6); A0 = np.zeros((13, LA))
    for ia in range(1, 13):
        A0[ia] = sm.delta(('A', cm.A_PITCHES[ia - 1]), cm.A_LEVELS_DB, None, None)[:, 0]
    rows = [0] + list(1 + np.argsort(-A0[1:].max(axis=1))[:keep])
    for ia in rows:
        labA = None if ia == 0 else ('A', cm.A_PITCHES[ia - 1])
        for jb, p in enumerate(cm.B_PITCHES):
            for io, o in enumerate(onsets):
                AB[ia, jb, io] = sm.delta(labA, cm.A_LEVELS_DB, ('B', p, o), cm.B_LEVELS_DB)
            AU[ia, jb] = sm.delta(labA, cm.A_LEVELS_DB, ('U', p), cm.B_LEVELS_DB)
    return dict(AB=AB, AU=AU, A0=A0)


def flux_feature(y):
    e = np.sum(y ** 2, axis=0); w = int(0.06 * cm.FS); out = []
    for o in (0.1, 0.2):
        i = int(o * cm.FS)
        out.append(np.log((e[i:i + w].sum() + 1e-9) / (e[i - w:i].sum() + 1e-9)))
    return float(max(out))


def run_item(args):
    seed, world = args
    rng = np.random.default_rng(seed)
    key = int(rng.integers(0, 12)); twin = bool(rng.random() < 0.5)
    recA, recB, recAf, recBf, recU = recs(twin)
    out = dict(seed=seed, key=key, twin=twin, world=world, slots=[])
    for s in range(8):
        pa0, pa = cm.prior_A(key)
        a = None if rng.random() < pa0 else int(rng.choice(cm.A_PITCHES, p=pa / pa.sum()))
        io = int(rng.integers(0, 3))
        w_out = W_OUT_INT[io] if world == 'INT' else cm.W_OUT_B
        p0, pu, pp = cm.prior_B_given_A(a, key, w_out)
        b = u = None; r = rng.random(); rel = float(rng.uniform(-12, 3))
        if r >= p0 and r < p0 + pu:
            u = int(rng.choice(cm.B_PITCHES, p=pp))
        elif r >= p0 + pu:
            b = int(rng.choice(cm.B_PITCHES, p=pp))
        y = cm.background(rng)
        if a is not None:
            y += cm.synth_note(rng, recA, a, 10 ** (rng.uniform(-3, 3) / 20))
        if b is not None:
            y += cm.synth_note(rng, recB, b, 10 ** (rel / 20), onset=ONS[io])
        if u is not None:
            th = rng.uniform(0, np.pi / 2)
            y += cm.synth_note(rng, cm.Recipe('U', 'U', 'flat', (np.cos(th), np.sin(th))), u, 10 ** (rel / 20), jitter_db=3.0)
        out['slots'].append(dict(a=a, b=b, u=u, rel=rel, io=io, flux=flux_feature(y),
                                 tF=tables_pruned(y, recAf, recBf, recU, (0.0,)),
                                 tE=tables_pruned(y, recA, recB, recU, ONS),
                                 tS=tables_pruned(y, recA, recB, recU, ONS_SHIFT)))
    return out


def posterior_onsetkey(tab, T, key, w_outs):
    """Event model where the key price depends on the start time (variant e2). Mirrors cm.posterior."""
    AB, AU, A0 = tab['AB'], tab['AU'], tab['A0']
    nO = AB.shape[2]
    pa0, pa = cm.prior_A(key); logpA = np.log(np.concatenate([[pa0], pa]))
    lA0 = cm._lse(T * A0, axis=1) - np.log(A0.shape[1]); lA0[0] = 0.0
    lAB_o = cm._lse(T * AB, axis=(3, 4)) - np.log(AB.shape[3] * AB.shape[4])
    lAU = cm._lse(T * AU, axis=(2, 3)) - np.log(AU.shape[2] * AU.shape[3])
    jB = np.zeros((13, 24)); jU = np.zeros((13, 24)); j0 = np.zeros(13)
    for ia in range(13):
        ap = None if ia == 0 else cm.A_PITCHES[ia - 1]
        pps = [cm.prior_B_given_A(ap, key, w)[2] for w in w_outs]
        p0, pu, _ = cm.prior_B_given_A(ap, key)
        lp = np.log(np.stack(pps, axis=1) / nO + 1e-300)               # (24, nO): P(pitch, onset)
        jB[ia] = logpA[ia] + np.log(1 - p0 - pu) + cm._lse(lAB_o[ia] + lp, axis=1)
        jU[ia] = logpA[ia] + np.log(pu) + np.log(np.mean(np.stack(pps, axis=1), axis=1) + 1e-300) + lAU[ia]
        j0[ia] = logpA[ia] + np.log(p0) + lA0[ia]
    Z = cm._lse(np.concatenate([jB.ravel(), jU.ravel(), j0]))
    return dict(P=np.exp(cm._lse(jB, axis=0) - Z), P_abs=float(np.exp(cm._lse(j0) - Z)),
                P_unk=float(np.exp(cm._lse(jU.ravel()) - Z)))


def variant_post(v, sl, key, T, lr):
    ex = np.full(24, lr(sl['flux'])) if v in ('c', 'd') else None
    if v == 'a': return cm.posterior(sl['tF'], T, None)
    if v == 'b': return cm.posterior(sl['tF'], T, key)
    if v == 'c': return cm.posterior(sl['tF'], T, None, extra_logB=ex)
    if v == 'd': return cm.posterior(sl['tF'], T, key, extra_logB=ex)
    if v == 'e': return cm.posterior(sl['tE'], T, key)
    if v == 'f': return cm.posterior(sl['tE'], T, None)
    if v == 'e2': return posterior_onsetkey(sl['tE'], T, key, W_OUT_INT)
    if v == 'e_wrongkey': return cm.posterior(sl['tE'], T, (key + 1) % 12)
    if v == 'e_shift': return cm.posterior(sl['tS'], T, key)
    raise ValueError(v)


def collect(items, v, T, lr):
    ids, P, t, acc, extra = [], [], [], [], []
    for it in items:
        for sl in it['slots']:
            po = variant_post(v, sl, it['key'], T, lr)
            for j, p in enumerate(cm.B_PITCHES):
                ids.append(it['seed']); P.append(po['P'][j]); t.append(1.0 if sl['b'] == p else 0.0)
            j = int(np.argmax(po['P']))
            best = max(po['P'][j], po['P_abs'], po['P_unk'])
            state = cm.B_PITCHES[j] if best == po['P'][j] else None
            acc.append((it['seed'], float(state == sl['b'])))
            extra.append((it, sl, po))
    return np.array(ids), np.array(P), np.array(t), np.array(acc), extra


VARS = ['a', 'b', 'c', 'd', 'e', 'f', 'e2']
T_OF = {'e_wrongkey': 'e', 'e_shift': 'e'}


def main():
    OFF = int(os.environ.get('DRY_SEED_OFFSET', 0))        # dry run = code check on non-scored seeds
    t0 = time.time(); R = dict(worlds={}, marks={})
    with Pool(2) as pool:
        data = {}
        for world, dv, sc in (('IND', 2000, 3000), ('INT', 2100, 3100)):
            data[world] = (pool.map(run_item, [(OFF + dv + i, world) for i in range(12 if OFF == 0 else 2)], chunksize=1),
                           pool.map(run_item, [(OFF + sc + i, world) for i in range(40 if OFF == 0 else 3)], chunksize=1))
    for world, (dev, test) in data.items():
        # broadband attack term: logistic on dev, turned into a likelihood ratio
        x = np.array([sl['flux'] for it in dev for sl in it['slots']]); tt = np.array([float(sl['b'] is not None) for it in dev for sl in it['slots']])
        w = fit_platt(x, tt); base = np.clip(tt.mean(), 0.05, 0.95)
        lr = lambda f, w=w, base=base: float((w[0] * f + w[1]) - np.log(base / (1 - base)))
        Ts = {}
        for v in VARS:
            best = None
            for T in T_GRID:
                _, P, t, _, _ = collect(dev, v, T, lr); l = float(np.mean(logloss(P, t)))
                if best is None or l < best[1]: best = (T, l)
            Ts[v] = best[0]
        W = dict(T=Ts, attack_logistic=w, variants={}); store = {}
        for v in VARS + ['e_wrongkey', 'e_shift']:
            ids, P, t, acc, extra = collect(test, v, Ts[T_OF.get(v, v)], lr)
            ll = logloss(P, t); _, ece = reliability(P, t)
            store[v] = (ids, ll, acc, extra, P, t)
            W['variants'][v] = dict(logloss=float(ll.mean()), brier=float(np.mean((P - t) ** 2)), ece=ece,
                                    top1_accuracy=float(acc[:, 1].mean()))

        def diff(v1, v2):
            ids, l1 = store[v1][0], store[v1][1]; l2 = store[v2][1]
            return float(l1.mean() - l2.mean()), item_boot(ids, l1, lambda ix: l1[ix].mean() - l2[ix].mean())
        W['diffs'] = {f'{a}-{b}': diff(a, b) for a, b in (('e', 'd'), ('e', 'f'), ('e2', 'e'), ('f', 'c'), ('d', 'a'), ('b', 'a'), ('c', 'a'))}
        # watch cases
        for v in ('e', 'e2', 'd'):
            ex = store[v][3]
            sim = {True: [], False: []}; ook = []
            for it, sl, po in ex:
                if sl['b'] is None: continue
                j = cm.B_PITCHES.index(sl['b'])
                if sl['io'] == 0 and sl['a'] is not None and sl['b'] - sl['a'] in (12, 7, 19):
                    sim[it['twin']].append(float(np.argmax(po['P']) == j and po['P'][j] >= 0.5))
                inkey = cm.key_weights([sl['b']], it['key'], 0.0)[0] == 1.0
                if (not inkey) and sl['rel'] >= -6 and not (sl['a'] is not None and sl['b'] - sl['a'] in (12, 7, 19)):
                    ook.append(float(po['P'][j] >= 0.5))
            W['variants'][v]['simultaneous_oct_fifth'] = dict(own_shape=[len(sim[False]), float(np.mean(sim[False])) if sim[False] else None],
                                                             same_shape=[len(sim[True]), float(np.mean(sim[True])) if sim[True] else None])
            W['variants'][v]['out_of_key_real'] = [len(ook), float(np.mean(ook)) if ook else None]
        R['worlds'][world] = W
    I, N_ = R['worlds']['IND'], R['worlds']['INT']
    g_ed = -I['diffs']['e-d'][0]; g_ef = -I['diffs']['e-f'][0]
    lost_shift = I['variants']['e_shift']['logloss'] - I['variants']['e']['logloss']
    lost_key = I['variants']['e_wrongkey']['logloss'] - I['variants']['e']['logloss']
    M = R['marks']
    M['K1'] = dict(diff=I['diffs']['e-d'], acc_e=I['variants']['e']['top1_accuracy'], acc_d=I['variants']['d']['top1_accuracy'],
                   passed=bool(I['diffs']['e-d'][1][1] < 0 and I['variants']['e']['top1_accuracy'] >= I['variants']['d']['top1_accuracy']))
    M['K2'] = dict(gain=g_ed, lost_when_shifted=lost_shift, passed=bool(g_ed > 0 and lost_shift >= 0.5 * g_ed))
    M['K3'] = dict(diff=I['diffs']['e-f'], passed=bool(I['diffs']['e-f'][1][1] < 0))
    M['K4'] = dict(gain=g_ef, lost_with_wrong_key=lost_key, passed=bool(g_ef > 0 and lost_key >= 0.5 * g_ef))
    M['K5'] = dict(diff=N_['diffs']['e2-e'], passed=bool(N_['diffs']['e2-e'][1][1] < 0))
    M['K6'] = dict(diff=I['diffs']['e2-e'], passed=bool(not I['diffs']['e2-e'][1][1] < 0))
    o1, o2 = I['variants']['e']['out_of_key_real'], N_['variants']['e2']['out_of_key_real']
    M['K7'] = dict(e_IND=o1, e2_INT=o2, passed=bool(o1[1] is not None and o2[1] is not None and o1[1] >= 0.9 and o2[1] >= 0.9))
    R['seconds'] = time.time() - t0
    json.dump(R, open(os.path.join(HERE, 'results_test2.json' if OFF == 0 else 'dry_test2.json'), 'w'), indent=1)
    for w_, W in R['worlds'].items():
        print(w_, 'T', W['T'])
        for v, d in W['variants'].items(): print('  ', v, d)
        print('  diffs', W['diffs'])
    for k, v in M.items(): print(k, 'PASS' if v['passed'] else 'FAIL', v)


if __name__ == '__main__':
    main()
