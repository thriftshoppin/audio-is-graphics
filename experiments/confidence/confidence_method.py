"""confidence_method.py -- the frozen confidence method (Fable, 2026-12-22). NumPy/SciPy only.

One slot of stereo audio is explained by rival complete stories. A story says, for each named
source, which pitch it plays (or that it is absent), at which level. Each story predicts the
whole slot. Nothing in a story is fitted to the slot it is scored on: levels are a grid that
is summed over, recipes (skyline, envelope, stereo place) come from outside the slot.

Model of one slot (positive-frequency bins of the Hann-windowed FFT, both channels stacked):
    Y = sum_k c_k * atom_k + noise,   c_k ~ CN(0, g^2 * H_k^2),   noise ~ CN(0, nu(f))
- atom_k = spectrum of envelope(t) * exp(j 2 pi f_k t), scaled by the source's L/R gains.
- random phase per partial (complex Gaussian amplitude): the skyline is used as a POWER pattern.
- nu(f): local noise floor = running median of the slot's own power spectrum.
Log evidence of a story against "nothing but noise":
    Delta = u^H M^-1 u - log det M,   M = I + D^1/2 G D^1/2,  u = D^1/2 b,
    G = atoms^H atoms (whitened), b = atoms^H Y (whitened), D = diag(g^2 H_k^2).
Two sources on the same tooth with the same envelope and stereo place give identical atoms:
G then only sees their sum. That is the shared-tooth ambiguity, and it is in the algebra.
"""
import numpy as np
from scipy.ndimage import median_filter

FS = 8000
N = 3200                      # 0.4 s slot
F_LO, F_HI = 60.0, 3500.0
_freqs = np.fft.rfftfreq(N, 1 / FS)
BLO = int(np.searchsorted(_freqs, F_LO)); BHI = int(np.searchsorted(_freqs, F_HI))
NB = BHI - BLO
WIN = np.hanning(N)
T_AX = np.arange(N) / FS
MED_HALF = 16                 # +-40 Hz median window for the noise floor

A_PITCHES = list(range(38, 50))        # bass range
B_PITCHES = list(range(45, 69))        # upper range
A_LEVELS_DB = [-9, -6, -3, 0, 3, 6]    # dB re R0 (see slot_stats)
B_LEVELS_DB = [-15, -12, -9, -6, -3, 0, 3, 6]   # the bottom of this grid is the claim's level floor


def midi_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def env_curve(kind, onset=0.0):
    t = T_AX - onset
    e = np.zeros(N)
    on = t >= 0
    if kind == 'A':       # plucked: 3 ms attack, 0.30 s decay
        e[on] = np.minimum(t[on] / 0.003, 1.0) * np.exp(-t[on] / 0.30)
    elif kind == 'B':     # bowed/pad: 40 ms attack, slow decay
        e[on] = (0.5 - 0.5 * np.cos(np.pi * np.minimum(t[on] / 0.040, 1.0))) * np.exp(-t[on] / 1.5)
    elif kind == 'flat':  # no shape knowledge
        e[on] = np.minimum(t[on] / 0.010, 1.0)
    else:
        raise ValueError(kind)
    return e


def skyline(kind):
    if kind == 'A':
        k = np.arange(1, 11); h = 1.0 / k
    elif kind == 'B':
        k = np.arange(1, 9); h = k ** -0.7 * np.where(k % 2 == 1, 1.0, 0.5)
    elif kind == 'C':
        k = np.arange(1, 7); h = k ** -1.2
    elif kind == 'U':
        k = np.arange(1, 9); h = np.ones(8)
    else:
        raise ValueError(kind)
    return h / np.sqrt(np.sum(h ** 2))


class Recipe:
    """What the method is told about a source: skyline, envelope kind, stereo gains."""
    def __init__(self, name, sky, env, pan):
        self.name, self.sky, self.env = name, sky, env
        self.pan = None if pan is None else np.asarray(pan, float)   # None = free stereo (unknown source)
        self.H = skyline(sky)
        self.K = len(self.H)


_atom_cache = {}


def atom_spec(f, env, onset):
    key = (round(f, 4), env, round(onset, 4))
    if key not in _atom_cache:
        a = env_curve(env, onset) * np.exp(2j * np.pi * f * T_AX)
        _atom_cache[key] = np.fft.fft(WIN * a)[BLO:BHI] / 2.0
    return _atom_cache[key]


def atom_time(f, env, onset):
    return env_curve(env, onset) * np.exp(2j * np.pi * f * T_AX)


