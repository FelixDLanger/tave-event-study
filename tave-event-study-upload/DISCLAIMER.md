# Disclaimer

## Not financial, investment, legal, or tax advice

This repository contains **academic research software**. Nothing in this
repository, the accompanying paper, or the valuation tool constitutes
investment, financial, legal, accounting, or tax advice, an offer or
solicitation to buy or sell any security or digital asset, or a
recommendation regarding any tokenization program.

The author is not a registered investment adviser, broker-dealer, or
financial analyst in any jurisdiction, and is not acting in any such
capacity. Users must perform their own due diligence and obtain advice
from appropriately licensed professionals before making any decision.

## What the model is, and is not

The Tokenized Asset Valuation Engine (TAVE) is a **decomposition framework**,
not a predictive model. It does not forecast asset prices, token prices, or
returns. Its output is a structured estimate of how tokenization may affect
components of a firm's weighted average cost of capital under **user-supplied
assumptions**, and it is only as reliable as those assumptions.

Channels carry **different evidentiary weight**, and the tool labels each one:

- **Literature** - a mechanism with published evidence.
- **Directional** - a sign from theory.

The size of every channel is an assumption. Table 8 of the paper sets each one
against published estimates.

No channel carries a value measured in the event study: at the level of the firm
the study measures none (see README).

An assumption must never be read as an estimated effect.

## Known limitations

- The event study (version 2.6, December 2026) finds no measurable effect at the
  firm. Mean reactions below about 0.4% can stay hidden. It replaces the study of
  the first version, which is withdrawn (see README).
- It measures announcement-window reactions, not long-horizon program value.
  Firms choose what they announce and when.
- The framework operates on the discount rate; cash-flow effects of
  tokenization are outside its scope.
- The practitioner-perception layer (N = 12) is interpreted qualitatively
  and supports no confirmatory statistical claim.

## Data

The announcements come from public lists (International Capital Market Association,
International Organization of Securities Commissions), regulatory filings, company
announcements, and news. Share prices come from Yahoo Finance and are not included. The daily Bitcoin
prices in `additional_measures/` carry a license of their own (see the note next to the file).
The survey is reported in aggregate only; no names, employers, or contact details were
collected. No proprietary or non-public data is included in this repository.

## Warranty

This software is provided "as is", without warranty of any kind, express or
implied, in accordance with the AGPL-3.0 license. The author accepts no
liability for any loss arising from use of this software or its output.
