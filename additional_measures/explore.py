"""Additional exploratory measures, part 2, as fixed in PLAN_2.md, and the list of all exploratory results with the correction for their number.

Usage: python additional_measures/explore.py <folder TAVE_Research/v2> <folder with the results of measures.py> [--check]"""
import re
import sys

import statsmodels.api as sm

from measures import *  # the study's code, the saved data and the functions of part 1
from measures import LAWS, Path, ShiftTest, Yearly, beta_after, defaultdict, detectable, json, load_study, math, np, pd, per_dollar, sps, year_return, yearly_result

PUBLIC = r"ethereum|polygon|solana|stellar|avalanche|algorand|tezos|xrp ledger|xrpl|bnb (?:smart )?chain|\b(?:on|to|and|,) base\b(?! (?:rate|currency))|base (?:network|blockchain|chain)|arbitrum|optimism|hedera|aptos|public (?:block)?chain"
PRIVATE = (r"\bcanton\b(?! of)|\bcorda\b|hyperledger|quorum|\bonyx\b|kinexys|jpm ?coin|hsbc orion|\borion\b|gs dap|digital asset platform|swiat|six digital exchange|\bsdx\b|\bd7\b|\bdlr\b|distributed ledger repo|hqla"
           r"|fnality|partior|\bibet\b|progmat|private (?:block)?chain|permissioned")
WORDS = {
    "liquidity": r"\b(?:il)?liquid(?!at)\w*",
    "information": r"transparen\w*|traceab\w*|single (?:source|version) of (?:the )?truth|golden (?:record|source)|audit trail|shared record|same information",
    "collateral": r"\bcollateral\w*",
    "code risk": r"smart contracts? (?:audit|risk|review)|code review|audited smart|cyber\w*|vulnerab\w*|\bhack\w*|operational resilien\w*|penetration test\w*",
    "regulation": r"regulat\w*|legal framework|\blaws?\b|legislat\w*|sandbox|pilot regime|\bcomplian\w*",
    "speed": r"\bfaster\b|\bspeed\w*|real[- ]time|\binstant\w*|near[- ]instant\w*|\bt ?\+ ?0\b|same[- ]day|24/7|24-7|around the clock|shorten\w*|within (?:seconds|minutes|hours)|settlement (?:time|cycle)s?",
    "cost and automation": r"\bcosts?\b|cheaper|efficien\w*|automat\w*|streamlin\w*|intermediar\w*|manual\w*",
    "access and fractions": r"fraction\w*|retail investors?|smaller (?:denomination|amount|ticket)s?|broader (?:access|range|base)|wider (?:access|range|base)|democrati[sz]\w*|minimum investment",
}


def running(v):
    return np.concatenate(([0.0], np.cumsum(np.nan_to_num(v))))


def mean_over(v, a, b, least):
    """Mean of the finite values of v over days a .. b-1 for arrays of bounds."""
    s, n = running(v), running(np.isfinite(v).astype(float))
    a, b = np.clip(a, 0, len(v)), np.clip(b, 0, len(v))
    k = n[b] - n[a]
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where((b > a) & (k >= least), (s[b] - s[a]) / np.maximum(k, 1), np.nan)


def around(v):
    """Days 0 and +1 against days -60 to -11, for every day."""
    t = np.arange(len(v))
    out = mean_over(v, t, t + 2, 1) - mean_over(v, t - 60, t - 10, 25)
    out[t < 60] = np.nan
    return out


def after_before(v, how=np.log):
    """Mean over days +6 to +65 against days -65 to -6."""
    t = np.arange(len(v))
    with np.errstate(invalid="ignore", divide="ignore"):
        x = how(mean_over(v, t + 6, t + 66, 40)) - how(mean_over(v, t - 65, t - 5, 40))
    return np.where((t >= 66) & (t + 65 < len(v)) & np.isfinite(x), x, np.nan)


TECHNOLOGY = (r"tokeni[sz]|\btokens?\b|blockchain|distributed ledger|\bdlt\b|on-?chain|digital (?:bond|asset|securit|note|cash|collateral|currenc|green)|smart contract|digitally native|ledger technology")


def sentences(text):
    """Sentences that name the technology. Menus and footers of a web page rarely do."""
    parts = re.split(r"(?<=[.!?”\"])\s+(?=[A-Z“\"])", re.sub(r"\s+", " ", text))
    return [x for x in parts if 25 < len(x) < 700 and re.search(TECHNOLOGY, x, re.I)]