def component(rec, pitch, onset=0.0):
    """Raw (unwhitened) stereo atoms (2*NB, n) and relative variances (n,) for one source at one pitch."""
    cols, rv = [], []
    for k in range(rec.K):
        f = midi_hz(pitch) * (k + 1)
        if f >= F_HI - 20:
            continue
        F = atom_spec(f, rec.env, onset)
        if rec.pan is None:
            z = np.zeros(NB, complex)
            cols.append(np.concatenate([F, z])); rv.append(rec.H[k] ** 2 / 2)
            cols.append(np.concatenate([z, F])); rv.append(rec.H[k] ** 2 / 2)
        else:
            cols.append(np.concatenate([rec.pan[0] * F, rec.pan[1] * F])); rv.append(rec.H[k] ** 2)
    return np.array(cols).T, np.array(rv)


def slot_stats(y):
    """y: (2, N). Returns whitened spectrum (2*NB,), 1/sqrt(nu) (2*NB,), level reference R0."""
    Y = np.fft.fft(WIN[None] * y, axis=1)[:, BLO:BHI]
    P = np.abs(Y) ** 2
    nu = np.stack([median_filter(P[c], size=2 * MED_HALF + 1, mode='nearest') for c in range(2)]) / np.log(2)
    nu = np.maximum(nu, 1e-12 * P.max() + 1e-30)
    isd = 1.0 / np.sqrt(nu)
    R0 = np.sqrt(2 * (np.mean(y[0] ** 2) + np.mean(y[1] ** 2)))
    return (Y * isd).ravel(), isd.ravel(), R0


def delta_grid(G, b, idxA, rvA, a2A, idxB, rvB, a2B):
    """Log evidence vs noise-only for every (level of A, level of B). Returns (len(a2A), len(a2B))."""
    la, lb = len(a2A), len(a2B)
    idx = np.concatenate([idxA, idxB]).astype(int)
    n = len(idx)
    if n == 0:
        return np.zeros((la, lb))
    Gs = G[np.ix_(idx, idx)]; bs = b[idx]
    sA = np.sqrt(np.outer(a2A, rvA)); sB = np.sqrt(np.outer(a2B, rvB))
    s = np.concatenate([np.repeat(sA, lb, axis=0), np.tile(sB, (la, 1))], axis=1)
    M = s[:, :, None] * Gs[None] * s[:, None, :] + np.eye(n)[None]
    u = s * bs[None]
    L = np.linalg.cholesky(M)
    logdet = 2 * np.sum(np.log(np.real(np.diagonal(L, axis1=1, axis2=2))), axis=1)
    x = np.linalg.solve(M, u[..., None])[..., 0]
    quad = np.real(np.sum(np.conj(u) * x, axis=1))
    return (quad - logdet).reshape(la, lb)


class SlotModel:
    """Whitened dictionary for one slot. comps: list of (label, raw_atoms, relvar)."""
    def __init__(self, y, comps):
        self.Yw, self.isd, self.R0 = slot_stats(y)
        self.labels = [c[0] for c in comps]
        self.idx, self.rv = [], []
        cols, p = [], 0
        for _, raw, rv in comps:
            cols.append(raw); self.idx.append(np.arange(p, p + raw.shape[1])); self.rv.append(rv); p += raw.shape[1]
        if p:
            Phi = np.concatenate(cols, axis=1) * self.isd[:, None]
            self.G = Phi.conj().T @ Phi
            self.b = Phi.conj().T @ self.Yw
        self.where = {lab: i for i, lab in enumerate(self.labels)}

    def amps2(self, levels_db):
        return (self.R0 * 10 ** (np.asarray(levels_db, float) / 20)) ** 2

    def delta(self, labA, levA, labB, levB):
        e = np.zeros(0, int); z = np.zeros(0)
        if labA is None:
            iA, rA, aA = e, z, np.zeros(1)
        else:
            i = self.where[labA]; iA, rA, aA = self.idx[i], self.rv[i], self.amps2(levA)
        if labB is None:
            iB, rB, aB = e, z, np.zeros(1)
        else:
            i = self.where[labB]; iB, rB, aB = self.idx[i], self.rv[i], self.amps2(levB)
        return delta_grid(self.G, self.b, iA, rA, aA, iB, rB, aB)

    def post_mean(self, labs, levs_db):
        """Posterior mean complex amplitudes for a list of components at fixed levels (joint)."""
        idx = np.concatenate([self.idx[self.where[l]] for l in labs])
        d = np.concatenate([self.amps2([lv])[0] * self.rv[self.where[l]] for l, lv in zip(labs, levs_db)])
        s = np.sqrt(d)
        M = s[:, None] * self.G[np.ix_(idx, idx)] * s[None, :] + np.eye(len(idx))
        c = s * np.linalg.solve(M, s * self.b[idx])
        out, p = [], 0
        for l in labs:
            n = len(self.idx[self.where[l]]); out.append(c[p:p + n]); p += n
        return out


