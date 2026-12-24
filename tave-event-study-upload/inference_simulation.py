"""
How often do the study's two headline tests report an effect when there is none?

The design is shaped like the study's sample: 35 firms, 17 of them frequent announcers,
about 900 to 1,000 events in five years, at least five trading days between two events of
one firm.

  Liquidity  60 trading days before against 60 days after each event (five days left out on
             either side), minus the same change at firms without an event within 30 days.
  Returns    three-day abnormal returns; similar firms share part of their daily shocks.

Nothing happens at the events, so a reliable test should report p < 0.05 in 5% of samples.
The simulated liquidity changes spread about as widely as the study's (25 to 28% against
24.5%, implied by the reported mean, t-statistic and N).

Run:  python inference_simulation.py [samples]        (default 300, about 25 seconds)
"""
import sys

import numpy as np
from scipy import stats
from scipy.signal import lfilter

DAYS, FIRMS, FREQUENT = 1500, 35, 17
WINDOW, GAP, CONTROL_GAP = 60, 5, 21      # trading days; 21 trading days are 30 calendar days
MONTHS, MONTH = 60, 21


def persistent(rng, rows, memory):
    """Slowly moving series with standard deviation 1."""
    shocks = rng.standard_normal((rows, DAYS + 300)) * np.sqrt(1 - memory ** 2)
    return lfilter([1], [1, -memory], shocks, axis=1)[:, 300:]


def draw_events(rng, clustered):
    """Firm and day of every event; clustered=True bunches a firm's events in some months."""
    firm, day = [], []
    for i in range(FIRMS):
        rate = rng.gamma(1 / 1.5, 1.5, MONTHS) if clustered else np.ones(MONTHS)
        rate *= (58 if i < FREQUENT else 10) / rate.sum()
        last = -99
        for month in range(MONTHS):
            for d in np.sort(rng.integers(0, MONTH, rng.poisson(rate[month]))):
                t = 120 + MONTH * month + d
                if t - last >= 5:
                    firm.append(i), day.append(t)
                    last = t
    return np.array(firm), np.array(day)


def liquidity_changes(rng, firm, day, control_noise):
    """Percentage change in price impact at each event minus the average change of its controls."""
    noise = np.where(np.arange(FIRMS) < FREQUENT, 0.19, 0.19 * control_noise)[:, None]
    level = (noise * persistent(rng, FIRMS, 0.98) + 0.12 * persistent(rng, 1, 0.985)
             + rng.normal(0, 0.3, (FIRMS, DAYS)))
    impact = np.exp(level) * np.abs(rng.standard_normal((FIRMS, DAYS)))
    total = np.hstack([np.zeros((FIRMS, 1)), np.cumsum(impact, axis=1)])
    before = total[:, day - GAP] - total[:, day - GAP - WINDOW]
    after = total[:, day + GAP + WINDOW] - total[:, day + GAP]
    change = 100 * (after / before - 1)                               # firms x events
    control = np.ones((FIRMS, len(day)), dtype=bool)
    for i in range(FIRMS):
        own = day[firm == i]
        if len(own):
            control[i] = np.abs(own[:, None] - day[None, :]).min(axis=0) > CONTROL_GAP
    has = control.any(axis=0)
    reference = np.where(control, change, 0).sum(axis=0)[has] / control.sum(axis=0)[has]
    return change[firm, np.arange(len(day))][has] - reference


def announcement_returns(rng, firm, day):
    """Three-day abnormal returns; frequent announcers share 30% of their daily variance."""
    shared = np.where(np.arange(FIRMS) < FREQUENT, 0.30, 0.05)[:, None]
    daily = np.sqrt(shared) * rng.standard_normal(DAYS) + np.sqrt(1 - shared) * rng.standard_normal((FIRMS, DAYS))
    return daily[firm, day - 1] + daily[firm, day] + daily[firm, day + 1]


def p_independent(x):
    """The study's kind of test: every event counts as an independent observation."""
    return stats.ttest_1samp(x, 0).pvalue


def p_by_month(x, day):
    """The same mean, with events of one month allowed to move together."""
    month = np.unique(day // MONTH, return_inverse=True)[1]
    k = month.max() + 1
    se = np.sqrt((np.bincount(month, x - x.mean()) ** 2).sum() * k / (k - 1)) / len(x)
    return 2 * stats.t.sf(abs(x.mean() / se), k - 1)


def main(samples):
    print(f"{samples} samples per row, no effect in any of them. Share with p < 0.05 (should be 5%):\n")
    print("events      noise of the      returns,       returns,    liquidity,    liquidity,")
    print("            control firms     independent    by month    independent   average change")
    for clustered in (False, True):
        for control_noise in (1.0, 1.3, 1.6):
            rng = np.random.default_rng(100)
            rows = []
            for _ in range(samples):
                firm, day = draw_events(rng, clustered)
                liq = liquidity_changes(rng, firm, day, control_noise)
                ret = announcement_returns(rng, firm, day)
                rows.append((p_independent(ret) < 0.05, p_by_month(ret, day) < 0.05, p_independent(liq) < 0.05, liq.mean()))
            a = np.mean(rows, axis=0)
            print(f"{'clustered' if clustered else 'spread':10s}  x{control_noise:.1f}  {a[0]:22.0%}{a[1]:14.0%}{a[2]:15.0%}{a[3]:15.1f}%")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 300)
