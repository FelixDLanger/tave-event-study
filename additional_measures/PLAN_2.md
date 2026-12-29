# Additional exploratory measures, part 2: everything else the saved data can answer

Written on December 27, 2026, after the main results and part 1 (PLAN.md) were known and before any number below was calculated.

**Status.** Exploratory. Every result is reported. Same sample as the study (340 firm-events), same matched firms, same randomization (calendar months as blocks, whole price history, the firm's results days avoided, 2,000 draws), 95% intervals. Groups with fewer than eight firm-events are named, not tested.

**Correction for the number of tests.** Benjamini-Hochberg at 10% over all exploratory tests together: the locked exploratory list (windows, groups, slopes, laws), part 1 and part 2. A result that does not survive it is reported as "stands out alone, expected by chance".

## A. Do investors notice the announcement?
1. Trading: mean log money traded on days 0 and +1, minus its mean over days -60 to -11, minus the same for the three matched firms.
2. Price swings: the same with the log of the daily range, ln(high / low).
3. Instrument check for both, no test: the same firms' results days, which have to be clearly above zero.

## B. Who reacts? Abnormal return over days -1 to +1, and change in price impact
1. Role: issuer, operator, partner (group means).
2. Sector: banks; exchanges, brokers and asset managers; payments; all others (group means).
3. First announcement of a firm in the list against its later ones (difference).
4. 2019 to 2022 against 2023 to 2026 (difference).
5. Announcements of several listed firms together against announcements of one (difference).
6. Public blockchain against private ledger (difference). Read by fixed words from headline and saved text. Public: Ethereum, Polygon, Solana, Stellar, Avalanche, Algorand, Tezos, XRP Ledger, BNB Chain, Base, Arbitrum, Optimism, Hedera, Aptos, "public blockchain", "public chain". Private: Canton, Corda, Hyperledger, Quorum, Onyx, Kinexys, JPM Coin, HSBC Orion, GS DAP, SWIAT, SIX Digital Exchange, SDX, D7, DLR, Distributed Ledger Repo, HQLAx, Fnality, Partior, ibet, Progmat, "private blockchain", "permissioned". Both kinds or neither: left out.

## C. Do competitors react?
Mean abnormal return over days -1 to +1 of the three matched firms.

## D. Does the share get riskier or cheaper to trade? 60 trading days after against 60 before (days -5 to +5 left out), minus matched firms
1. Volatility: log change in the standard deviation of daily returns.
2. Bid-ask spread estimated from daily close, high and low (Abdi and Ranaldo 2017, two-day version, negative values set to zero): log change. Check, no test: rank correlation with price impact and market value.
3. Over a year: log change in the residual standard deviation of the market model, days +31 to +250 against -250 to -31, first announcement of every firm, matched firms and inference as for beta in part 1.

## E. Do laws bring more programs?
Announcements per country and quarter, first quarter of 2019 to third quarter of 2026, for the 14 countries of the law table. Poisson regression on country effects, quarter effects and the share of the quarter with the law in force. Interval from 2,000 draws in which every law gets a random date between July 2019 and February 2026 (countries that share a law share the date).

## F. What the announcements say and how programs develop (no prices, no tests)
1. Channels named in the announcements with a saved full text, by fixed words: liquidity; information (transparency, traceability, single record); collateral; code risk (audit or review of code, cyber attack, vulnerability, resilience); regulation; and the benefits outside the WACC identity: speed, cost and automation, access and fractions. A random sample of hits is read to see how many mean what they seem to mean.
2. Per year: share of live programs, median stated size, share on public blockchains.
3. From pilot to live: firms whose first coded announcement is a pilot; share with a live program after one, two and three years (Kaplan-Meier, end of observation August 31, 2026).
4. Announcements per firm.
5. Timing: share of announcements within two trading days of the firm's own results against the share of trading days that lie that close to results.

## Reading, fixed now
As in part 1. A group difference that survives the correction is a hypothesis for new data, not a finding of this paper.
