# What is the wording of a headline worth?

Readers of a news site saw the same story, with the same picture, under different headlines. Only the words changed, so the clicks say what the words are worth. This study reads 14,129 of those comparisons: 52,238 headlines shown 222.7 million times.

![Effect of each trait on the clicks](figures/effects.png)

Telling the reader what to do changes nothing. Neither does tying a preposition to a pronoun ("for you", "with it"). Asking a question costs 9% of the clicks. A number brings 6% more, a pronoun as the object 5% more, and a headline of 40 characters or fewer loses 11%.

## The effect that went away

The traits were chosen on a first slice of the data. There, headlines that tell the reader to do something lost 5% of the clicks, and the margin left zero out. With five times the data, the loss was gone. A third slice, kept aside until the end, agreed.

| Trait | First slice | Main measurement | Repeat |
| --- | ---: | ---: | ---: |
| Call to action | −4.9% | +0.3% | −0.8% |
| Quick reference | +2.1% | −0.4% | +2.0% |
| Question | −9.7% | −9.0% | −10.1% |
| Number | +6.1% | +6.1% | +8.2% |
| Pronoun as the object | +5.1% | +5.2% | +6.7% |
| 40 characters or fewer | −10.0% | −10.6% | −16.5% |
| Comparisons | 2,058 | 9,930 | 2,141 |

The limits of every figure are in [`results/effects.csv`](results/effects.csv).

## How far can a rewrite go?

Some tests showed the same headline and picture more than once. Across those 23,385 showings, the clicks vary 1.8 times as much as pure chance would give. That luck has to be taken away before comparing anything else.

Without it, swapping one headline for another leaves the clicks between a third lower and half as high again, eight times in ten. One swap in ten brings 50% more, one in 33 doubles them, and about one in 200 multiplies them by 3.5.

## In SPSS

[`spss/headers.sav`](spss/headers.sav) has every headline with its labels, and [`spss/headers.sps`](spss/headers.sps) does the whole analysis with the Base module: how the headlines are built, the regression, and margins that know that the headlines of one test move together.

[A check](../../actions/workflows/check.yml) runs that syntax in PSPP, the free program that reads SPSS files, and compares its last table with Python's. They agree to a hundredth of a point. The output is in [`spss/output.txt`](spss/output.txt).

## How it works

| File | What it does |
| --- | --- |
| `study/clean.py` | Downloads the archive and keeps the comparisons where only the headline changes |
| `study/grammar.py` | Reads each headline: is it an order, what is its object, does it tie a preposition to a pronoun |
| `study/model.py` | A weighted regression inside each comparison, and a Poisson model to check it against |
| `study/measure.py` | The three slices, and what the model "finds" when the headlines are shuffled: 5.8% of false alarms, where 5% is expected |
| `study/rewrites.py` | The luck between identical headlines, and what is left when it is taken away |
| `study/chance.py` | Is a low click rate a gap or just luck? An example with a page at position 5 on Google |
| `study/to_spss.py` | Writes the SPSS file |

## What it can't say

- These were readers of Upworthy between 2013 and 2015, not people searching on Google. The direction of an effect travels better than its size.
- The grammar is read by a program. Of 60 headlines it took for orders, 55 were.
- Longer headlines did better here, up to 100 characters. A search result shows about 60.

## Run it

```bash
pip install -r requirements.txt
python study/clean.py        # downloads 95 MB
python study/grammar.py
python study/measure.py
python study/rewrites.py
python study/chance.py
python study/to_spss.py
```

## Data

Matias, J., Munger, K., Le Quere, M.A. and Ebersole, C. (2021). [The Upworthy Research Archive, a time series of 32,487 experiments in U.S. media](https://doi.org/10.1038/s41597-021-00934-7). *Nature Scientific Data*. License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

`spss/headers.sav` is adapted from it: repeated headlines are added up and the labels are mine. Tests from 25 June 2013 to 10 January 2014 are left out because [readers may not have been split at random](https://upworthy.natematias.com/2024-06-upworthy-archive-update.html).
