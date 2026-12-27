"""Additional exploratory measures of the TAVE event study, as fixed in PLAN.md: upper limits for H1 and H2, cost of equity and share return
in the year after a company's first announcement, reaction per dollar of program, and what published bond estimates imply for these programs.

Reads the saved study data of the final run (folder TAVE_Research/v2) and the code of the notebook next to this folder. Downloads nothing.
Usage: python additional_measures/measures.py <folder TAVE_Research/v2> <folder for the results> [--check]"""
import json
import math
import os
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
os.environ["TAVE_ROOT"] = str(ROOT)
_cells = json.loads((Path(__file__).resolve().parent.parent / "TAVE_event_study_v2.ipynb").read_text(encoding="utf-8"))["cells"]
for _c in [c for c in _cells if c["cell_type"] == "code"][1:6]:     # shared helpers, collecting, study, simulation, data
    exec(compile("".join(_c["source"]), "TAVE_event_study_v2.ipynb", "exec"), globals())

AFTER, LEAST, RETURN, GAP, PREMIUM, SHIFT = (31, 250), 120, (2, 250), 250, 0.05, (250, 4000)


def load_study():
    """The locked sample of the final run, rebuilt from the saved data and compared with the lock."""
    if not (ROOT / "cache" / "prices").exists():
        for part in sorted(ROOT.glob("study_data_*.zip")):
            with zipfile.ZipFile(part) as z:
                z.extractall(ROOT)
    companies, pool, updates = load_lists(COMPANIES_CSV, POOL_CSV, ROOT)
    report = read_json(ROOT / "coding_report.json", {})
    s = Study(load_events(ROOT / "events_coded.csv", companies), companies, pool, Prices(ROOT), results_calendar(companies, ROOT), _confounders(ROOT / "confounders.csv"),
              read_json(ROOT / "pool_news_days.json", {}), updates, report.get("ticker_names_ok", []))
    s.download()
    s.check_names()
    s.place()
    s.match()
    now, lock = s.fingerprint(""), read_json(ROOT / "LOCK.json")["sha256"]
    wrong = [k for k in now if k != "code" and now[k] != lock[k]]
    if wrong:
        raise SystemExit(f"The sample differs from the lock: {wrong}")
    return s


def beta_after(p):
    """Beta over days +31 to +250 with every trading day taken as day 0; at least 120 days."""
    t = np.arange(p.n)
    a, b = np.minimum(t + AFTER[0], p.n), np.minimum(t + AFTER[1] + 1, p.n)
    good = b - a >= LEAST
    k = np.where(good, b - a, 1).astype(float)
    s = lambda v: v[b] - v[a]
    smm, srm = s(p._mm) - s(p._m) ** 2 / k, s(p._rm) - s(p._m) * s(p._r) / k
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(good & (smm > 0), srm / smm, np.nan)


def beta_change(p):
    return beta_after(p) - p.beta


def year_return(p):
    """Log total return over days +2 to +250 minus the log return of the home index, for every trading day."""
    c = np.concatenate(([0.0], np.cumsum(np.log1p(p.r) - np.log1p(p.m))))
    t = np.arange(p.n)
    inside = t + RETURN[1] < p.n
    a, b = np.where(inside, t + RETURN[0], 0), np.where(inside, t + RETURN[1] + 1, 0)
    return np.where(inside, c[b] - c[a], np.nan)


