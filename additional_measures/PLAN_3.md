# Additional exploratory measures, part 3: plan

Written December 28, 2026, before any of the numbers below was calculated or any sentence was coded. The results of
the locked tests and of parts 1 and 2 are known; known from part 2 is that 53% of 233 saved texts name lower cost,
efficiency or automation and 39% name speed. Everything here is exploratory. All results are reported.

Reason: the benefit that firms promise most often is operational, and the five channels do not cover it. Two questions
of the paper are open: the cost of debt, and whether a program earns its cost.

## A. What stands behind the promise of lower cost or more speed

Texts: the 233 announcements with a saved full text. Read: every sentence that names the technology and one of the words
of the groups "cost and automation" or "speed" of part 2, with the sentence before and after it.

Coded by reading, per announcement:

- **gain**: `cost` (lower cost, higher efficiency, automation, less manual work), `speed` (faster issuance, settlement or
  transfer, service around the clock). Only if the text says so about the announced program or its technology, not about
  another product, a menu or a company description.
- **capability** named as the source of the gain in the same passage, all that apply:
  `programmability` (smart contracts, programmed or self-executing steps), `shared record` (one common, unchangeable or
  synchronized record, less reconciliation), `settlement on one ledger` (delivery against payment in one step, atomic,
  instant or same-day settlement), `fewer intermediaries` (direct issuance, no paper, no depository or paying agent),
  `around the clock` (service at any hour), `none` (only "blockchain", "tokenization" or "digital").
- **figure**: does the passage give a number for the gain (money, percent, time)? Which?
- **status**: `achieved` (the text reports the gain for the announced transaction) or `expected`.

Reported: number and share of announcements by gain, capability, figure and status. A count by fixed words for the same
capabilities serves as a cross-check.

## B. Does the share react when the firm promises it?

Differences between groups of announcements with a saved text, for the abnormal return (days -1 to +1) and the change in
price impact against matched firms, with the randomization by calendar months of the study (2,000 draws):

1. promise lower cost against no such promise
2. promise more speed against no such promise
3. gain with a figure against gain without a figure

A comparison needs at least 8 firm-events on each side.

## C. Cost of debt, seen through the share

There are no bond prices in the data. What the share can show is default risk, one part of the cost of debt.
Measure: the "naive" distance to default of Bharath and Shumway (2008), one year, without drift:

DD = (ln((E + F) / F) - s² / 2) / s, with s = E / (E + F) * v + F / (E + F) * (0.05 + 0.25 * v),

v = annualized standard deviation of daily returns, E = market value, F = debt. Before: days -65 to -6; after: days +6
to +65. E after against E before from the mean log adjusted close in the two windows. Debt is not in the data and is set by assumption, the
same for a firm and its matched firms: F = 5 times the market value before for banks and capital-markets firms, 0.5 times
for all others. Second version: F = 1 times for all.
Change after against before, minus the mean of the matched firms, same randomization. Positive means safer.

## D. What a program may cost

Arithmetic, no test. For each announcement of a bond (asset class bond) with a stated size: the extra cost of issuing at which the
tokenized bond is no longer cheaper = size x (yield advantage x 3.54 years + fee advantage). Two cases: Born et al. (2026), 0.14 points and
no fee advantage; Leung et al. (2023), 0.78 points and 0.22 points. Compared with the issue expenses at which two public grant schemes
for digital bonds reach their cap (Hong Kong: 50% up to HK$2.5 million; Singapore: 30% up to S$250,000 and S$450,000). These expenses
include costs that a conventional bond has as well, so they are an upper mark for the extra cost.
Reported: the break-even cost at the median size, the size needed to cover the expenses of the schemes, and the share of
announced bonds above that size.

## Correction for the number of estimates

The six comparisons of B and the two versions of C join the 85 earlier estimates. Benjamini-Hochberg at 10% is applied to all 93.

## Added after the calculation (December 28, 2026)

Two counts were not planned and are reported as additions. Neither is a test.

- **Cost of a ledger node.** The research paper of Project Samara (Bank of Canada, Staff Analytical Paper 2026-8, March 2026,
  p. 36), a program of this sample, was found after the numbers of part D had been calculated. It puts the set-up of one node at about
  CAD 65,000 and its operation at CAD 15,000 a month. The size of tokenized bonds that pays for one node is calculated
  from it with the two yield advantages of part D.
- **Cheaper funding.** Number of the 233 texts that promise a lower interest rate, yield, or cost of capital: search by fixed
  words, every hit read.
