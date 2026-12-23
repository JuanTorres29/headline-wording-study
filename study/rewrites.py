"""How far does the click rate really move when a headline is swapped for another one about the same story?

Two headlines never get the same number of clicks, even when they are identical. That luck is measured first, on the tests
that showed the very same headline and picture more than once, and then taken away from the differences between real rewrites.
"""
import json

import numpy as np
import pandas as pd
from scipy import optimize, stats

from clean import WORK, load

NODES, WEIGHTS = np.polynomial.hermite_e.hermegauss(40)
WEIGHTS = WEIGHTS / WEIGHTS.sum()


def luck(d):
    """Variance of the clicks between identical headlines: base * expected + growth * expected^2.

    Pure chance would be base = 1 and growth = 0.
    """
    key = ['test', 'picture', 'headline']
    a = d[d.groupby(key).impressions.transform('size') >= 2].copy()
    a['g'] = a.groupby(key).ngroup()
    total, views = a.groupby('g').clicks.transform('sum'), a.groupby('g').impressions.transform('sum')
    a = a[total > 0]
    rate, share = total / views, a.impressions / views
    a['expected'] = a.impressions * rate
    a['z'] = (a.clicks - a.expected) ** 2 / (a.expected * (1 - rate))
    a['one'], a['more'] = 1 - share, (1 - share) * a.expected
    s = a.groupby('g')[['z', 'one', 'more']].sum()
    X, w = s[['one', 'more']].to_numpy(), 1 / s.one.to_numpy()
    base, growth = np.linalg.solve((X * w[:, None]).T @ X, (X * w[:, None]).T @ s.z.to_numpy())
    return base, growth, len(s), len(a), s.z.sum() / s.one.sum()


def pairs(g, base, growth, smallest, seed):
    """One random pair of headlines per block: the difference of their (log) click rates and how much luck there is in it."""
    k = g.groupby('block')
    g = g.assign(expected=g.impressions * k.clicks.transform('sum') / k.impressions.transform('sum'))
    g = g[g.groupby('block').expected.transform('min') >= smallest]
    s = g.sample(frac=1, random_state=seed).groupby('block').head(2)
    s = s.assign(i=s.groupby('block').cumcount(), x=np.log(np.maximum(s.clicks, .5) / s.impressions), v=base / s.expected + growth)
    p = s.pivot(index='block', columns='i', values=['x', 'v'])
    return (p['x'][1] - p['x'][0]).to_numpy(), (p['v'][0] + p['v'][1]).to_numpy()


def spread(difference, variance):
    """Student t for the true differences, which allows a very large change every now and then."""
    def minus_log_likelihood(theta):
        scale, df = np.exp(theta[0]), 1 + np.exp(theta[1])
        z = (difference[:, None] - np.sqrt(variance)[:, None] * NODES[None]) / scale
        return -np.log(np.maximum((stats.t.pdf(z, df) / scale) @ WEIGHTS, 1e-300)).sum()
    r = optimize.minimize(minus_log_likelihood, [np.log(.3), np.log(4)], method='Nelder-Mead', options=dict(xatol=1e-4, fatol=1e-3))
    return np.exp(r.x[0]), 1 + np.exp(r.x[1])


if __name__ == '__main__':
    base, growth, groups, rows, ratio = luck(load())
    print(f'Identical headlines: {groups:,} groups, {rows:,} showings. Their clicks vary {ratio:.2f} times what pure chance would give')
    print(f'variance = {base:.3f} * expected + {growth:.5f} * expected^2')
    g = pd.read_pickle(WORK / 'headlines.pkl')
    fits = np.array([spread(*pairs(g, base, growth, 10, seed)) for seed in range(5)])
    scale, df = fits.mean(0)
    n = len(pairs(g, base, growth, 10, 0)[0])
    at = lambda q: float(np.exp(stats.t.ppf(q, df) * scale))
    over = lambda x: float(stats.t.sf(np.log(x) / scale, df))
    out = dict(luck_base=base, luck_growth=growth, identical_groups=groups, identical_rows=rows, luck_ratio=ratio, pairs=n, scale=scale, df=df,
               middle_half=[at(.25), at(.75)], eight_in_ten=[at(.1), at(.9)], over_1_5=over(1.5), over_2=over(2), over_3_5=over(3.5))
    d, _ = pairs(g, base, growth, 50, 0)
    out['raw_over_3_5'] = [int((np.abs(d) >= np.log(3.5)).sum()), len(d)]
    print(json.dumps(out, indent=1))
    print('each fit:', fits.round(3).tolist())
    (WORK.parent / 'results' / 'rewrites.json').write_text(json.dumps({k: (round(v, 5) if isinstance(v, float) else v) for k, v in out.items()}, indent=1) + '\n')
