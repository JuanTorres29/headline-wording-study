"""Downloads the Upworthy Research Archive and keeps the comparisons where only the headline changes.

Output: work/headlines.pkl, one row per headline inside a "block" (the same test and the same picture).
"""
import html
import re
import urllib.request
from pathlib import Path

import pandas as pd

WORK = Path(__file__).resolve().parents[1] / 'work'
SLICES = {'explore': '3vqmp', 'confirm': 'vy8mj', 'repeat': 'ynf3k'}  # the authors' own three-way split, on osf.io
# The authors ask not to use the tests from these dates: readers may not have been split at random.
# https://upworthy.natematias.com/2024-06-upworthy-archive-update.html
BAD_DATES = ('2013-06-25', '2014-01-10 23:59:59')


def load():
    """Every test of the archive that can be used, one row per version shown."""
    (WORK / 'raw').mkdir(parents=True, exist_ok=True)
    parts = []
    for name, osf in SLICES.items():
        path = WORK / 'raw' / f'{name}.csv'
        if not path.exists():
            urllib.request.urlretrieve(f'https://osf.io/download/{osf}/', path)
        d = pd.read_csv(path, low_memory=False,
                        usecols=['created_at', 'clickability_test_id', 'headline', 'eyecatcher_id', 'impressions', 'clicks'])
        parts.append(d.assign(slice=name))
    d = pd.concat(parts, ignore_index=True).rename(columns={'clickability_test_id': 'test', 'eyecatcher_id': 'picture'})
    when = pd.to_datetime(d.created_at, format='ISO8601')
    bad = d.loc[when.between(*BAD_DATES), 'test'].unique()
    print(f'{d.test.nunique():,} tests in the archive, {len(bad):,} left out for their dates')
    d = d[~d.test.isin(bad)]
    d['headline'] = d.headline.fillna('').map(html.unescape).map(lambda s: re.sub(r'\s+', ' ', s).strip())
    d['picture'] = d.picture.fillna('none')
    return d[(d.headline != '') & (d.impressions > 0)]


def blocks(d):
    """Adds up repeated headlines and keeps the blocks with at least two different ones."""
    g = d.groupby(['slice', 'test', 'picture', 'headline'], as_index=False)[['impressions', 'clicks']].sum()
    g['block'] = g.groupby(['test', 'picture']).ngroup() + 1
    g = g[g.groupby('block').headline.transform('size') >= 2]
    return g[g.groupby('block').clicks.transform('sum') > 0].sort_values('block', kind='stable').reset_index(drop=True)


if __name__ == '__main__':
    g = blocks(load())
    g.to_pickle(WORK / 'headlines.pkl')
    print(f'{g.block.nunique():,} comparisons, {g.headline.nunique():,} headlines, {len(g):,} rows, '
          f'{g.impressions.sum():,} views, {g.clicks.sum():,} clicks')
    print(g.groupby('slice').agg(comparisons=('block', 'nunique'), rows=('headline', 'size'), views=('impressions', 'sum')).to_string())