class Yearly:
    """A quantity measured over a year around an announcement, against three matched companies without news of their own in that time."""

    def __init__(self, study, series):
        self.s, self.series, self.raw = study, series, {}
        placed = dict(zip(study.ev["event_id"], study.ev["gpos"]))
        self.own_days = defaultdict(list)
        for r in study.coded.itertuples():
            g = placed.get(r.event_id, -1)
            self.own_days[study.info[r.key]["group"]].append(g if g >= 0 else int(np.searchsorted(study.grid, np.datetime64(r.pub_date))))
        self.news = {k: np.searchsorted(study.grid, np.array(v, dtype="datetime64[D]")) for k, v in study.pool_days.items() if v}

    def values(self, ticker, exch):
        if ticker not in self.raw:
            p = self.s.panel(ticker, exch) if ticker not in self.s.not_them else None
            self.raw[ticker] = None if p is None else self.series(p)
        return self.raw[ticker]

    def matched(self, r):
        c, s = self.s.info[r.key], self.s
        p = s.panel(c["yahoo"], c["exch"])
        before = p.days[max(r.i0 - DESIGN["h2_gap"] - 1, 0)]
        own, found = s.prices.market_value(c["yahoo"], c["exch"], before, s.fx), []
        if not np.isfinite(own):
            return []
        for _, o in s.all[(s.all["region"] == c["region"]) & (s.all["sector"] == c["sector"]) & (s.all["group"] != c["group"])].iterrows():
            if any(abs(g - r.gpos) <= GAP for g in self.own_days.get(o["group"], [])) or (o["src"] == "pool" and o["key"] in self.news and np.any(np.abs(self.news[o["key"]] - r.gpos) <= GAP)):
                continue
            v = self.values(o["yahoo"], o["exch"])
            if v is None:
                continue
            j = s.panel(o["yahoo"], o["exch"]).at[r.gpos]
            if j >= len(v) or not np.isfinite(v[j]):
                continue
            size = s.prices.market_value(o["yahoo"], o["exch"], before, s.fx)
            if np.isfinite(size) and size > 0:
                found.append((abs(math.log(size / own)), o["yahoo"], o["exch"]))
        found.sort()
        return [x[1:] for x in found[:3]] if len(found) >= 3 else []

    def table(self, events):
        """Events with own value, mean of the matched companies and difference, and the difference on every day of the calendar."""
        rows, grid = [], []
        for r in events.itertuples():
            c = self.s.info[r.key]
            v = self.values(c["yahoo"], c["exch"])
            if v is None or not np.isfinite(v[r.i0]):
                continue
            m = self.matched(r)
            if not m:
                continue
            on = np.vstack([self.s.panel(t, e).on_grid(self.values(t, e)) for t, e in m])
            n = np.isfinite(on).sum(0)
            base = np.where(n > 0, np.nansum(on, 0) / np.maximum(n, 1), np.nan)
            own = self.s.panel(c["yahoo"], c["exch"]).on_grid(v)
            rows.append({"event_id": r.event_id, "key": r.key, "company": c["name"], "day0": r.day0, "i0": r.i0, "gpos": r.gpos, "own": v[r.i0], "matched_mean": base[r.gpos], "value": v[r.i0] - base[r.gpos],
                         "matched": ", ".join(t for t, _e in m), "block": r.day0[:4]})
            grid.append(own - base)
        return pd.DataFrame(rows), np.vstack(grid)


def yearly_result(an, d, grid, seed):
    """Effect with two intervals: the planned one, and one widened until it leaves out the true value in 5% of samples with random dates.
    The second is the one to read, because the planned one is too narrow with eight years as blocks."""
    r = an.shift_test(d, grid, "value", B=DESIGN["draws"], seed=seed, span=SHIFT)
    st, rng, n = ShiftTest(grid, d["gpos"].to_numpy(), d["block"].tolist()), np.random.default_rng([DESIGN["seed"], seed, 7]), 20000
    base, t, out = st.random_base(n, rng), [], []
    seen = st.value(base)
    for a in range(0, n, 500):
        x = st.draw(base[:, a:a + 500], 1000, rng, SHIFT)
        m, se = np.nanmean(x, 1), np.nanstd(x, 1, ddof=1)
        lo, hi = np.nanquantile(x - m[:, None], [0.025, 0.975], axis=1)
        gap = seen[a:a + 500] - m
        t.append(gap / se)
        out.append((gap < lo) | (gap > hi))
    t, out = np.concatenate(t), np.concatenate(out)
    lo, hi = np.nanquantile(t, [0.025, 0.975])
    year = d.groupby("block")["value"].agg(["sum", "size"])
    rest = (d["value"].sum() - year["sum"]) / (len(d) - year["size"]) - r["shifted_mean"]
    one = (d["value"].sum() - d.groupby("key")["value"].sum()) / (len(d) - d.groupby("key").size()) - r["shifted_mean"]
    return r | {"calibrated_p": float((1 + np.sum(np.abs(t) >= abs(r["effect"] / r["se"]))) / (1 + np.isfinite(t).sum())), "planned_low": r["low"], "planned_high": r["high"], "low": r["effect"] - hi * r["se"], "high": r["effect"] - lo * r["se"], "planned_interval_misses": float(np.mean(out)),
                "own": float(d["own"].mean()), "matched": float(d["matched_mean"].mean()), "median": float(d["value"].median()), "detectable": detectable(r["se"], 0.05) * (hi - lo) / 3.92,
                "one_year_left_out": f"{rest.min():+.4f} (without {rest.idxmin()}) to {rest.max():+.4f} (without {rest.idxmax()})",
                "one_company_left_out": f"{one.min():+.4f} (without {one.idxmin()}) to {one.max():+.4f} (without {one.idxmax()})",
                "equal_weight_per_company": float(d.groupby("key")["value"].mean().mean()) - r["shifted_mean"]}


