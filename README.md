# TAVE — Tokenized Asset Valuation Engine

Replication code and open-source valuation tool for the paper:

> **Tokenization and the Cost of Capital: A Five-Channel Valuation Framework with Event-Study and Practitioner Evidence**
> Felix D. Langer — Independent Researcher; Doctoral Candidate (DBA), GlobalNxt University
> ORCID: [0009-0000-3205-8088](https://orcid.org/0009-0000-3205-8088)
> SSRN: [abstract 7463278](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7463278) · Live tool: [felixdlanger.github.io/tave-event-study](https://felixdlanger.github.io/tave-event-study/)

---

## What this is

Enterprise asset tokenization is moving from pilot to production, but valuation
practice has no line item for the economic changes it produces. **TAVE** maps
tokenization onto the weighted average cost of capital through five named
channels, each anchored in established asset-pricing theory. The paper adds a
practitioner survey and an event study of tokenization announcements; the event
study is under review.

```
WACC_TAVE = WACC_base
            − Δ-ILP − Δ-IAP − Δ-Kd × (D/V)      ← benefit channels
            + SC_spread + Reg_spread             ← risk channels
```

![TAVE framework](tave-event-study-upload/TAVE_Framework.png)

## Event study under review (December 2026)

**Please do not use the event-study results of the paper for now.** A check of the
sample showed that the SEC search had attached filings to companies that did not make
them. The sample has to be rebuilt before these results can be judged:

- the average announcement return (−0.260%)
- the change in price impact, the liquidity result (−2.70%)
- the tests by jurisdiction, asset class and provenance
- the audit count (0 of 1,169 events)

**Not affected:** the five channels and their theory, the literature ranges, the
practitioner survey (N = 12) and the calculation in the valuation tool, which uses
literature values and assumptions only.

Corrected in the code:

- The SEC search is limited to the company's own filings, and each result is checked again.
- A news item counts only if its headline names the company.
- A sample collected before the correction is recognized and collected again.
- The tests allow for events that share market days, overlapping windows and comparison
  firms. Treating all events as independent makes *p*-values too small; how much is shown
  in [`inference_simulation.py`](tave-event-study-upload/inference_simulation.py).

**The new event study** is built from scratch in one notebook:
[Open TAVE event study · v2.6 in Colab](https://colab.research.google.com/github/FelixDLanger/tave-event-study/blob/main/TAVE_event_study_v2.ipynb).
It collects the announcements again, locks hypotheses, tests and exclusions before the
first return is calculated, reads every announcement in full for audits and code reviews,
and compares announcements before and after each country's law on tokenized securities.
It has no results yet.

## Repository contents

The modules, figures and disclaimer are in `tave-event-study-upload/`; the notebook,
the tool and the citation file are in the root folder.


| File | Purpose |
|---|---|
| `TAVE_event_study_v2.ipynb` | The new event study (v2.6): collects the candidates together with the company news around each event, locks the design, runs the checks and tests, looks for audits and code reviews in the announcements, compares announcements before and after the laws on tokenized securities |
| `tave_code1_collection.py` | Event collection from primary disclosure systems (SEC EDGAR, SGXNet, SIX, XETRA, LSE), classification, de-duplication, canary verification, sample extension |
| `tave_code2_analysis.py` | Event study, significance tests, cross-sectional regressions, wild cluster bootstrap, matched-control DiD with randomization test, placebo battery, exports |
| `inference_simulation.py` | How often the two headline tests report an effect when there is none |
| `build_notebooks.py` | Deterministic builder that regenerates the Colab notebooks from the two source modules |
| `TAVE Full Pipeline.ipynb` | The Colab notebook: both modules and the run cells |
| `index.html` | The TAVE valuation tool — single-file, no build step, evidence-labeled parameters |
| `TAVE_Framework.png` | Framework diagram with the current evidence status |
| `TAVE_Framework_Figure1.png` / `.svg` | Figure 1 as printed in the paper; its evidence column is out of date |
| `CITATION.cff` | Machine-readable citation metadata |
| `DISCLAIMER.md` | Scope, limitations, and what the model is **not** |

## Reproducing the results

**Requirements.** Python 3.10+, `pandas`, `numpy`, `statsmodels`, `scipy`,
`yfinance`, `openpyxl`, `matplotlib`, `requests`, `beautifulsoup4`.
Designed to run in Google Colab; no local setup required.

**Credentials.** Two values are read from the environment and are **never**
stored in this repository:

| Variable | Required | Purpose |
|---|---|---|
| `SEC_EMAIL` | Yes | Identifying email for SEC EDGAR fair-access headers |
| `SIMFIN_API_KEY` | Optional | Fundamentals; `yfinance` covers the default path |

**Run.**

Open `TAVE Full Pipeline.ipynb` in Google Colab and choose Run all. `build_notebooks.py`
regenerates the notebook from the two source modules.

The pipeline is **cache-first**: a healthy master file is analyzed directly
with no re-scrape, so reruns are deterministic. A master file from before December
2026 is not healthy: it is collected again. Set `prefer_cache=False` only to
deliberately refresh source data. The master database is *not* committed —
it regenerates from public sources.

**Verification built in.** Every run performs a self-test of all defined
functions, canary-firm checks per market (known anchor events must be
present), a check that no SEC filing is listed under two companies, index-health
validation, and a read-back integrity check before analysis.

## The valuation tool

`index.html` runs in any browser with no server or build step.
Its design principle is that **evidence status travels with every parameter**:

- **Literature** — magnitude taken from published work, not measured here (liquidity, information, collateral)
- **Directional** — sign from theory, magnitude assumed (smart-contract and regulatory risk)

No channel carries a value measured in the event study while that study is under review.

The tool deliberately produces a **decomposition, not a point estimate**,
because the evidence does not support one.

## Data sources

Event data derives entirely from public regulatory disclosure channels. Survey
data is anonymous and aggregated; the complete item-level response matrix
(12 × 24) is published in Appendix F of the paper. No personal identifiers were
collected or retained, and no proprietary or non-public data is included here.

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
