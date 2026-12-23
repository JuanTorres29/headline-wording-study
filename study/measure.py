"""What each trait of a headline is worth, in clicks.

The list of traits was settled on the small "explore" slice. It is measured once on "confirm", five times larger,
and then repeated on the slice the authors of the archive had set aside.
"""
import numpy as np
import pandas as pd

from clean import WORK
from model import poisson, regression

TRAITS = {
    'action': 'Call to action',
    'quickref': 'Quick reference',
    'pronobj': 'Pronoun as the object',
    'question': 'Question',
    'number': 'Number',
    'len40': '40 characters or fewer',
    'len80': '61 to 80 characters',
    'len100': '81 to 100 characters',
    'lenmax': 'More than 100 characters',
}  # against an informational headline of 41 to 60 characters


def data():
    d = pd.read_pickle(WORK / 'headlines.pkl').merge(pd.read_pickle(WORK / 'grammar.pkl'), on='headline', validate='m:1')
    d = d.rename(columns={'quick_reference': 'quickref', 'pronoun_object': 'pronobj'}).sort_values('block', kind='stable')
    n = d.characters
    d['len40'], d['len80'] = (n <= 40).astype(int), n.between(61, 80).astype(int)
    d['len100'], d['lenmax'] = n.between(81, 100).astype(int), (n > 100).astype(int)
    return d.reset_index(drop=True)


def effects(d, model=regression):
    b, se = model(d[list(TRAITS)], d.clicks, d.impressions, d.block, d.test)
    return pd.DataFrame(dict(effect=b, low=b - 1.96 * se, high=b + 1.96 * se), index=list(TRAITS))


def false_alarms(d, times=200, seed=5):
    """Shuffles the headlines inside every block. A sound model should then "find" something 5 % of the time."""
    rng, X, block, hits = np.random.default_rng(seed), d[list(TRAITS)].to_numpy(float), d.block.to_numpy(), []
    for _ in range(times):
        b, se = regression(X[np.lexsort((rng.random(len(d)), block))], d.clicks, d.impressions, block, d.test)
        hits.append(np.abs(b / se) > 1.96)
    return np.mean(hits)


if __name__ == '__main__':
    d, out = data(), []
    for name in ('explore', 'confirm', 'repeat'):
        q = d[d.slice == name]
        t = effects(q)
        log = effects(q, poisson)
        gap = (np.expm1(log.effect) - t.effect).abs().max()
        print(f'\n{name}: {q.block.nunique():,} comparisons, {q.impressions.sum():,} views. '
              f'Largest difference with the Poisson model: {gap * 100:.2f} points')
        print((t * 100).round(1).set_axis(TRAITS.values()).to_string())
        out.append(t.assign(slice=name).rename_axis('trait').reset_index())
    (WORK.parent / 'results').mkdir(exist_ok=True)
    pd.concat(out)[['slice', 'trait', 'effect', 'low', 'high']].round(5).to_csv(WORK.parent / 'results' / 'effects.csv', index=False, lineterminator='\n')
    print(f'\nFalse alarms with shuffled headlines: {false_alarms(d[d.slice == "confirm"]):.1%}')