class More:
    """Daily quantities that the study's panels do not hold: range, spread, volatility."""

    def __init__(self, s):
        self.s, self.memo = s, {}

    def day(self, t, e):
        if t not in self.memo:
            p, px = self.s.panel(t, e), self.s.prices.get(t)
            q = px.drop_duplicates("date").set_index(px["date"].to_numpy().astype("datetime64[D]")).reindex(p.days)
            h, l, c = (np.log(q[x].where(q[x] > 0).to_numpy(float)) for x in ("high", "low", "close"))
            wide = h - l
            wide[~(wide > 0)] = np.nan
            mid = (h + l) / 2
            s2 = 4 * (c[:-1] - mid[:-1]) * (c[:-1] - mid[1:])
            self.memo[t] = {"range": np.log(wide), "spread": np.append(np.sqrt(np.maximum(s2, 0)), np.nan), "money": np.log(p.turnover)}
        return self.memo[t]

    def trading(self, t, e):
        return around(self.day(t, e)["money"])

    def swings(self, t, e):
        return around(self.day(t, e)["range"])

    def spread(self, t, e):
        return after_before(self.day(t, e)["spread"])

    def volatility(self, t, e):
        r = self.s.panel(t, e).r.copy()
        r[0] = np.nan
        n = len(r)
        i = np.arange(n)
        out = []
        for a, b in ((i + 6, i + 66), (i - 65, i - 5)):
            m, m2 = mean_over(r, a, b, 40), mean_over(r * r, a, b, 40)
            out.append(m2 - m * m)
        with np.errstate(invalid="ignore", divide="ignore"):
            x = 0.5 * np.log(out[0] / out[1])
        return np.where((i >= 66) & (i + 65 < n) & np.isfinite(x), x, np.nan)


def residual_risk(p):
    """Log change in the residual standard deviation: days +31 to +250 against -250 to -31."""
    t = np.arange(p.n)
    a, b = np.minimum(t + 31, p.n), np.minimum(t + 251, p.n)
    good = b - a >= 120
    k = np.where(good, b - a, 3).astype(float)
    s = lambda v: v[b] - v[a]
    smm, srr, srm = s(p._mm) - s(p._m) ** 2 / k, s(p._rr) - s(p._r) ** 2 / k, s(p._rm) - s(p._m) * s(p._r) / k
    with np.errstate(divide="ignore", invalid="ignore"):
        s2 = np.where(good & (smm > 0), np.maximum(srr - srm ** 2 / smm, 0) / (k - 2), np.nan)
        x = 0.5 * np.log(s2 / p.s2)
    return np.where(np.isfinite(x), x, np.nan)


class Book(list):
    """All results in one list."""

    def note(self, part, what, unit, r, estimate="effect", **more):
        if r.get(estimate) is None or not np.isfinite(r[estimate]):
            self.append({"part": part, "result": what, "unit": unit, "events": r.get("n"), "firms": r.get("companies"), "estimate": None})
            return
        self.append({"part": part, "result": what, "unit": unit, "events": r["n"], "firms": r.get("companies"), "estimate": r[estimate], "low": r["low"], "high": r["high"], "p": r.get("p"), **more})


def chain(text):
    t = text.lower()
    a, b = bool(re.search(PUBLIC, t)), bool(re.search(PRIVATE, t))
    return "public" if a and not b else "private" if b and not a else "both" if a else "not named"


