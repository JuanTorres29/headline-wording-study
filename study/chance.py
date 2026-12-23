"""Is a low click rate a real gap or just luck? Monte Carlo with the luck measured between identical headlines (rewrites.py).

The example is a page at position 5 on Google. The normal rate, 2.22 %, is the UK average for informational searches in
November 2026 (Advanced Web Ranking). The other one, 7 %, is the figure many guides still give.
"""
import json

import numpy as np
from scipy import stats

from clean import WORK

DRAWS = 400_000
RESULTS = WORK.parent / 'results'
R = json.loads((RESULTS / 'rewrites.json').read_text())


def clicks(rate, views, rng, draws=DRAWS):
    """Clicks of a page whose normal rate is `rate`, with variance = base * expected + growth * expected^2."""
    expected = rate * views
    g = R['luck_growth']
    level = expected * rng.gamma(1 / g, g, draws)
    return rng.negative_binomial(level / (R['luck_base'] - 1), 1 / R['luck_base'])


def at_or_below(rate, seen, views, rng):
    return float((clicks(rate, views, rng) <= seen * views + 1e-9).mean())


def band(rate, views, rng):
    low, high = np.quantile(clicks(rate, views, rng), [.025, .975])
    return low / views, high / views


def views_needed(rate, seen, rng):
    """Views before `seen` falls outside what luck alone gives (2.5 % of the time or less) when the normal rate is `rate`."""
    for views in range(50, 20_001, 50):
        if at_or_below(rate, seen, views, rng) <= .025:
            return views


if __name__ == '__main__':
    rng, out = np.random.default_rng(11), {}
    for rate, seen in ((.07, .02), (.0222, .01), (.0222, .0111)):
        out[f'{seen:.2%} against {rate:.2%}'] = dict(
            by_luck={n: round(at_or_below(rate, seen, n, rng), 4) for n in (50, 100, 150, 200, 300, 500, 1000, 2000)},
            views_needed=views_needed(rate, seen, rng))
    out['no clicks at 2.22%'] = {n: round(float((clicks(.0222, n, rng) == 0).mean()), 4) for n in (20, 50, 100, 200)}
    out['band 2.22%'] = {n: [round(x, 5) for x in band(.0222, n, rng)] for n in (50, 100, 200, 500, 1000, 2000, 5000, 10000)}
    # A page with 1,000 views a month at 2 %: clicks in the month after a rewrite
    change = np.exp(stats.t.rvs(R['df'], scale=R['scale'], size=DRAWS, random_state=rng))
    true = 1000 * .02 * np.minimum(change, 25)
    g = R['luck_growth']
    seen = rng.negative_binomial(true * rng.gamma(1 / g, g, DRAWS) / (R['luck_base'] - 1), 1 / R['luck_base'])
    out['1,000 views at 2 %, after a rewrite'] = dict(
        true_clicks_8_in_10=np.quantile(true, [.1, .5, .9]).round(1).tolist(), seen_8_in_10=np.quantile(seen, [.1, .5, .9]).tolist(),
        reaches_70=round(float((true >= 70).mean()), 5))
    print(json.dumps(out, indent=1))
    (RESULTS / 'chance.json').write_text(json.dumps(out, indent=1) + '\n')
