# Additional exploratory measures: plan

Written on December 27, 2026, after the main results (H1, H2) were known and before any number below was calculated.

**Question.** What can the saved data say about three things the event study does not show: effects too small for it to see, the payoff and the cost of capital of the companies, and the tokenized assets themselves?

**Status.** Everything here is exploratory. It is outside the lock of December 27, 2026, 15:33 UTC and changes nothing in it. Every measure below is reported, whatever it shows. Intervals only, no p-values.

## 0. Upper limits for H1 and H2
Two one-sided tests at 5%: the margin is the larger absolute end of the 90% interval. H1: main test (plain mean, standard error with the Boehmer-Musumeci-Poulsen and Kolari-Pynnonen correction). H2: randomization of the main test.

## 1. Cost of equity
- Sample: the first coded announcement of every company in the event list, also where it was left out of H1 for other news on the same days. An open takeover offer leaves the company out.
- Measure: beta against the home index over trading days +31 to +250, minus beta over days -250 to -31 (each at least 120 days), minus the mean of the same difference for three matched companies.
- In words: beta change x an assumed equity premium of 5% = change in the cost of equity in percentage points. The premium is an assumption; the result scales with it.

## 2. Share return over the following year
- Same sample.
- Measure: log total return over trading days +2 to +250 minus the log return of the home index, minus the mean of the same quantity for three matched companies.

## For 1 and 2
- Matched companies: same region and sector, closest in market value, no coded announcement and no tokenization headline of their own within 250 weekdays before or after.
- Inference: the randomization of H2 with calendar years instead of months as blocks, because the windows are about a year long, and with shifts of at least 250 weekdays; 2,000 draws; effect = observed mean minus mean at shifted dates; 95% interval from the draws; smallest change found with 80% power at the 5% level.
- Calibration: share of 1,000 samples with random dates in which the 95% interval leaves out the true value (should be 2 to 8%).
- Second version: all events of the main sample instead of the first announcement of each company.

## 3. Reaction per dollar of program
- Sample: events of the main sample with a stated program size and a market value.
- Measure: weighted least squares through the origin of the abnormal return over days -1 to +1 on program size / market value, weights 1 / variance of the event. Unit: dollars of market value per dollar of program. Same randomization as H2 (months as blocks).
- Basler Kantonalbank is left out: only its participation certificates are listed, so Yahoo's market value covers a small part of the bank, and the ratio of 33% is not real. Second version: with it.

## 4. What the asset-level evidence implies (arithmetic, no test)
- Yield difference at issuance of tokenized bonds from the ECB study (Macroprudential Bulletin 33, April 2026) x program size: saving per year in dollars and relative to market value, for the events with a stated size.
- The program size, relative to market value, at which the value of that saving would reach the smallest reaction the study can detect.

## Reading, fixed now
- The interval includes zero: no measurable change. The text names the changes that can be ruled out.
- The interval leaves out zero: a difference in this sample that needs new data to confirm. With several exploratory intervals, one outside zero is expected by chance alone now and then.
