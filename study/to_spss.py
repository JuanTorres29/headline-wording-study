"""Writes spss/headers.sav, the file that spss/headers.sps reads."""
import numpy as np
import pyreadstat

from clean import WORK
from measure import TRAITS, data

YES_NO = {0: 'No', 1: 'Yes'}
LABELS = {
    'slice': 'Part of the archive', 'test': 'Test', 'block': 'Comparison (same test, same picture)', 'header': 'Header', 'views': 'Times shown',
    'clicks': 'Clicks', 'type': 'Type of header', 'chars': 'Characters',
    'action': 'Call to action: tells the reader to do something', 'quickref': 'Quick reference: ties a preposition to a pronoun',
    'pronobj': 'Pronoun as the direct object', 'question': 'Asks a question', 'number': 'Has a number', 'len40': '40 characters or fewer',
    'len80': '61 to 80 characters', 'len100': '81 to 100 characters', 'lenmax': 'More than 100 characters',
}
VALUES = {'slice': {1: 'Explore', 2: 'Confirm', 3: 'Repeat'}, 'type': {1: 'Informational', 2: 'Call to action', 3: 'Quick reference'},
          **{t: YES_NO for t in TRAITS}}

if __name__ == '__main__':
    d = data().rename(columns={'headline': 'header', 'impressions': 'views', 'characters': 'chars'})
    d['slice'] = d.slice.map({'explore': 1, 'confirm': 2, 'repeat': 3})
    d['test'] = np.unique(d.test, return_inverse=True)[1] + 1
    d['type'] = np.where(d.action == 1, 2, np.where(d.quickref == 1, 3, 1))
    d = d[list(LABELS)].astype({c: 'float64' for c in LABELS if c != 'header'})
    path = WORK.parent / 'spss' / 'headers.sav'
    pyreadstat.write_sav(d, str(path), column_labels=LABELS, variable_value_labels=VALUES, row_compress=True,
                         variable_format={c: ('A' + str(int(d.header.str.len().max())) if c == 'header' else 'F8.0') for c in LABELS},
                         file_label='Upworthy Research Archive (CC BY 4.0): headers of the same story, clicks and wording')
    print(f'{len(d):,} headers, {path.stat().st_size / 1e6:.1f} MB')
