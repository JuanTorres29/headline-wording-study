* Encoding: UTF-8.
* ------------------------------------------------------------------------------.
* What is the wording of a header worth, in clicks?
* Each row of headers.sav is one header. Rows with the same BLOCK are headers of the
* same story with the same picture, shown to different readers at the same time.
* Needs only the Base module. Run it from the folder where headers.sav is.
* ------------------------------------------------------------------------------.

SET WORKSPACE=200000.
GET FILE='headers.sav'.

* 1. HOW THE HEADERS ARE BUILT.

FREQUENCIES VARIABLES=type question number pronobj.
CROSSTABS /TABLES=type BY question /CELLS=COUNT ROW.
MEANS TABLES=chars BY type /CELLS=MEAN COUNT STDDEV.

* 2. EACH HEADER AGAINST THE OTHERS IN ITS OWN BLOCK.
* 1 = the part used to choose the traits, 2 = the main measurement, 3 = the repeat.

SELECT IF (slice = 2).
AGGREGATE OUTFILE=* MODE=ADDVARIABLES
  /BREAK=block
  /bclicks=SUM(clicks)
  /bviews=SUM(views).

* Clicks the header would have if every header of its block worked the same.
COMPUTE expected = views * bclicks / bviews.
COMPUTE root = SQRT(expected).
COMPUTE y = (clicks - expected) / root.
VARIABLE LABELS y 'Clicks above or below the block'.

* Every trait against its own average in the block.
DO REPEAT v = action quickref pronobj question number len40 len80 len100 lenmax
         /w = w1 w2 w3 w4 w5 w6 w7 w8 w9.
  COMPUTE w = expected * v / bclicks.
END REPEAT.
AGGREGATE OUTFILE=* MODE=ADDVARIABLES
  /BREAK=block
  /m1=SUM(w1) /m2=SUM(w2) /m3=SUM(w3) /m4=SUM(w4) /m5=SUM(w5)
  /m6=SUM(w6) /m7=SUM(w7) /m8=SUM(w8) /m9=SUM(w9).
DO REPEAT v = action quickref pronobj question number len40 len80 len100 lenmax
         /m = m1 m2 m3 m4 m5 m6 m7 m8 m9
         /x = x1 x2 x3 x4 x5 x6 x7 x8 x9.
  COMPUTE x = root * (v - m).
END REPEAT.
VARIABLE LABELS
  x1 'Call to action' /x2 'Quick reference' /x3 'Pronoun as the object'
  /x4 'Question' /x5 'Number' /x6 '40 characters or fewer'
  /x7 '61 to 80 characters' /x8 '81 to 100 characters' /x9 'More than 100 characters'.
EXECUTE.

* 3. THE MULTIVARIATE REGRESSION.
* B is the change in the click rate: 0.05 = 5 % more clicks.

REGRESSION
  /STATISTICS=COEFF R ANOVA
  /ORIGIN
  /DEPENDENT=y
  /METHOD=ENTER x1 x2 x3 x4 x5 x6 x7 x8 x9.

* 4. THE SAME EFFECTS WITH HONEST MARGINS.
* Headers of one test rise and fall together, and the table above does not know it:
* its margins are too narrow. These ones add the errors up by test first.

MATRIX.
GET x /FILE=* /VARIABLES=x1 x2 x3 x4 x5 x6 x7 x8 x9.
GET y /FILE=* /VARIABLES=y.
GET id /FILE=* /VARIABLES=test.
COMPUTE h = INV(T(x) * x).
COMPUTE b = h * T(x) * y.
COMPUTE r = y - x * b.
COMPUTE scores = {id, x &* (r * MAKE(1, 9, 1))}.
SAVE scores /OUTFILE='scores.sav'
  /VARIABLES=test s1 s2 s3 s4 s5 s6 s7 s8 s9.
COMPUTE model = {b, h}.
SAVE model /OUTFILE='model.sav' /VARIABLES=b h1 h2 h3 h4 h5 h6 h7 h8 h9.
END MATRIX.

GET FILE='scores.sav'.
AGGREGATE OUTFILE=*
  /BREAK=test
  /t1=SUM(s1) /t2=SUM(s2) /t3=SUM(s3) /t4=SUM(s4) /t5=SUM(s5)
  /t6=SUM(s6) /t7=SUM(s7) /t8=SUM(s8) /t9=SUM(s9).

MATRIX.
GET total /FILE=* /VARIABLES=t1 t2 t3 t4 t5 t6 t7 t8 t9.
GET b /FILE='model.sav' /VARIABLES=b.
GET h /FILE='model.sav' /VARIABLES=h1 h2 h3 h4 h5 h6 h7 h8 h9.
COMPUTE n = NROW(total).
COMPUTE se = SQRT(DIAG(h * T(total) * total * h) * n / (n - 1)).
COMPUTE out = 100 * {b, b - 1.96 * se, b + 1.96 * se}.
PRINT out /FORMAT="F8.2"
  /TITLE='Change in the click rate, in percent, with 95 % limits'
  /RLABELS='Action', 'QuickRef', 'PronObj', 'Question', 'Number', 'To 40', '61 to 80', '81 - 100', 'Over 100'
  /CLABELS='Effect', 'From', 'To'.
END MATRIX.
