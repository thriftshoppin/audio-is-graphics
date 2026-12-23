"""make_graphs.py -- draws the graphs from the results_*.json files next to this script.
Synthetic graphs go to ./graphs. The real-song graph (if results_real.json exists) goes to ./private.
matplotlib is used for plotting only; the tests themselves are NumPy/SciPy."""
import json, os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(HERE, 'graphs'); os.makedirs(G, exist_ok=True)
plt.rcParams.update({'font.size': 13, 'axes.titlesize': 14, 'figure.dpi': 130})
BLUE, GREY, RED, GREEN = '#1f77b4', '#888888', '#c0392b', '#2e8b57'


def load(name):
    p = os.path.join(HERE, name)
    return json.load(open(p)) if os.path.exists(p) else None


def rel_points(tab):
    return [(r[3], r[4], r[2]) for r in tab if r[2]]


def calib(r1):
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.6))
    sets = [('All pitch claims, normal world', r1['info']['reliability_method'], r1['info']['reliability_baseline'], r1['info']['n_claims_main'], '120 songs'),
            ('All pitch claims, noisy world', r1['info']['hard']['reliability_method'], r1['info']['hard']['reliability_baseline'], r1['info']['hard']['n_claims'], '80 songs'),
            ('Hard cases only: octave on shared teeth', r1['marks']['M1b-g']['reliability'], None, r1['marks']['M1b-g']['n'], '40 songs')]
    for ax, (title, tm, tb, n, songs) in zip(axes, sets):
        ax.plot([0, 1], [0, 1], '--', color=GREY, label='perfect')
        for tab, col, lab in ((tm, BLUE, 'this method'), (tb, RED, 'plain baseline')):
            if tab is None: continue
            pts = rel_points(tab)
            ax.plot([p[0] for p in pts], [p[1] for p in pts], '-', color=col, alpha=0.5)
            ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=[30 + 25 * np.log10(p[2]) * 4 for p in pts], color=col, label=lab, zorder=3)
            if col == BLUE:
                for p in pts:
                    ax.annotate(str(p[2]), (p[0], p[1]), textcoords='offset points', xytext=(6, -14), fontsize=9, color=col)
        ax.set_title(f'{title}\n{n} claims, {songs}')
        ax.set_xlabel('stated confidence (0 to 1)'); ax.set_ylabel('share that were true (0 to 1)')
        ax.set_xlim(-0.03, 1.03); ax.set_ylim(-0.03, 1.03); ax.legend(loc='upper left', fontsize=10)
    fig.suptitle('When it says 80%, is it right 80% of the time?  (numbers beside dots = claims in that bin)', fontsize=15)
    fig.tight_layout(); fig.savefig(os.path.join(G, '1_calibration.png')); plt.close(fig)


