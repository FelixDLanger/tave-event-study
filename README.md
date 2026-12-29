# TAVE – Tokenized Asset Valuation Engine

Replication code and open-source valuation tool for the paper:

> **Tokenization and the Cost of Capital: A Five-Channel Valuation Framework with Event-Study and Practitioner Evidence**
> Felix D. Langer, Independent Researcher
> ORCID: [0009-0000-3205-8088](https://orcid.org/0009-0000-3205-8088)
> SSRN: [abstract 7463278](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7463278) · Live tool: [felixdlanger.github.io/tave-event-study](https://felixdlanger.github.io/tave-event-study/)

---

## What this is

Enterprise asset tokenization is moving from pilot to production, but valuation
practice has no line item for the economic changes it produces. **TAVE** maps
tokenization onto the weighted average cost of capital through five named
channels, each anchored in established asset-pricing theory. The paper adds a
practitioner survey and an event study of tokenization announcements.

```
WACC_TAVE = WACC_base
            − Δ-ILP − Δ-IAP − Δ-Kd × (D/V)      ← benefit channels
            + SC_spread + Reg_spread             ← risk channels
```

![TAVE framework](tave-event-study-upload/TAVE_Framework.png)

## Event study: results (December 2026)

Built from scratch in one notebook:
[Open TAVE event study · v2.6 in Colab](https://colab.research.google.com/github/FelixDLanger/tave-event-study/blob/main/TAVE_event_study_v2.ipynb).
Hypotheses, tests, exclusions and matched firms were locked on December 27, 2026, before the
first return was calculated ([`results/LOCK.json`](results/LOCK.json)).

| Question | Result | 95% interval | p |
|---|---|---|---|
| H1: does the share price react? Mean abnormal return, days -1 to +1 | -0.05% | -0.30% to +0.21% | 0.58 |
| H2: is the share easier to trade? Price impact against matched firms | -1.4% | -5.8% to +2.9% | 0.51 |

- Sample: 340 firm-events from 262 announcements by 91 listed firms, February 2019 to August 2026.
- A mean reaction above 0.26% in either direction can be ruled out at the 5% level.
- No gain follows later: a dip with a gain over the next three months comes after 25.0% of the announcements and
  after 24.0% of random dates.
- 104 exploratory estimates (role, sector, period, country, law, size, promised benefit, trading, information,
  risk, tie to Bitcoin, cost of equity, default risk): none survives a correction for their number.
- What firms promise most often lies outside the five channels: of 233 announcements, 48% promise lower cost
  or automation and 36% more speed. One puts a figure on the cost saved, and none promises cheaper borrowing.
- 2 of 311 announcements disclose an independent review of the code or platform.
- The gain documented so far sits at the asset: in the European Central Bank's study, tokenized bonds
  have 27% narrower bid-ask spreads and yields 0.14 percentage points lower.
- Size alone is enough to explain why nothing shows at the firm: a typical program (USD 66 million) equals
  0.1% of its firm's market value. If a firm tokenized all of its debt at the European advantage, its cost of
  capital would fall by about 0.04 percentage points.
- Firms come back: an estimated 51% make a second announcement within two years.

![Evidence map](results/evidence_map.png)

"No measurable effect" is not "no effect": smaller effects can stay hidden. Open and left to future research:
the effect on operating cost, the cost of debt (it needs bond prices), and the cost of the programs themselves.
Nothing here is investment advice.

### The event study of the first version is withdrawn

The SEC search had ignored the company name. 74 filings by other companies were counted for
6 to 17 firms each and became 1,059 of the 1,169 events; at least 1,013 events were wrong. Please do not
use these results of the first version:

- the average announcement return (-0.260%)
- the change in price impact (-2.70%)
- the tests by jurisdiction, asset class and provenance
- the audit count (0 of 1,169 events)

**Also corrected:** the questions and answers of the practitioner survey (N = 12) are unchanged, but several
figures that the first version calculated from them were wrong: four of the six averages, the profile of the
respondents, and the structural model. `practitioner_survey/` holds the results for every item and the code behind them.

**The valuation tool was corrected in December 2026.** The book value of the asset had no effect on the result; it now
sets the share of the firm that is tokenized. The information channel entered enterprise value at 6% instead of 7%
for each point, so the dollars did not match the percentage. The rows of the cost of capital did not add up. The sizes
of the channels are now labeled as what they are, assumptions, and bonds start at a liquidity score of 3 instead of 7.

**Not affected:** the five channels, their theory, and the sizes assumed for them.

## Repository contents

| File | Purpose |
|---|---|
| `TAVE_event_study_v2.ipynb` | The event study (v2.6): collects the candidates and the company news around each event, locks the design, runs the checks and tests |
| `results/` | Every result as CSV, the lock, the figures, the coded event list with a source for every event, the events left out with the reason, and the announcements read for code reviews |
| `additional_measures/` | Plans and scripts of the exploratory measures added after the main results were known; each plan was written before its numbers were calculated |
| `practitioner_survey/` | The survey in aggregate: how often each answer was given to each of the 24 items, means, and the structural model, with the script that calculates them |
| `index.html` | The TAVE valuation tool: single file, no build step, evidence-labeled parameters |
| `tave-event-study-upload/TAVE_Framework.png` | Framework diagram: blockchain properties, channels, theory, and the current evidence |
| `tave-event-study-upload/TAVE_Framework_Figure1.*` | Figure 1 of the first version; its evidence column is out of date |
| `CITATION.cff` | Machine-readable citation metadata |
| `tave-event-study-upload/DISCLAIMER.md` | Scope, limitations, and what the model is **not** |

Kept for the record, first version: `TAVE Full Pipeline.ipynb`, `tave_code1_collection.py`,
`tave_code2_analysis.py`, `build_notebooks.py` and `inference_simulation.py`. The SEC search in them is
corrected, but the paper no longer uses their results.

## Reproducing the results

Open the notebook in Google Colab and choose Runtime > Run all. No local setup is needed.

1. Part 1 collects the candidates and stops. It saves every download on your Google Drive, so a run
   resumes after a disconnect.
2. The candidates are coded by hand or by a language model. The coded list of the paper is
   `results/events_coded.csv`.
3. Part 2 runs when the coded list is on Drive. It writes the lock before the first return is
   calculated, stops if anything in it changes, and saves everything it read for a recalculation.

The notebook needs one Colab secret, `SEC_USER_AGENT` or `SEC_EMAIL`: the e-mail address the SEC asks for
in automated requests. It is never printed or saved.

Checks that stop the notebook: no source document under two companies unless it is a joint announcement,
known events present, false events of the first version absent, 38 of 40 random events right against their
source, tests that report p < 0.05 in 2 to 8% of samples with random dates, a built-in effect that is found.

The exploratory measures run on the saved data of the notebook:

```
python additional_measures/measures.py <folder TAVE_Research/v2> <output folder>
python additional_measures/explore.py  <folder TAVE_Research/v2> <output folder>
python additional_measures/gains.py    <folder TAVE_Research/v2> <output folder>
python additional_measures/crypto_and_information.py <folder TAVE_Research/v2> <output folder>
```

Run them in this order; the last one adds its estimates and corrects all 104 together. The daily Bitcoin prices it
uses are in `additional_measures/bitcoin_daily.csv`, under a license of their own (see the note next to the file). The script of
the survey needs the single answers, which are not published (see below).

## The valuation tool

`index.html` runs in any browser with no server or build step.
Its design principle is that **evidence status travels with every channel**:

- **Literature** – mechanism with published evidence, size assumed (liquidity, information, collateral)
- **Directional** – sign from theory, magnitude assumed (smart-contract and regulatory risk)

No channel carries a value measured in the event study: at the level of the firm the study measures none.
Table 8 of the paper sets each assumed value against published estimates. For a fully tokenized bond with an
audited contract and the clearest rules, the net effect of the tool equals the advantage in borrowing cost that
the European Central Bank finds (0.14 percentage points) at a liquidity score between 2 and 3, and the one the
Hong Kong Monetary Authority finds (0.78) between 7 and 8. The tool starts bonds at 3.

The tool deliberately produces a **decomposition, not a point estimate**,
because the evidence does not support one.

## Data sources

The announcements come from the bond-market tracker of the International Capital Market Association,
the 2026 monitoring report of the International Organization of Securities Commissions (Appendix B),
Google News and SEC filings; every coded event links to its source. Prices come from Yahoo Finance. Prices
and the full texts of the announcements belong to others and are not included; the notebook loads them again.

The survey is reported in aggregate, as the respondents were told: `practitioner_survey/items.csv` gives the number of answers
from 1 to 7 for each item. The single answers are not included. No names, employers, or contact details were collected, and
no proprietary or non-public data is included here.

## Citation

```bibtex
@article{langer2026tave,
  author = {Langer, Felix D.},
  title  = {Tokenization and the Cost of Capital: A Five-Channel Valuation
            Framework with Event-Study and Practitioner Evidence},
  year   = {2026},
  note   = {SSRN working paper 7463278},
  url    = {https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7463278}
}
```

See `CITATION.cff` for machine-readable metadata.

## License

**AGPL-3.0-or-later.** Network use counts as distribution: if you deploy a
modified version as a service, you must publish your source. For commercial
licensing outside AGPL terms, open an issue titled *Commercial licensing enquiry*.

## Disclaimer

This is academic research software. It is **not** investment, financial,
legal, or tax advice, and it does not forecast prices or returns. See
[`DISCLAIMER.md`](tave-event-study-upload/DISCLAIMER.md) for the full statement, including the known
limitations of the design.