# ---------------------------------------------------------------- priors (the price list)
def key_weights(pitches, key, w_out):
    """key = root pitch class of a major key, or None for no key knowledge."""
    if key is None:
        return np.ones(len(pitches))
    scale = {(key + d) % 12 for d in (0, 2, 4, 5, 7, 9, 11)}
    return np.array([1.0 if p % 12 in scale else w_out for p in pitches])


P_A_ABSENT = 0.15
P_B_ABSENT, P_B_UNKNOWN = 0.35, 0.10
INTERVALS = {12: 0.35, 19: 0.15, 7: 0.15}     # B above A; the rest (0.35) is spread by key
W_OUT_A, W_OUT_B = 0.10, 0.25


def prior_A(key):
    w = key_weights(A_PITCHES, key, W_OUT_A)
    return P_A_ABSENT, (1 - P_A_ABSENT) * w / w.sum()


def prior_B_given_A(a_pitch, key, w_out=W_OUT_B, use_intervals=True):
    """Returns P(absent), P(unknown), and the pitch distribution (len 24) for B (and for the unknown)."""
    kw = key_weights(B_PITCHES, key, w_out)
    if a_pitch is None or not use_intervals:
        pp = kw / kw.sum()
    else:
        pp = np.zeros(len(B_PITCHES)); special = []
        for iv, pr in INTERVALS.items():
            j = B_PITCHES.index(a_pitch + iv); pp[j] = pr; special.append(j)
        rest = np.array([j not in special for j in range(len(B_PITCHES))])
        w = kw * rest
        pp = pp + (1 - sum(INTERVALS.values())) * w / w.sum()
    return P_B_ABSENT, P_B_UNKNOWN, pp


# ---------------------------------------------------------------- the two-source slot analysis
def evidence_tables(y, recA, recB, recU, b_onsets=(0.0,), a_env_onset=0.0):
    """Log evidence for every (A state, B state). Returns dict of arrays, levels kept as axes:
       'AB': (13, 24, n_onsets, LA, LB) with A index 0 = absent (its level axis is repeated),
       'AU': (13, 24, LA, LB), 'A0': (13, LA) for B absent."""
    comps = []
    for p in A_PITCHES:
        raw, rv = component(recA, p, a_env_onset); comps.append((('A', p), raw, rv))
    for p in B_PITCHES:
        for o in b_onsets:
            raw, rv = component(recB, p, o); comps.append((('B', p, o), raw, rv))
        raw, rv = component(recU, p, 0.0); comps.append((('U', p), raw, rv))
    sm = SlotModel(y, comps)
    LA, LB = len(A_LEVELS_DB), len(B_LEVELS_DB)
    AB = np.zeros((13, 24, len(b_onsets), LA, LB)); AU = np.zeros((13, 24, LA, LB)); A0 = np.zeros((13, LA))
    for ia in range(13):
        labA = None if ia == 0 else ('A', A_PITCHES[ia - 1])
        A0[ia] = sm.delta(labA, A_LEVELS_DB, None, None)[:, 0] if labA else 0.0
        for jb, p in enumerate(B_PITCHES):
            for io, o in enumerate(b_onsets):
                AB[ia, jb, io] = sm.delta(labA, A_LEVELS_DB, ('B', p, o), B_LEVELS_DB)
            AU[ia, jb] = sm.delta(labA, A_LEVELS_DB, ('U', p), B_LEVELS_DB)
    # baseline feature: mean whitened power on B's teeth (nearest bin, both channels)
    Pw = (np.abs(sm.Yw) ** 2).reshape(2, NB).sum(0)
    feat = np.zeros(24)
    for jb, p in enumerate(B_PITCHES):
        fs_ = midi_hz(p) * np.arange(1, 9); fs_ = fs_[fs_ < F_HI - 20]
        bins = np.clip(np.round(fs_ * N / FS).astype(int) - BLO, 0, NB - 1)
        feat[jb] = np.log(np.mean(Pw[bins]) + 1e-12)
    return dict(AB=AB, AU=AU, A0=A0, feat=feat, R0=sm.R0)


def _lse(x, axis=None):
    m = np.max(x, axis=axis, keepdims=True)
    r = m + np.log(np.sum(np.exp(x - m), axis=axis, keepdims=True))
    return np.squeeze(r, axis=axis) if axis is not None else float(r.ravel()[0])


