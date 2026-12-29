# Additional exploratory measures, part 4: plan

Written December 28, 2026, before any of the numbers below was calculated. The results of the locked tests and of parts 1 to 3 are known.
Everything here is exploratory. All results are reported.

Reason: a last look at what the saved data can still answer. Four questions are open: does a gain follow later, does information asymmetry
change (channel 2, so far "not testable"), does tokenization tie the share to the crypto market, and how much could the cost of capital fall at most.

New data: daily prices of Bitcoin in US dollars at 00:00 UTC, January 2012 to December 2026 (Bitstamp, from the public repository
ff137/bitstamp-btcusd-minute-data). Everything else is in the saved study data.

## A. First a dip, then a premium?

The withdrawn study had found a small negative announcement return, which invited the reading that the share dips first and gains later.
Abnormal returns from the market model of the study.

1. Early: mean abnormal return, days 0 to +5.
2. Late: mean abnormal return, days +6 to +60.
3. Share of firm-events with a negative early and a positive late return, against random dates (randomization by calendar months, 2,000 draws).
4. Mean late return of the firm-events with a negative early return, against random dates with a negative early return.
5. Before: mean abnormal return, days -30 to -2. Do firms announce after a weak or a strong run of their share?

## B. Information asymmetry (channel 2), seen through the share

First coded announcement of every company, as for the cost of equity in part 1.

1. Information-based trading after Llorente, Michaely, Saar and Wang (2002): coefficient C2 in r(t+1) = C0 + C1 r(t) + C2 V(t) r(t),
   V = log of the money traded less its mean over the 200 days before. A lower C2 means less trading on private information.
   Days +31 to +250 against days -250 to -31, at least 120 days, minus the mean of three matched firms, yearly design of part 1.
2. Surprise on results days: log ratio of the mean absolute two-day return less the home index on the company's results days to the mean on all other
   days. Days +2 to +250 against days -250 to -2, at least two results days on each side. The calendar of results days covers only
   the companies of the event list, so the comparison is with random dates of the same companies and not with matched firms.
   Less surprise after the announcement would mean a better informed market.

## C. Does the share become a crypto share?

1. Bitcoin beta: regression of the daily return on the home index and on Bitcoin's return of the same and the previous day; the sum of the two
   Bitcoin coefficients. Days +31 to +250 against days -250 to -31, at least 120 days, minus matched firms, first announcements, yearly design.
   A rise would add a risk to the cost of equity.
2. Abnormal return, days -1 to +1: announcements after a rise of Bitcoin over the 60 days before, less those after a fall.
3. The same for the change in price impact.
4. Number of announcements per month on Bitcoin's return over the three months before (January 2019 to August 2026): Poisson regression with a linear
   and a squared trend, against circular shifts of the Bitcoin series by at least six months. Do firms announce when crypto prices rise?

## D. How much could the cost of capital fall at most? (arithmetic, no test)

If not one bond but all debt of a firm were tokenized at the published yield advantage (0.14 and 0.78 points): fall in the WACC = advantage x share of
debt x (1 - tax), for shares of debt of 20%, 35.5% (preset of the valuation tool) and 60%, tax 25%. Value: perpetuity without growth at a WACC of 9.2%.

## E. Do programs repeat and grow? (counts, no test)

Section 5.2 of the paper calls a small first program an option on later scale. Is the option used?
Share of firms with a second announcement within one, two and three years (Kaplan-Meier, observed until August 31, 2026). Firms with at least two
stated sizes: last against first size, median ratio and number of firms with a larger last size.

## F. How many announcements claim a first? (count, no test)

Number of the 233 texts in which the headline or a sentence that names the technology claims a first ("first tokenized bond", "world's first",
"first of its kind"), by fixed words; 20 random hits are read to check the words.

## Correction for the number of estimates

The five measures of A, two of B and four of C join the 93 earlier estimates. Benjamini-Hochberg at 10% is applied to all 104.

## Added after the calculation (December 28, 2026)

- **Firsts.** The fixed words of part F hit 107 of the 233 texts. Of 24 random hits read, 14 claim a first for the announced program; the
  others speak of an earlier program, another product, or a menu of the page. The words are too loose for a count, so it is not used in the paper.
- **Surprise on results days.** The planned comparison with matched firms was not possible, as stated in the plan; it is a comparison with random dates of the same firms.
