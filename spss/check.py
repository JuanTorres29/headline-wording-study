"""Compares the last table of an SPSS or PSPP run with the effects worked out in Python.

python spss/check.py spss/output.txt confirm
"""
import csv
import re
import sys
from pathlib import Path

LABELS = {'action': 'Action', 'quickref': 'QuickRef', 'pronobj': 'PronObj', 'question': 'Question', 'number': 'Number',
          'len40': 'To 40', 'len80': '61 to 80', 'len100': '81 - 100', 'lenmax': 'Over 100'}

text = Path(sys.argv[1]).read_text(encoding='utf-8')
table = text[text.rindex('Change in the click rate'):]
with open(Path(__file__).parents[1] / 'results' / 'effects.csv', encoding='utf-8') as f:
    python = {r['trait']: [100 * float(r[c]) for c in ('effect', 'low', 'high')] for r in csv.DictReader(f) if r['slice'] == sys.argv[2]}

worst = 0
for trait, label in LABELS.items():
    found = re.search(re.escape(label) + r'\W+?' + r'[\s│|]+'.join([r'(-?\d*\.\d+)'] * 3), table)
    assert found, f'{label} is not in the table'
    spss = [float(x) for x in found.groups()]
    gap = max(abs(a - b) for a, b in zip(spss, python[trait]))
    worst = max(worst, gap)
    print(f'{label:9s} SPSS syntax {spss}   Python {[round(x, 2) for x in python[trait]]}')
print(f'Largest difference: {worst:.3f} points')
sys.exit(worst > .011)