def texts():
    """Coded announcements with the saved full text where there is one."""
    ev = pd.read_csv(ROOT / "events_coded.csv", encoding="utf-8").fillna("")
    ev = ev[ev["borderline"] != "out"].copy()
    ev["announcement"] = ev["joint_id"].where(ev["joint_id"] != "", ev["event_id"])
    full = {}
    with open(ROOT / "cache" / "full_texts.jsonl", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            if isinstance(d.get("v"), dict):
                full[d["k"]] = d["v"].get("text", "")
    ev["text"] = [max((full.get(u, "") for u in str(x).split()), key=len, default="") for x in ev["source_url"]]
    ev["text"] = ev["text"].where(ev["text"].str.len() >= 300, "")
    best = ev.sort_values("text", key=lambda x: x.str.len(), ascending=False).groupby("announcement")["text"].first()
    ev["text"] = ev["announcement"].map(best)
    ev["chain"] = [chain(f"{h} {n} {t}") for h, n, t in zip(ev["headline"], ev["notes"], ev["text"])]
    return ev


def laws_and_numbers(ev, info, draws=2000, seed=95):
    """Poisson regression of announcements per country and quarter on the share of the quarter with a law in force."""
    home = {k: EU_HOME.get(r["exch"], r["jurisdiction"]) for k, r in info.items()}
    d = ev.assign(country=ev["key"].map(home)).drop_duplicates(["announcement", "country"])
    q = pd.period_range("2019Q1", "2026Q3", freq="Q")
    y = d[d["country"].isin(list(LAWS))].groupby(["country", pd.PeriodIndex(d.loc[d["country"].isin(list(LAWS)), "pub_date"], freq="Q")]).size().unstack(fill_value=0).reindex(index=list(LAWS), columns=q, fill_value=0)
    a, b = q.start_time.to_numpy(), q.end_time.to_numpy()

    def law(dates):
        x = np.zeros(y.shape)
        for i, c in enumerate(y.index):
            if dates[c] is not None:
                x[i] = np.clip((b - np.datetime64(dates[c])) / (b - a), 0, 1)
        return x
    Y, C, Q = y.to_numpy().ravel(), np.repeat(np.arange(len(y)), len(q)), np.tile(np.arange(len(q)), len(y))
    base = np.column_stack([np.eye(len(y))[C], np.eye(len(q))[Q][:, 1:]])

    def fit(x):
        return sm.GLM(Y, np.column_stack([base, x.ravel()]), family=sm.families.Poisson()).fit(maxiter=60).params[-1]
    true = {c: (v[0] or None) for c, v in LAWS.items()}
    moving = sorted({v for c, v in true.items() if v and "2019-02-01" <= v})
    seen, rng, out = fit(law(true)), np.random.default_rng([DESIGN["seed"], seed]), []
    lo, span = np.datetime64("2019-07-01"), int((np.datetime64("2026-02-28") - np.datetime64("2019-07-01")).astype(int))
    for _ in range(draws):
        new = {v: str(lo + np.timedelta64(int(rng.integers(0, span + 1)), "D")) for v in moving}
        out.append(fit(law({c: new.get(v, v) for c, v in true.items()})))
    out = np.array(out)
    m = out.mean()
    l, h = np.quantile(out - m, [0.025, 0.975])
    return {"n": int(Y.sum()), "companies": None, "effect": seen - m, "raw": seen, "low": seen - m - h, "high": seen - m - l, "p": float((1 + np.sum(np.abs(out - m) >= abs(seen - m))) / (1 + draws)), "countries": len(moving)}, y


def development(ev):
    """Per year: live programs, stated size, public blockchains. And how long it takes from a first pilot to a live program."""
    a = ev.sort_values("pub_date").drop_duplicates("announcement").assign(year=lambda d: d["pub_date"].str[:4], size=lambda d: pd.to_numeric(d["size_usd"], errors="coerce"))
    known = a["chain"].isin(["public", "private"])
    year = pd.DataFrame({"announcements": a.groupby("year").size(), "live": a.groupby("year")["stage"].apply(lambda s: (s == "live").mean()), "stated_sizes": a.groupby("year")["size"].count(),
                         "median_size_usd": a.groupby("year")["size"].median(), "chain_named": a[known].groupby("year").size(), "public_blockchain": a[known].groupby("year")["chain"].apply(lambda s: (s == "public").mean())})
    firms = []
    for k, g in ev.sort_values(["pub_date", "event_id"]).groupby("key"):
        first = g.iloc[0]
        if first["stage"] != "pilot":
            continue
        live = g[(g["stage"] == "live") & (g["pub_date"] > first["pub_date"])]
        end = live["pub_date"].min() if len(live) else "2026-08-31"
        firms.append((k, (pd.Timestamp(end) - pd.Timestamp(first["pub_date"])).days / 365.25, bool(len(live))))
    f = pd.DataFrame(firms, columns=["key", "years", "live"]).sort_values("years")
    s, curve = 1.0, []
    for t, g in f.groupby("years"):
        s *= 1 - g["live"].sum() / (f["years"] >= t).sum()
        curve.append((t, 1 - s))
    at = lambda y: max((v for t, v in curve if t <= y), default=0.0)
    n = ev.groupby("key").size()
    return a, year, f, {"firms_starting_with_a_pilot": len(f), "of_all_firms": int(ev["key"].nunique()), "live_within_1_year": at(1), "within_2_years": at(2), "within_3_years": at(3), "later_live_at_all": int(f["live"].sum()),
                        "firms": int(len(n)), "one_announcement": int((n == 1).sum()), "median_per_firm": float(n.median()), "five_or_more": int((n >= 5).sum()), "share_of_the_ten_most_active": float(n.sort_values(ascending=False).head(10).sum() / n.sum())}


def adjusted(p, level=0.10):
    """Benjamini-Hochberg: adjusted p-values."""
    p = np.asarray(p, float)
    o = np.argsort(p)
    q = np.minimum.accumulate((p[o] * len(p) / np.arange(1, len(p) + 1))[::-1])[::-1]
    out = np.empty(len(p))
    out[o] = np.minimum(q, 1)
    return out


def main():
    s = load_study()
    an, more, ev, book = Analysis(s), More(s), texts(), Book()
    h1 = an.h1.merge(ev[["event_id", "chain"]], on="event_id", how="left")
    h2 = an.h2.merge(ev[["event_id", "chain"]], on="event_id", how="left")
    if "--check" in sys.argv:
        return check(s, an, more)
    # ---- the locked exploratory list again, now with p-values for the correction
    seen = []
    keep1, keep2 = an.h1_test, an.shift_test
    an.h1_test = lambda *a, **k: (lambda r: (seen.append(r), r)[1])(keep1(*a, **k))
    an.shift_test = lambda *a, **k: (lambda r: (seen.append(r), r)[1])(keep2(*a, **k))
    win, exp = an.windows(), an.exploratory()
    an.h1_test, an.shift_test = keep1, keep2
    lookup = lambda v: next((r["p"] for r in seen for f in ("mean", "effect") if r.get(f) is not None and np.isfinite(r[f]) and abs(r[f] - v) < 1e-13), None)
    for r in win[win["window"] != "-1 to +1"].itertuples():
        book.append({"part": "locked list", "result": f"abnormal return, days {r.window}", "unit": "return", "events": r.events, "firms": an.h1["key"].nunique(), "estimate": r.mean, "low": r.low, "high": r.high, "p": lookup(r.mean)})
    for r in exp.itertuples():
        for pre, col, unit in (("h1", "h1_mean", "return"), ("h2", "h2_effect", "log price impact")):
            v = getattr(r, col)
            if v is None or not np.isfinite(v):
                continue
            book.append({"part": "locked list", "result": f"{r.split}: {r.group}", "unit": "log turnover" if r.split.startswith("share turnover") else unit, "events": getattr(r, f"{pre}_events"), "firms": getattr(r, f"{pre}_companies"),
                         "estimate": v, "low": getattr(r, f"{pre}_low"), "high": getattr(r, f"{pre}_high"), "p": lookup(v)})
    assert all(x["p"] is not None for x in book), "a p-value of the locked list was not found"
    # ---- part 1
    first = s.ev.sort_values(["pub_date", "event_id"]).groupby("key", sort=False).head(1)
    first = first[(first["i0"] >= 0) & ~first["why"].str.startswith("takeover offer")]
    every = s.ev[s.ev["why"] == ""]
    two_sided = lambda r: r | {"p": r["calibrated_p"]}
    for what, series, unit, seed in (("beta after the first announcement", lambda p: beta_after(p) - p.beta, "beta", 91), ("share return over the following year", year_return, "log return", 91), ("residual risk of the share over the following year", residual_risk, "log standard deviation", 94)):
        y = Yearly(s, series)
        d, g = y.table(first)
        if seed == 94:
            d.to_csv(OUT / "residual_risk_first.csv", index=False)
        book.note("part 1" if seed == 91 else "D risk and trading cost", what, unit, two_sided(yearly_result(an, d, g, seed)))
        if seed == 91:
            d, g = y.table(every)
            book.note("part 1", what.replace("the first announcement", "any announcement").replace("following year", "year after any announcement"), unit, two_sided(yearly_result(an, d, g, 92)))
    book.note("part 1", "market value per dollar of program", "dollars", per_dollar(an, ("BSKP",)))
    # ---- A notice
    blocks = lambda d: d.assign(block=d["day0"].str[:7])
    for what, fn, unit, seed in (("trading on days 0 and +1", more.trading, "log money traded", 101), ("price swings on days 0 and +1", more.swings, "log daily range", 102)):
        x, g = an._against_matched(h2, fn)
        ok = np.isfinite(x)
        book.note("A notice", what, unit, an.shift_test(blocks(h2[ok].assign(v=x[ok])).reset_index(drop=True), g[ok], "v", seed=seed))
        own = []
        for k in an.panels:
            c, p = s.info[k], an.panels[k]
            v = fn(c["yahoo"], c["exch"])
            days = [int(np.searchsorted(p.days, np.datetime64(z))) for z, kind, _q in s.confounds(k) if kind == "results"]
            own += [v[i] for i in days if i < p.n and np.isfinite(v[i])]
        book.append({"part": "instrument check", "result": f"{what}: the same firms' results days, own share only", "unit": unit, "events": len(own), "firms": len(an.panels), "estimate": float(np.mean(own))})
    # ---- B who reacts
    sector = lambda d: d["key"].map(lambda k: s.info[k]["sector"]).map(lambda x: x if x in ("bank", "capital markets", "payments") else "all other firms")
    for name, f in (("role", lambda d: d["role"]), ("sector", sector)):
        for v in sorted(set(f(h1))):
            a, b = np.flatnonzero(f(h1) == v), np.flatnonzero(f(h2) == v)
            if len(a) >= 8:
                book.note("B who reacts", f"{name}: {v}", "return", an.h1_test(h1.iloc[a].reset_index(drop=True)), "mean")
                book.note("B who reacts", f"{name}: {v}", "log price impact", an.shift_test(h2.iloc[b].reset_index(drop=True), an.change_grid[b], "change", seed=110 + len(book)))
    ids = set(first["event_id"]) | set(s.ev.sort_values(["pub_date", "event_id"]).groupby("key")["event_id"].first())
    for what, f in (("first announcement of a firm less its later ones", lambda d: d["event_id"].isin(ids)), ("2023 to 2026 less 2019 to 2022", lambda d: d["day0"] >= "2023"),
                    ("several listed firms together less one firm", lambda d: d["joint_id"].astype(str).str.len() > 0), ("public blockchain less private ledger", lambda d: (d["chain"] == "public").where(d["chain"].isin(["public", "private"])))):
        for d, table, col, unit in ((h1, an.car_grid, "car", "return"), (h2, an.change_grid, "change", "log price impact")):
            x = pd.Series(f(d)).astype(float)
            at = np.flatnonzero(x.notna().to_numpy())
            v = x.iloc[at].to_numpy()
            n1, n0 = int(v.sum()), int((1 - v).sum())
            r = an.weighted_test(d, table, col, at, np.where(v == 1, 1 / n1, -1 / n0), B=DESIGN["draws"], seed=130 + len(book)) if min(n1, n0) >= 8 else {"n": len(at)}
            book.note("B who reacts", f"{what} ({n1} and {n0} events)", unit, r)
    # ---- C competitors
    ex_, rows, val = dict(zip(s.all["yahoo"], s.all["exch"])), [], []
    for r in an.h2.itertuples():
        m = np.vstack([s.panel(t, ex_[t]).on_grid(s.panel(t, ex_[t]).car(-1, 1)[0]) for t in s.controls[r.event_id]])
        n = np.isfinite(m).sum(0)
        g = np.where(n > 0, np.nansum(m, 0) / np.maximum(n, 1), np.nan)
        rows.append(g)
        val.append(g[r.gpos])
    ok = np.isfinite(val)
    book.note("C competitors", "abnormal return of the three matched firms, days -1 to +1", "return", an.shift_test(an.h2[ok].assign(v=np.array(val)[ok]).reset_index(drop=True), np.vstack(rows)[ok], "v", seed=150))
    # ---- D risk and trading cost
    for what, fn, unit, seed in (("volatility of the share, 60 days after against before", more.volatility, "log standard deviation", 161), ("estimated bid-ask spread of the share, 60 days after against before", more.spread, "log spread", 162)):
        x, g = an._against_matched(h2, fn)
        ok = np.isfinite(x)
        book.note("D risk and trading cost", what, unit, an.shift_test(h2[ok].assign(v=x[ok]).reset_index(drop=True), g[ok], "v", seed=seed))
    before = []
    for r in an.h2.itertuples():
        c = s.info[r.key]
        before.append(np.nanmean(more.day(c["yahoo"], c["exch"])["spread"][max(r.i0 - 65, 0):r.i0 - 5]))
    book.append({"part": "instrument check", "result": "estimated spread before the announcement: rank correlation with price impact", "unit": "correlation", "events": len(before), "estimate": float(sps.spearmanr(before, an.h2["impact_before"])[0])})
    book.append({"part": "instrument check", "result": "estimated spread before the announcement: rank correlation with market value", "unit": "correlation", "events": len(before), "estimate": float(sps.spearmanr(before, an.h2["market_value_usd"])[0])})
    book.append({"part": "instrument check", "result": "estimated spread before the announcement, mean", "unit": "share of the price", "events": len(before), "estimate": float(np.mean(before))})
    # ---- E laws and the number of announcements
    r, counts = laws_and_numbers(ev, s.info)
    book.note("E laws and numbers", f"announcements per quarter with a law in force ({r['countries']} law dates inside the period)", "log rate", r)
    book[-1]["raw"] = r["raw"]
    counts.to_csv(OUT / "announcements_per_country_and_quarter.csv")
    # ---- correction over all exploratory tests
    t = pd.DataFrame(book)
    tested = t["p"].notna()
    t.loc[tested, "p_adjusted"] = adjusted(t.loc[tested, "p"])
    t["interval_leaves_out_zero"] = tested & ((t["low"] > 0) | (t["high"] < 0))
    t["survives_correction"] = t["p_adjusted"] <= 0.10
    t.to_csv(OUT / "all_exploratory_results.csv", index=False)
    # ---- F announcements
    a, year, pilots, facts = development(ev)
    year.to_csv(OUT / "development_by_year.csv")
    pilots.to_csv(OUT / "pilots.csv", index=False)
    read = a[a["text"] != ""]
    told = read["text"].map(sentences)
    page = {k: read["text"].str.contains(w, case=False, regex=True) for k, w in WORDS.items()}
    said = {k: told.map(lambda x: any(re.search(w, y, re.I) for y in x)) for k, w in WORDS.items()}
    share = pd.DataFrame([{"channel": k, "announcements": len(read), "in_a_sentence_on_the_technology": int(said[k].sum()), "share": float(said[k].mean()), "anywhere_on_the_page": int(page[k].sum()), "share_page": float(page[k].mean())} for k in WORDS])
    share.to_csv(OUT / "channels_named.csv", index=False)
    hits = [{"channel": k, "announcement": r, "sentence": next(y for y in x if re.search(w, y, re.I))} for k, w in WORDS.items() for r, x, ok in zip(read["announcement"], told, said[k]) if ok]
    pd.DataFrame(hits).to_csv(OUT / "channel_hits.csv", index=False)
    a[["announcement", "pub_date", "key", "headline", "chain", "stage", "asset_class"]].to_csv(OUT / "chains.csv", index=False)
    near = s.ev[s.ev["i0"] >= 0]
    days, close_ = [], []
    for k, g in near.groupby("key"):
        c = s.info[k]
        p = s.panel(c["yahoo"], c["exch"])
        res = [int(np.searchsorted(p.days, np.datetime64(z))) for z, kind, _q in s.confounds(k) if kind == "results"]
        if not res:
            continue
        lo, hi = int(np.searchsorted(p.days, np.datetime64("2019-01-01"))), int(np.searchsorted(p.days, np.datetime64("2026-09-01")))
        m = np.zeros(p.n + 1, bool)
        for j in res:
            m[max(j - 2, 0):j + 3] = True
        days += [m[lo:hi].mean()] * len(g)
        close_ += [bool(m[i]) for i in g["i0"]]
    facts |= {"announcements_with_results_calendar": len(close_), "within_two_days_of_results": float(np.mean(close_)), "expected_at_random_dates": float(np.mean(days)),
              "events_needed_for_0.25%": math.ceil((2.8016 * an.h1["car"].std() / 0.0025) ** 2), "events_needed_for_0.10%": math.ceil((2.8016 * an.h1["car"].std() / 0.001) ** 2)}
    (OUT / "facts.json").write_text(json.dumps(facts, indent=1), encoding="utf-8")
    pd.set_option("display.width", 250, "display.max_colwidth", 110)
    print(t.drop(columns=["part"]).to_string(float_format=lambda v: f"{v:.4f}"))
    print(year.to_string(), share.to_string(), json.dumps(facts, indent=1), sep="\n\n")
    print(a["chain"].value_counts().to_string())


def check(s, an, more):
    """Without a result: quantities against a direct calculation, and built-in changes that have to come out exactly."""
    r = an.h2.iloc[7]
    c = s.info[r["key"]]
    i, p, px = int(r["i0"]), s.panel(c["yahoo"], c["exch"]), s.prices.get(c["yahoo"]).set_index("date")
    q = px.loc[p.days]
    nan = lambda v: v.replace([np.inf, -np.inf], np.nan)
    with np.errstate(divide="ignore"):
        money, wide = nan(np.log(q["close"] * q["volume"])), nan(np.log(np.log(q["high"]) - np.log(q["low"])))
    print("trading", abs((money.iloc[i:i + 2].mean() - money.iloc[i - 60:i - 10].mean()) - more.trading(c["yahoo"], c["exch"])[i]))
    print("swings", abs((wide.iloc[i:i + 2].mean() - wide.iloc[i - 60:i - 10].mean()) - more.swings(c["yahoo"], c["exch"])[i]))
    ret = pd.Series(p.r)
    print("volatility", abs(np.log(ret.iloc[i + 6:i + 66].std(ddof=0) / ret.iloc[i - 65:i - 5].std(ddof=0)) - more.volatility(c["yahoo"], c["exch"])[i]))
    lc, mid = np.log(q["close"]).to_numpy(), (np.log(q["high"]) + np.log(q["low"])).to_numpy() / 2
    sp = np.sqrt(np.maximum(4 * (lc[:-1] - mid[:-1]) * (lc[:-1] - mid[1:]), 0))
    print("spread", abs(np.log(sp[i + 6:i + 66].mean() / sp[i - 65:i - 5].mean()) - more.spread(c["yahoo"], c["exch"])[i]))
    b = np.polyfit(p.m[i + 31:min(i + 251, p.n)], p.r[i + 31:min(i + 251, p.n)], 1)
    e = p.r[i + 31:min(i + 251, p.n)] - np.polyval(b, p.m[i + 31:min(i + 251, p.n)])
    print("residual risk", abs(0.5 * np.log(e @ e / (len(e) - 2) / p.s2[i]) - residual_risk(p)[i]))
    v = more.day(c["yahoo"], c["exch"])["money"].copy()
    w = v.copy()
    w[i:i + 2] += 0.4
    print("built-in 0.4 on both days comes out as", round(float(around(w)[i] - around(v)[i]), 6))
    rng = np.random.default_rng(1)
    x = rng.integers(0, 2, 400).astype(float)
    print("adjusted p-values against statsmodels", np.abs(adjusted(np.linspace(0.001, 0.9, 40)) - sm.stats.multipletests(np.linspace(0.001, 0.9, 40), method="fdr_bh")[1]).max(), x.mean() > 0)
    for t, want in (("fund on Ethereum", "public"), ("issued on HSBC Orion", "private"), ("the canton of Basel issues a bond", "not named"), ("Kinexys deposit token on Base", "both"), ("Swiss francs on SDX", "private"), ("on Base, an Ethereum layer 2", "public")):
        assert chain(t) == want, (t, chain(t))
    # a law that doubles the number of announcements has to be found
    ev = pd.DataFrame({"announcement": [f"x{i}" for i in range(4000)], "key": "", "pub_date": ""})
    keys = {}
    for k, z in s.info.items():
        keys.setdefault(EU_HOME.get(z["exch"], z["jurisdiction"]), k)
    land = rng.choice([c for c in LAWS if c in keys], 4000)
    day = pd.to_datetime("2019-01-01") + pd.to_timedelta(rng.integers(0, 2798, 4000), unit="D")
    ev["key"], ev["pub_date"] = [keys[c] for c in land], day.strftime("%Y-%m-%d")
    since = np.array([LAWS[c][0] or "9999" for c in land])
    drop = (ev["pub_date"].to_numpy() < since) & (rng.random(4000) < 0.5) & (since != "9999")
    r, _y = laws_and_numbers(ev[~drop], s.info, draws=200)
    print(f"a built-in doubling of the number after a law: factor {math.exp(r['raw']):.2f}, p {r['p']:.3f}")


if __name__ == "__main__":
    main()