def per_dollar(an, without=()):
    """Dollars of market value per dollar of program: weighted least squares through the origin, weights fixed at the event."""
    d = an.h1
    x = pd.to_numeric(d["size_usd"], errors="coerce") / d["market_value_usd"]
    at = np.flatnonzero((x.notna() & (x > 0) & ~d["key"].isin(without)).to_numpy())
    v, w = x.iloc[at].to_numpy(float), 1 / d["sd"].iloc[at].to_numpy(float) ** 2
    r = an.weighted_test(d, an.car_grid, "car", at, w * v / (w * v * v).sum(), B=DESIGN["draws"], seed=93)
    return r | {"formula_se": float(1 / math.sqrt((w * v * v).sum())), "median_share": float(np.median(v)), "largest_share": float(v.max()), "detectable": detectable(r["se"], 0.05)}


# Tokenized against matched conventional bonds: yield difference at issuance, difference in underwriting fees (points of par), average maturity in years
ECB = {"yield": 0.14, "fee": 0.0, "years": 3.54}      # Born et al. (2026), 23 tokenized bonds, 5% level; fees: no significant difference; maturity of the matched sample
HKMA = {"yield": 0.78, "fee": 0.22, "years": 3.54}    # Leung et al. (2023), 15 matched pairs, 10% level; no average maturity given, so the ECB's is used


def implied(an, smallest):
    """Arithmetic, no test: what the published estimates for the bond itself are worth for the programs of this sample."""
    d = an.h1.assign(size=pd.to_numeric(an.h1["size_usd"], errors="coerce"))
    d = d[d["size"].notna() & d["market_value_usd"].notna() & (d["key"] != "BSKP")]
    rows = []
    for name, x in (("ECB", ECB), ("HKMA", HKMA)):
        whole = (x["yield"] * x["years"] + x["fee"]) / 100                   # value of the saving over the life of the bond, as a share of its size, undiscounted
        rows.append({"source": name, "events": len(d), "median_size_usd": d["size"].median(), "median_size_to_market_value": (d["size"] / d["market_value_usd"]).median(),
                     "saving_per_year_at_median_size_usd": d["size"].median() * x["yield"] / 100, "saving_over_life_share_of_size": whole,
                     "median_saving_to_market_value": (d["size"] / d["market_value_usd"]).median() * whole, "smallest_detectable_reaction": smallest,
                     "size_to_market_value_needed": smallest / whole, "size_needed_if_rolled_over_for_ever_at_5pct": smallest / (x["yield"] / 100 / 0.05)})
    return pd.DataFrame(rows)


def main():
    s = load_study()
    an = Analysis(s)
    first = s.ev.sort_values(["pub_date", "event_id"]).groupby("key", sort=False).head(1)
    first = first[(first["i0"] >= 0) & ~first["why"].str.startswith("takeover offer")]
    every = s.ev[s.ev["why"] == ""]
    if "--check" in sys.argv:
        return check(s, first)
    r1, r2 = an.h1_test(), an.shift_test(an.h2, an.change_grid, "change", seed=2, keep=True)
    q = sps.t.ppf(0.95, r1["n"] - 1)
    a, b = np.quantile(r2["draws"] - r2["draws"].mean(), [0.05, 0.95])
    rows = [{"measure": "H1, 90% interval of the mean abnormal return", "events": r1["n"], "estimate": r1["mean"], "low": r1["mean"] - q * r1["se"], "high": r1["mean"] + q * r1["se"]},
            {"measure": "H2, 90% interval of the log change in price impact", "events": r2["n"], "estimate": r2["effect"], "low": r2["effect"] - b, "high": r2["effect"] - a}]
    for r in rows:
        r["upper_limit"] = max(abs(r["low"]), abs(r["high"]))
    tables = {}
    for name, series in (("beta", beta_change), ("year_return", year_return)):
        y = Yearly(s, series)
        for version, events, seed in (("first announcements", first, 91), ("all announcements of the main sample", every, 92)):
            d, grid = y.table(events)
            r = yearly_result(an, d, grid, seed)
            tables[name, version] = d
            rows.append({"measure": f"{name}, {version}", "events": r["n"], "companies": r["companies"], "estimate": r["effect"], "low": r["low"], "high": r["high"], "detectable": r["detectable"], "raw_mean": r["mean"],
                         **{k: r[k] for k in ("shifted_mean", "own", "matched", "median", "sd", "se", "blocks", "planned_low", "planned_high", "planned_interval_misses", "one_year_left_out", "one_company_left_out", "equal_weight_per_company")},
                         "candidates": len(events)})
    for version, without in (("without Basler Kantonalbank", ("BSKP",)), ("with it", ())):
        r = per_dollar(an, without)
        rows.append({"measure": f"dollars of market value per dollar of program, {version}", "events": r["n"], "companies": r["companies"], "estimate": r["effect"], "low": r["low"], "high": r["high"], "detectable": r["detectable"],
                     "raw_mean": r["mean"], "shifted_mean": r["shifted_mean"], "se": r["se"], "formula_se": r["formula_se"], "median_share": r["median_share"], "largest_share": r["largest_share"], "blocks": r["blocks"]})
    OUT.mkdir(parents=True, exist_ok=True)
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "additional_measures.csv", index=False)
    for (name, version), d in tables.items():
        d.drop(columns=["i0", "gpos", "block"]).to_csv(OUT / f"{name}_{'first' if version.startswith('first') else 'all'}.csv", index=False)
    z = implied(an, detectable(r1["se"], 0.025))
    z.to_csv(OUT / "implied_by_bond_studies.csv", index=False)
    print(t.T.to_string())
    print(z.T.to_string())