def posterior(tab, T, key, w_out=W_OUT_B, use_intervals=True, onset_prior=None, extra_logB=None):
    """Combine audio evidence (scaled by T) with the price list.
    Returns: P (24,) = P(B plays pitch), P_abs, P_unk, logBF (24,) audio-only evidence for each
    pitch claim against everything else, prior (24,), and logL (25,) = log likelihood of each
    B state (0 = absent, 1.. = pitch) with A summed out (used for whole-line comparisons).
    onset_prior: (nO,) or (24, nO). extra_logB: optional (24,) added log-likelihood for B present."""
    AB, AU, A0 = tab['AB'], tab['AU'], tab['A0']
    nO = AB.shape[2]
    op = np.full(nO, 1.0 / nO) if onset_prior is None else np.asarray(onset_prior, float)
    pa0, pa = prior_A(key)
    logpA = np.log(np.concatenate([[pa0], pa]))                         # (13,)
    lA0 = _lse(T * A0, axis=1) - np.log(A0.shape[1])                    # (13,)
    lA0[0] = 0.0
    lAB_o = _lse(T * AB, axis=(3, 4)) - np.log(AB.shape[3] * AB.shape[4])   # (13,24,nO)
    opm = op if op.ndim == 2 else np.tile(op, (24, 1))
    lAB = _lse(lAB_o + np.log(opm + 1e-300)[None], axis=2)              # (13,24)
    if extra_logB is not None:
        lAB = lAB + extra_logB[None, :]
    lAU = _lse(T * AU, axis=(2, 3)) - np.log(AU.shape[2] * AU.shape[3])     # (13,24)
    joint_B = np.zeros((13, 24)); joint_U = np.zeros((13, 24)); joint_0 = np.zeros(13)
    like_B = np.zeros((13, 24)); prior_pitch = np.zeros(24)
    for ia in range(13):
        ap = None if ia == 0 else A_PITCHES[ia - 1]
        p0, pu, pp = prior_B_given_A(ap, key, w_out, use_intervals)
        with np.errstate(divide='ignore'):
            lp = np.log(pp)
        joint_B[ia] = logpA[ia] + np.log(1 - p0 - pu) + lp + lAB[ia]
        joint_U[ia] = logpA[ia] + np.log(pu) + lp + lAU[ia]
        joint_0[ia] = logpA[ia] + np.log(p0) + lA0[ia]
        like_B[ia] = logpA[ia] + lAB[ia]
        prior_pitch += np.exp(logpA[ia]) * (1 - p0 - pu) * pp
    allv = np.concatenate([joint_B.ravel(), joint_U.ravel(), joint_0])
    Z = _lse(allv)
    P_pitch = np.exp(_lse(joint_B, axis=0) - Z)
    P_abs = float(np.exp(_lse(joint_0) - Z)); P_unk = float(np.exp(_lse(joint_U.ravel()) - Z))
    eps = 1e-300
    logBF = (np.log(P_pitch + eps) - np.log(1 - P_pitch + 1e-15)) - (np.log(prior_pitch + eps) - np.log(1 - prior_pitch))
    logL_line = np.concatenate([[_lse(logpA + lA0)], _lse(like_B, axis=0)])
    return dict(P=P_pitch, P_abs=P_abs, P_unk=P_unk, logBF=logBF, prior=prior_pitch, logL=logL_line)


LOG3 = np.log(3.0)


def verdict(P, logBF):
    if P >= 0.8 and logBF >= LOG3:
        return 'CONFIRMED'
    if P <= 0.2 and logBF <= -LOG3:
        return 'REJECTED'
    return 'CANNOT_TELL'


# ---------------------------------------------------------------- synthesis (the made-up world)
def synth_note(rng, rec_true, pitch, amp, onset=0.0, jitter_db=1.5):
    """Stereo note (2, N): random phase per partial, per-partial level jitter. rec_true.pan must be set."""
    y = np.zeros(N)
    for k in range(rec_true.K):
        f = midi_hz(pitch) * (k + 1)
        if f >= F_HI - 20:
            continue
        a = amp * rec_true.H[k] * 10 ** (rng.normal(0, jitter_db) / 20)
        y += a * env_curve(rec_true.env, onset) * np.cos(2 * np.pi * f * T_AX + rng.uniform(0, 2 * np.pi))
    return np.stack([rec_true.pan[0] * y, rec_true.pan[1] * y])


def background(rng, white=0.004, pink=0.03):
    out = np.zeros((2, N))
    f = np.fft.rfftfreq(N, 1 / FS); f[0] = f[1]
    for c in range(2):
        w = rng.normal(0, 1, N)
        S = np.fft.rfft(rng.normal(0, 1, N))
        p = np.fft.irfft(S / np.sqrt(f / 100.0), N); p = p / np.std(p)
        out[c] = white * w + pink * p
    return out
