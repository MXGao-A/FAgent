import json, re, numpy as np, sys
r = json.load(open('results/lightgbm/results.json'))
groups = {}
for k, v in r.items():
    parts = k.split('|'); tag, lib = parts[0], parts[1]
    if tag != 'ours' or 'IC_ranklabel' not in v['test']: continue
    setting = '|'.join(p for p in parts[3:] if not p.startswith('seed'))
    groups.setdefault((lib + (' [' + setting + ']' if setting else '')), []).append(v)
print(f"{'library':60s} {'n':>4} {'seeds':>5} {'RankIC':>14} {'IC(rank lab)':>14} {'ARR':>15} {'IR':>12} {'MDD':>8}")
for lib, vs in groups.items():
    f = lambda key: np.array([v['test'][key] for v in vs])
    s = lambda a, p=4, m=1: f"{a.mean()*m:.{p}f}±{a.std()*m:.{p}f}"
    print(f"{lib:60s} {vs[0]['n_factors']:4d} {len(vs):5d} {s(f('RankIC')):>14} {s(f('IC_ranklabel')):>14} {s(f('ARR'),2,100)+'%':>15} {s(f('IR'),2):>12} {f('MDD').mean():8.3f}")