def check(s, first):
    """Without showing a result: the running sums against a regression per event, and a built-in change that has to come out exactly."""
    y = Yearly(s, beta_change)
    d, _grid = y.table(first)
    off = []
    for r in d.itertuples():
        c = s.info[r.key]
        p = s.panel(c["yahoo"], c["exch"])
        fit = lambda a, b: np.polyfit(p.m[a:b], p.r[a:b], 1)[0]
        off.append(abs(fit(r.i0 + 31, min(r.i0 + 251, p.n)) - fit(max(r.i0 - 250, 1), r.i0 - 30) - r.own))
    print(f"beta change of {len(d)} companies against a regression per event: largest difference {max(off):.1e}")
    built, back = [], []
    for r in d.itertuples():
        c = s.info[r.key]
        p = s.panel(c["yahoo"], c["exch"])
        q = object.__new__(Panel)
        q.__dict__.update(p.__dict__)
        q.r = p.r + np.where(np.arange(p.n) > r.i0, 0.1 * p.m, 0.0)
        cum = lambda v: np.concatenate(([0.0], np.cumsum(v)))
        q._r, q._rr, q._rm = cum(q.r), cum(q.r ** 2), cum(q.r * q.m)
        q._fit()
        built.append(beta_change(q)[r.i0] - beta_change(p)[r.i0])
        g = object.__new__(Panel)
        g.__dict__.update(p.__dict__)
        g.r = np.expm1(np.log1p(p.r) + np.where(np.arange(p.n) > r.i0 + 1, 0.0002, 0.0))
        z, z0 = year_return(g)[r.i0], year_return(p)[r.i0]
        if np.isfinite(z):
            back.append(z - z0)
    print(f"built-in beta change of 0.1 comes out as {min(built):.6f} to {max(built):.6f}; built-in 0.02% a day over 249 days as {min(back):.6f} to {max(back):.6f} (expected {249 * 0.0002:.6f})")
    b = s.panel(s.info[d.iloc[0]["key"]]["yahoo"], s.info[d.iloc[0]["key"]]["exch"])
    direct = np.log(np.prod(1 + b.r[d.iloc[0]["i0"] + 2:d.iloc[0]["i0"] + 251])) - np.log(np.prod(1 + b.m[d.iloc[0]["i0"] + 2:d.iloc[0]["i0"] + 251]))
    print(f"year return against a direct product: difference {abs(direct - year_return(b)[d.iloc[0]['i0']]):.1e}")
    gap = [min((abs(g - r.gpos) for t in r.matched.split(", ") for o in [s.all[s.all['yahoo'] == t].iloc[0]] for g in y.own_days.get(o["group"], [])), default=9999) for r in d.itertuples()]
    print(f"closest own announcement of a matched company: {min(gap)} weekdays; same region and sector for all: "
          f"{all((s.all.set_index('yahoo').loc[t, ['region', 'sector']] == s.info[r.key][['region', 'sector']]).all() for r in d.itertuples() for t in r.matched.split(', '))}")


if __name__ == "__main__":
    main()