def cases(r1):
    m = r1['marks']
    rows = [('B absent, A alone\n(false finds)', m['M2']['halluc'], m['M2']['baseline_halluc'], m['M2']['n'], 0.05, 'max'),
            ('B there, octave/fifth,\nown attack+stereo\n(found)', m['M3']['detect'], m['M3']['baseline_detect'], m['M3']['n'], 0.90, 'min'),
            ('Out-of-key note\nreally there (found)', m['M6']['detect'], None, m['M6']['n'], 0.90, 'min'),
            ('Same, out-of-key\nBANNED (found)', m['M6']['detect_banned'], None, m['M6']['n'], None, None),
            ('Wrong key claims\n(false finds)', m['M5b']['halluc'], m['M5b']['baseline_halluc'], m['M5b']['n'], 0.05, 'max'),
            ('Wrong bar claims\n(false finds)', m['M7b']['halluc'], m['M7b']['baseline_halluc'], m['M7b']['n'], 0.05, 'max'),
            ('Unknown source on\nB teeth (false finds)', m['M8']['halluc'], None, m['M8']['n'], 0.10, 'max')]
    fig, ax = plt.subplots(figsize=(13, 6.2)); x = np.arange(len(rows))
    ax.bar(x - 0.2, [100 * r[1] for r in rows], 0.4, color=BLUE, label='this method')
    ax.bar(x + 0.2, [100 * (r[2] if r[2] is not None else 0) for r in rows], 0.4, color=RED, label='plain baseline (where run)')
    for i, r in enumerate(rows):
        ax.text(i - 0.2, 100 * r[1] + 1.5, f"{100 * r[1]:.0f}%", ha='center', fontsize=10)
        if r[2] is not None: ax.text(i + 0.2, 100 * r[2] + 1.5, f"{100 * r[2]:.0f}%", ha='center', fontsize=10)
        if r[4] is not None:
            ax.plot([i - 0.45, i + 0.45], [100 * r[4]] * 2, color='k', lw=2)
            ax.text(i + 0.46, 100 * r[4], 'max' if r[5] == 'max' else 'min', fontsize=9, va='center')
    ax.set_xticks(x); ax.set_xticklabels([f"{r[0]}\nn={r[3]}" for r in rows], fontsize=9.5)
    ax.set_ylabel('share of claims with P >= 0.5 (%)'); ax.set_ylim(0, 112); ax.legend(fontsize=10)
    ax.set_title('Known-answer cases (black line = pass mark)')
    fig.tight_layout(); fig.savefig(os.path.join(G, '2_known_answer_cases.png')); plt.close(fig)


def cannot_tell(r1):
    m = r1['marks']
    rows = [('True shared teeth\n(octave, same shape,\nsame place)', m['M4b']['cannot_tell'], m['M4b']['confidently_wrong'], m['M4b']['n']),
            ('Octave, same shape,\nbut clear teeth\nabove A', m['M4']['cannot_tell'], m['M4']['confidently_wrong'], m['M4']['n']),
            ('Pump vs envelope,\nnotes evenly spaced', m['M9a']['cannot_tell'], m['M9a']['wrong'], m['M9a']['n']),
            ('Pump vs envelope,\none note off grid', m['M9c']['cannot_tell'], m['M9c']['wrong'], m['M9c']['n']),
            ('Pump vs envelope,\nsyncopated', m['M9b']['cannot_tell'], m['M9b']['wrong'], m['M9b']['n'])]
    fig, ax = plt.subplots(figsize=(12, 5.8)); x = np.arange(len(rows))
    ct = np.array([100 * r[1] for r in rows]); wr = np.array([100 * r[2] for r in rows]); ok = 100 - ct - wr
    ax.bar(x, ct, color=GREY, label='"cannot tell"'); ax.bar(x, ok, bottom=ct, color=GREEN, label='confident and right')
    ax.bar(x, wr, bottom=ct + ok, color=RED, label='confident and wrong')
    for i in range(len(rows)): ax.text(i, ct[i] / 2 if ct[i] > 8 else ct[i] + 3, f"{ct[i]:.0f}%", ha='center', fontsize=11)
    ax.set_xticks(x); ax.set_xticklabels([f"{r[0]}\nn={r[3]}" for r in rows], fontsize=10)
    ax.set_ylabel('share of verdicts (%)'); ax.set_ylim(0, 105); ax.legend(fontsize=10, loc='lower right')
    ax.set_title('Where the answer should be a tie, does it say "cannot tell"?')
    fig.tight_layout(); fig.savefig(os.path.join(G, '3_cannot_tell.png')); plt.close(fig)


def key_attack(r2):
    names = [('a', 'harmonics\nonly'), ('b', '+ key'), ('c', '+ attack\n(broadband)'), ('d', '+ key\n+ attack\n(separate)'),
             ('f', 'event\nmodel,\nno key'), ('e', 'event\nmodel\n+ key'), ('e2', 'event model,\nkey depends\non attack'),
             ('e_wrongkey', 'event\n+ key,\nWRONG\nkey'), ('e_shift', 'event\n+ key,\nstarts\n50 ms OFF')]
    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    for j, (w, wt) in enumerate((('IND', 'World where key and attack are unrelated'), ('INT', 'World where late notes ignore the key'))):
        V = r2['worlds'][w]['variants']; x = np.arange(len(names))
        col = [GREY] * 4 + [BLUE] * 3 + [RED] * 2
        ax = axes[0, j]; vals = [V[n]['logloss'] for n, _ in names]
        ax.bar(x, vals, color=col)
        for i, v in enumerate(vals): ax.text(i, v, f"{v:.4f}", ha='center', va='bottom', fontsize=8.5)
        ax.set_xticks(x); ax.set_xticklabels([l for _, l in names], fontsize=7.5); ax.set_ylabel('log loss per claim (lower is better)')
        ax.set_title(f'{wt}\n40 songs, 320 slots, 7,680 claims')
        ax = axes[1, j]; vals = [100 * V[n]['top1_accuracy'] for n, _ in names]
        ax.bar(x, vals, color=col)
        for i, v in enumerate(vals): ax.text(i, v, f"{v:.0f}%", ha='center', va='bottom', fontsize=9)
        ax.set_xticks(x); ax.set_xticklabels([l for _, l in names], fontsize=7.5); ax.set_ylabel('slots with the right answer (%)'); ax.set_ylim(0, 108)
    fig.suptitle('Key and attack: separate terms (grey) against one event model (blue); red = controls', fontsize=15)
    fig.tight_layout(); fig.savefig(os.path.join(G, '4_key_and_attack.png')); plt.close(fig)


def peel(r3):
    P = r3['procs']; orders = ['loudest', 'clearest', 'random', 'quietest']; kinds = [('', 'plain peel'), ('+refit', '+ re-fit'), ('+gate', '+ residual check'), ('+refit+gate', '+ both')]
    fig, axes = plt.subplots(1, 2, figsize=(15, 6)); x = np.arange(len(orders)); cols = [GREY, '#b0c4de', '#e39b4d', BLUE]
    for ax, key, yl, tt in ((axes[0], 'errC_mean_dB', 'error of the quiet part (dB, lower is better)', 'How well the quiet part comes out'),
                            (axes[1], 'false_finds', 'false "found it" on absent quiet part (%)', 'How often an absent quiet part is "found"')):
        for k, (suf, lab) in enumerate(kinds):
            vals = [P[o + suf][key] * (100 if key == 'false_finds' else 1) for o in orders]
            ax.bar(x + (k - 1.5) * 0.2, vals, 0.2, color=cols[k], label=lab)
        jv = P['joint'][key] * (100 if key == 'false_finds' else 1)
        ax.axhline(jv, color=GREEN, lw=2.5, label=f'joint solve, no order ({jv:.1f})')
        ax.set_xticks(x); ax.set_xticklabels([o + ' first' for o in orders]); ax.set_ylabel(yl); ax.legend(fontsize=9.5, loc='center right' if key == 'errC_mean_dB' else 'upper left')
        ax.set_title(f"{tt}\n40 songs, {r3['n_slots']} slots, quiet part there in {r3['n_c_there']}")
    fig.suptitle('Peel order, with and without the residual check', fontsize=15)
    fig.tight_layout(); fig.savefig(os.path.join(G, '5_peel_order.png')); plt.close(fig)


def marks_table(allr):
    rows = []
    for tname, r in allr:
        if r is None: continue
        for k, v in r['marks'].items():
            rows.append((tname, k, v['passed'], v.get('scored', True)))
    fig, ax = plt.subplots(figsize=(13, 0.42 * len(rows) / 2 + 2)); ax.axis('off')
    half = (len(rows) + 1) // 2
    for i, (t, k, p, sc) in enumerate(rows):
        cx = 0.02 + 0.5 * (i // half); cy = 1 - (i % half + 1) / (half + 1)
        lab = 'PASS' if p else ('NOT SCORED' if not sc else 'FAIL')
        ax.text(cx, cy, f"{t}  {k}", fontsize=12, transform=ax.transAxes)
        ax.text(cx + 0.3, cy, lab, fontsize=12, color=GREEN if p else RED, weight='bold', transform=ax.transAxes)
    ax.set_title('Every pass mark and how it came out (marks were written before the runs)')
    fig.tight_layout(); fig.savefig(os.path.join(G, '6_all_marks.png')); plt.close(fig)


def real(rr):
    P = os.path.join(HERE, 'private'); os.makedirs(P, exist_ok=True)
    m = rr['marks']; lv = m['P2']['levels']
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.6))
    ax = axes[0]; labs = ['0 dB', '-6 dB', '-12 dB']; keys = ['0', '-6', '-12']; x = np.arange(3)
    conf = np.array([100 * lv[k]['confirmed'] for k in keys]); ct = np.array([100 * lv[k]['cannot_tell'] for k in keys]); rj = np.array([100 * lv[k]['rejected'] for k in keys])
    ax.bar(x, conf, color=GREEN, label='CONFIRMED'); ax.bar(x, ct, bottom=conf, color=GREY, label='CANNOT TELL'); ax.bar(x, rj, bottom=conf + ct, color=RED, label='REJECTED (a miss)')
    ax.set_xticks(x); ax.set_xticklabels([f"{l}\nn={lv[k]['n']}" for l, k in zip(labs, keys)]); ax.set_xlabel('level of the planted sound relative to the song')
    ax.set_ylabel('verdict on the true pitch (%)'); ax.legend(fontsize=10); ax.set_title('Planted known sound in the real song:\nwhat the method said about the true pitch')
    ax = axes[1]
    vals = [100 * m['P1']['slots_with_any_false_find'], 100 * m['P1']['baseline_slots_with_any'], 100 * m['P3']['rate'], 100 * m['P4']['rate']]
    ax.bar(range(4), vals, color=[BLUE, RED, BLUE, BLUE])
    for i, v in enumerate(vals): ax.text(i, v + 0.5, f"{v:.1f}%", ha='center')
    ax.set_xticks(range(4)); ax.set_xticklabels([f"no plant:\nany false find\nn={m['P1']['n_slots']} slots", 'same,\nplain baseline', f"wrong key\nn={m['P3']['n']}", f"wrong bar\nn={m['P4']['n']}"], fontsize=10)
    ax.set_ylim(0, max(vals) * 1.25 + 1)
    ax.set_ylabel('false finds (%)'); ax.set_title('False finds in the real song (one song, private)')
    fig.tight_layout(); fig.savefig(os.path.join(P, 'real_song_plants.png')); plt.close(fig)
    pts = rel_points(m['P5']['reliability'])
    fig, ax = plt.subplots(figsize=(6.5, 6)); ax.plot([0, 1], [0, 1], '--', color=GREY)
    ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=[40 + 30 * np.log10(p[2]) * 3 for p in pts], color=BLUE)
    for p in pts: ax.annotate(str(p[2]), (p[0], p[1]), textcoords='offset points', xytext=(6, -14), fontsize=9)
    ax.set_xlabel('stated confidence of the best guess'); ax.set_ylabel('share that were true'); ax.set_title(f"Real song, planted sound: calibration of the best guess\n{rr['info']['n_slots']} slots, one song")
    fig.tight_layout(); fig.savefig(os.path.join(P, 'real_song_calibration.png')); plt.close(fig)


if __name__ == '__main__':
    r1, r2, r3, rr = load('results_test1.json'), load('results_test2.json'), load('results_test3.json'), load('results_real.json')
    if r1: calib(r1); cases(r1); cannot_tell(r1)
    if r2: key_attack(r2)
    if r3: peel(r3)
    marks_table([('Test 1', r1), ('Test 2', r2), ('Test 3', r3)])
    if rr: real(rr)
    print('graphs written')
