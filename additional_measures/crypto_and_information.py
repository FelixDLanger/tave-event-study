"""Additional exploratory measures, part 4, as fixed in PLAN_4.md: a dip first and a gain later, information asymmetry seen through the share,
the tie to the crypto market, the most the cost of capital could fall, and whether programs repeat and grow.

Run after gains.py; adds its results to the list of all exploratory results and corrects all of them together.
Usage: python additional_measures/crypto_and_information.py <folder TAVE_Research/v2> <folder with the results of gains.py> [--check]"""
import sys

from explore import *  # the study's code, the saved data and the functions of parts 1 and 2
from explore import DESIGN, OUT, Analysis, Book, Path, Yearly, adjusted, json, load_study, math, mean_over, np, pd, re, running, sentences, sm, sps, texts, yearly_result
from gains import compare
from measures import ECB, HKMA, ShiftTest, shift_p

BITCOIN = pd.read_csv(Path(__file__).resolve().parent / "bitcoin_daily.csv", index_col="date")["usd_at_0000_utc"]
AFTER, BEFORE, LEAST = (31, 250), (-250, -31), 120
FIRST = (r"(?:world|global|europe|asia|asean|africa|america|industry|market|country|nation|region|kingdom|germany|france|italy|spain|switzerland|japan|korea|thailand|singapore|hong kong|malaysia|india|australia|canada|philippines|israel|luxembourg|uk|u\.?s\.?)"
         r"(?:[’']s|s[’'])? (?:very )?first\b|\bfirst[- ]ever\b|\bfirst[- ]of[- ](?:its|a)[- ]kind\b|for the first time|\bfirst (?:\S+ ){0,5}?(?:tokeni[sz]ed|digital\w*|blockchain\S*|on-?chain|dlt\S*|distributed|tokens?)\b")


def bitcoin(days, shift=0):
    """Price at 00:00 UTC of the given dates plus a number of days."""
    d = (np.asarray(days, "datetime64[D]") + np.timedelta64(shift, "D")).astype(str)
    return BITCOIN.reindex(d).to_numpy(float)


def rolling(y, X, a, b, least):
    """Least squares with a constant over the rows a .. b-1, for arrays of bounds, by running sums. Returns one row of coefficients per pair of bounds."""
    X = np.atleast_2d(np.asarray(X, float).T).T
    ok = np.isfinite(y) & np.isfinite(X).all(1)
    scale = np.nanstd(np.where(ok[:, None], X, np.nan), 0)
    Z = np.where(ok[:, None], np.column_stack([np.ones(len(y)), X / scale]), 0.0)
    v, k = np.where(ok, y, 0.0), Z.shape[1]
    zz = np.concatenate([np.zeros((1, k, k)), np.cumsum(Z[:, :, None] * Z[:, None, :], 0)])
    zy = np.concatenate([np.zeros((1, k)), np.cumsum(Z * v[:, None], 0)])
    a, b = np.clip(a, 0, len(y)), np.clip(b, 0, len(y))
    A, c = zz[b] - zz[a], zy[b] - zy[a]
    good = (b > a) & (A[:, 0, 0] >= least)
    good[good] &= np.linalg.cond(A[good]) < 1e10
    out = np.full((len(a), k), np.nan)
    if good.any():
        out[good] = np.linalg.solve(A[good], c[good][:, :, None])[:, :, 0]
    return out[:, 1:] / scale


def information_trading(p):
    """C2 of Llorente, Michaely, Saar and Wang (2002): days +31 to +250 less days -250 to -31, for every day."""
    money = np.log(p.turnover)
    t = np.arange(p.n)
    unusual = money - mean_over(money, t - 200, t, LEAST)
    r = p.r.copy()
    r[0] = np.nan
    y, X = np.append(r[1:], np.nan), np.column_stack([r, unusual * r])        # row t: return of day t+1 on day t
    c2 = lambda lo, hi: rolling(y, X, t + lo, t + hi, LEAST)[:, 1]             # the last pair is hi-1, hi
    out = c2(*AFTER) - c2(*BEFORE)
    return np.where(t + BEFORE[0] >= 1, out, np.nan)


def crypto_beta(p, part=None):
    """Sum of the coefficients on Bitcoin's return of the same and the previous day, next to the home index: after less before, for every day."""
    level = np.log(bitcoin(p.days, 1))                                         # Bitcoin at the end of the trading day, UTC
    b = np.append(np.nan, np.diff(level))
    r = p.r.copy()
    r[0] = np.nan
    X = np.column_stack([p.m, b, np.append(np.nan, b[:-1])])
    t = np.arange(p.n)
    beta = lambda lo, hi: rolling(r, X, t + lo, t + hi + 1, LEAST)[:, 1:].sum(1)
    after, before = beta(*AFTER), np.where(t + BEFORE[0] >= 1, beta(*BEFORE), np.nan)
    return after - before if part is None else (before, after)


def surprise(p, results):
    """Log ratio of the two-day return on results days to that of other days: days +2 to +250 less days -250 to -2, for every day."""
    x = p.r - p.m
    x[0] = np.nan
    z = np.append(np.abs(x[:-1] + x[1:]), np.nan)
    j = np.unique(np.searchsorted(p.days, np.array([d for d in results], "datetime64[D]")))
    j = j[(j > 0) & (j < p.n - 1)]
    on, near = np.full(p.n, np.nan), np.zeros(p.n, bool)
    on[j] = z[j]
    for k in (-1, 0, 1):
        near[np.clip(j + k, 0, p.n - 1)] = True
    off, t = np.where(near, np.nan, z), np.arange(p.n)
    with np.errstate(divide="ignore", invalid="ignore"):
        side = lambda a, b: np.log(mean_over(on, a, b, 2) / mean_over(off, a, b, 100))
        out = side(t + 2, t + 250) - side(t - 250, t - 2)
    return np.where((t >= 251) & np.isfinite(out), out, np.nan)


def window(an, lo, hi):
    s = {k: p.car(lo, hi) for k, p in an.panels.items()}
    d = an.h1.assign(car=[s[k][0][i] for k, i in zip(an.h1["key"], an.h1["i0"])], sd=[s[k][1][i] for k, i in zip(an.h1["key"], an.h1["i0"])])
    return an.h1_test(d[np.isfinite(d["car"]) & np.isfinite(d["sd"])].reset_index(drop=True), days=hi - lo + 1)


def ratio_test(an, d, top, bottom, a, b, seed):
    """Randomization test on sum(a) / sum(b): both parts are moved to the same random dates."""
    pos, block, B = d["gpos"].to_numpy(), d["block"].tolist(), DESIGN["draws"]
    x = [ShiftTest(g, pos, block) for g in (top, bottom)]
    draws = [st.draw(np.zeros((len(st.blocks), 1), int), B, np.random.default_rng([an.rng_seed, seed]))[0] for st in x]
    with np.errstate(divide="ignore", invalid="ignore"):
        out = draws[0] / draws[1]
    out, obs = out[np.isfinite(out)], float(d[a].sum() / d[b].sum())
    m, (lo, hi) = float(out.mean()), np.quantile(out - out.mean(), [0.025, 0.975])
    return {"n": int(d[b].sum()), "companies": int(d.loc[d[b] > 0, "key"].nunique()), "mean": obs, "shifted_mean": m, "effect": obs - m, "low": obs - m - hi, "high": obs - m - lo, "p": shift_p(obs, out)}


def dip_and_gain(an):
    """Days 0 to +5 and +6 to +60 of every event, and of every day of the calendar."""
    early, late, d = {}, {}, an.h1.copy()
    for k, p in an.panels.items():
        early[k], late[k] = p.car(0, 5)[0], p.car(6, 60)[0]
    d["early"], d["late"] = [early[k][i] for k, i in zip(d["key"], d["i0"])], [late[k][i] for k, i in zip(d["key"], d["i0"])]
    d = d[np.isfinite(d["early"]) & np.isfinite(d["late"])].reset_index(drop=True)
    d["dip"], d["both"] = (d["early"] < 0).astype(float), ((d["early"] < 0) & (d["late"] > 0)).astype(float)
    d["late_after_dip"] = d["late"] * d["dip"]
    grids = {}
    for name, f in (("dip", lambda e, l: (e < 0).astype(float)), ("both", lambda e, l: ((e < 0) & (l > 0)).astype(float)), ("late_after_dip", lambda e, l: l * (e < 0))):
        on = {k: np.where(an.mask[k], np.nan, an.panels[k].on_grid(np.where(np.isfinite(early[k]) & np.isfinite(late[k]), f(early[k], late[k]), np.nan))) for k in an.panels}
        grids[name] = np.vstack([on[k] for k in d["key"]])
    return d, grids


def rate(y, x):
    """Poisson regression of monthly counts on x with a linear and a squared trend: log change of the number when Bitcoin has risen by 10%."""
    t = np.linspace(-1, 1, len(y))
    return sm.GLM(y, np.column_stack([np.ones(len(y)), t, t * t, x]), family=sm.families.Poisson()).fit(maxiter=60).params[-1] * math.log(1.1)


def before_each_month(months):
    """Log return of Bitcoin over the three months before the first day of each month."""
    start = months.start_time
    return np.log(bitcoin(start.to_numpy()) / bitcoin((start - pd.DateOffset(months=3)).to_numpy()))


def timing(ev):
    """Announcements per month on Bitcoin's return over the three months before, against circular shifts of the Bitcoin series by at least six months."""
    a = ev.sort_values("pub_date").drop_duplicates("announcement")
    months = pd.period_range("2019-01", "2026-08", freq="M")
    y = a.groupby(pd.PeriodIndex(a["pub_date"], freq="M")).size().reindex(months, fill_value=0).to_numpy()
    x = before_each_month(months)
    seen, out = rate(y, x), np.array([rate(y, np.roll(x, k)) for k in range(6, len(y) - 5)])
    m, (lo, hi) = out.mean(), np.quantile(out - out.mean(), [0.025, 0.975])
    return {"n": int(y.sum()), "companies": None, "effect": seen - m, "raw": seen, "low": seen - m - hi, "high": seen - m - lo, "p": float((1 + np.sum(np.abs(out - m) >= abs(seen - m))) / (1 + len(out))), "months": len(y), "shifts": len(out)}


def most(share_of_debt=(0.20, 0.55 / 1.55, 0.60), tax=0.25, wacc=9.2):
    """The whole debt of a firm tokenized at the published yield advantage: fall of the WACC in points and rise of the enterprise value (perpetuity without growth)."""
    rows = []
    for name, x in (("Born et al. (2026)", ECB), ("Leung et al. (2023)", HKMA)):
        for w in share_of_debt:
            fall = x["yield"] * w * (1 - tax)
            rows.append({"advantage": name, "points_on_debt": x["yield"], "share_of_debt": w, "tax": tax, "wacc_before": wacc, "fall_of_the_wacc_points": fall, "rise_of_enterprise_value": wacc / (wacc - fall) - 1, "rise_of_equity_value": (wacc / (wacc - fall) - 1) / (1 - w)})
    return pd.DataFrame(rows)


def repeats(ev, end="2026-08-31"):
    """Time from the first to the second announcement of a firm (Kaplan-Meier), and last against first stated size."""
    rows, size = [], []
    for k, g in ev.sort_values(["pub_date", "event_id"]).drop_duplicates(["key", "announcement"]).groupby("key"):
        d = pd.to_datetime(g["pub_date"]).tolist()
        rows.append((k, ((d[1] if len(d) > 1 else pd.Timestamp(end)) - d[0]).days / 365.25, len(d) > 1))
        s = pd.to_numeric(g["size_usd"], errors="coerce").dropna()
        if len(s) > 1:
            size.append({"key": k, "programs_with_a_size": len(s), "first": s.iloc[0], "last": s.iloc[-1], "ratio": s.iloc[-1] / s.iloc[0]})
    f, z = pd.DataFrame(rows, columns=["key", "years", "again"]).sort_values("years"), pd.DataFrame(size)
    s, curve = 1.0, []
    for t, g in f.groupby("years"):
        s *= 1 - g["again"].sum() / (f["years"] >= t).sum()
        curve.append((t, 1 - s))
    at = lambda y: float(max((v for t, v in curve if t <= y), default=0.0))
    return f, z, {"firms": len(f), "with_a_second_announcement": int(f["again"].sum()), "second_within_1_year": at(1), "second_within_2_years": at(2), "second_within_3_years": at(3),
                  "firms_with_two_sizes": len(z), "larger_last_size": int((z["ratio"] > 1).sum()), "median_ratio_last_to_first": float(z["ratio"].median()), "median_first_usd": float(z["first"].median()), "median_last_usd": float(z["last"].median())}


def main():
    s = load_study()
    an, ev, book = Analysis(s), texts(), Book()
    first = s.ev.sort_values(["pub_date", "event_id"]).groupby("key", sort=False).head(1)
    first = first[(first["i0"] >= 0) & ~first["why"].str.startswith("takeover offer")]
    if "--check" in sys.argv:
        return check(s, an, first)
    facts = {}
    two_sided = lambda r: r | {"p": r["calibrated_p"]}
    # ---- A a dip first, a gain later
    part = "H dip first, gain later"
    for lo, hi in ((-30, -2), (0, 5), (6, 60)):
        book.note(part, f"abnormal return, days {lo:+d} to {hi:+d}".replace("+0 ", "0 "), "return", window(an, lo, hi), "mean")
    d, g = dip_and_gain(an)
    r = an.shift_test(d, g["both"], "both", seed=191)
    book.note(part, "share of announcements with a dip (days 0 to +5) and a later gain (days +6 to +60), against random dates", "share", r)
    facts |= {"dip_share": float(d["dip"].mean()), "dip_and_gain_share": r["mean"], "dip_and_gain_share_random": r["shifted_mean"], "gain_after_dip_share": float(d["both"].sum() / d["dip"].sum())}
    r = ratio_test(an, d, g["late_after_dip"], g["dip"], "late_after_dip", "dip", 192)
    book.note(part, "abnormal return, days +6 to +60, after a dip on days 0 to +5, against random dates", "return", r)
    facts |= {"late_after_dip": r["mean"], "late_after_dip_random": r["shifted_mean"], "events_with_a_dip": r["n"]}
    # ---- B information asymmetry
    part = "I information asymmetry, seen through the share"
    y = Yearly(s, information_trading)
    d, g = y.table(first)
    book.note(part, "information-based trading (C2 of Llorente et al., 2002) after the first announcement", "coefficient", two_sided(yearly_result(an, d, g, 193)))
    rows, grid = [], []
    for r in first.itertuples():
        c, days = s.info[r.key], (s.results_days.get(r.key) or {}).get("days", [])
        p = s.panel(c["yahoo"], c["exch"])
        if not days:
            continue
        v = surprise(p, days)
        if np.isfinite(v[r.i0]):
            rows.append({"key": r.key, "company": c["name"], "day0": r.day0, "gpos": r.gpos, "own": v[r.i0], "matched_mean": 0.0, "value": v[r.i0], "block": r.day0[:4]})
            grid.append(p.on_grid(v))
    book.note(part, "size of the price move on results days against other days, after the first announcement", "log ratio", two_sided(yearly_result(an, pd.DataFrame(rows), np.vstack(grid), 194)))
    # ---- C crypto market
    part = "J tie to the crypto market"
    y = Yearly(s, crypto_beta)
    d, g = y.table(first)
    r = yearly_result(an, d, g, 195)
    book.note(part, "beta to Bitcoin, next to the home index, after the first announcement", "beta", two_sided(r))
    level = np.array([[v[x.i0] for v in crypto_beta(s.panel(s.info[x.key]["yahoo"], s.info[x.key]["exch"]), "both")] for x in d.itertuples()])
    facts |= {"bitcoin_beta_before": float(level[:, 0].mean()), "bitcoin_beta_after": float(level[:, 1].mean()), "bitcoin_beta_change_matched": float(d["matched_mean"].mean()), "bitcoin_beta_firms": len(d)}
    d.drop(columns=["i0", "gpos", "block"]).to_csv(OUT / "bitcoin_beta_first.csv", index=False)
    h1, h2 = an.h1.copy(), an.h2.copy()
    for x in (h1, h2):
        x["boom"] = (bitcoin(x["day0"].to_numpy(dtype="datetime64[D]")) > bitcoin(x["day0"].to_numpy(dtype="datetime64[D]"), -60)).astype(float)
    compare(an, book, part, "announcement after a rise of Bitcoin over 60 days less after a fall", h1, h2, "boom", 196)
    r = timing(ev)
    book.note(part, "announcements per month when Bitcoin has risen by 10% over the three months before", "log rate", r)
    facts |= {"timing_raw": r["raw"], "timing_months": r["months"], "timing_shifts": r["shifts"]}
    # ---- D the most the cost of capital could fall
    ceiling = most()
    ceiling.to_csv(OUT / "ceiling.csv", index=False)
    # ---- E repeat and growth
    f, z, more = repeats(ev)
    z.to_csv(OUT / "program_growth.csv", index=False)
    facts |= more
    # ---- F firsts
    read = ev.sort_values("pub_date").drop_duplicates("announcement")
    read = read[read["text"] != ""]
    hits = []
    for r in read.itertuples():
        m = next((x for x in (re.search(FIRST, t, re.I) for t in [r.headline] + sentences(r.text)) if x), None)
        if m:
            hits.append({"announcement": r.announcement, "headline": r.headline, "words": m.group(0), "passage": m.string[max(0, m.start() - 80):m.end() + 80]})
    pd.DataFrame(hits).to_csv(OUT / "first_hits.csv", index=False)
    facts |= {"claims_a_first": len(hits), "texts": len(read)}
    # ---- all exploratory results together
    old = pd.read_csv(OUT / "all_exploratory_results.csv")
    t = pd.concat([old[~old["part"].str.startswith(("H dip", "I information", "J tie"))], pd.DataFrame(book)], ignore_index=True)
    tested = t["p"].notna()
    t.loc[tested, "p_adjusted"] = adjusted(t.loc[tested, "p"])
    t["interval_leaves_out_zero"] = tested & ((t["low"] > 0) | (t["high"] < 0))
    t["survives_correction"] = t["p_adjusted"] <= 0.10
    t.to_csv(OUT / "all_exploratory_results.csv", index=False)
    facts |= {"tests": int(tested.sum()), "left_out_zero": int(t["interval_leaves_out_zero"].sum()), "survive": int(t["survives_correction"].sum()), "smallest_p": float(t["p"].min()), "p_needed_for_the_smallest": 0.10 / int(tested.sum()),
              "smallest_adjusted_p": float(t["p_adjusted"].min())}
    (OUT / "facts_part4.json").write_text(json.dumps(facts, indent=1), encoding="utf-8")
    pd.set_option("display.width", 250, "display.max_colwidth", 130, "display.max_columns", 40)
    print(t.tail(len(book)).to_string(float_format=lambda v: f"{v:.4f}"), ceiling.to_string(), z.to_string(), json.dumps(facts, indent=1), sep="\n\n")


def check(s, an, first):
    """Without a result: running sums against direct regressions, and built-in changes that have to come out."""
    r = first.iloc[20]
    c = s.info[r["key"]]
    p, i = s.panel(c["yahoo"], c["exch"]), int(r["i0"])
    lstsq = lambda y, *x: np.linalg.lstsq(np.column_stack([np.ones(len(y)), *x]), y, rcond=None)[0]
    # Bitcoin beta
    b = np.append(np.nan, np.diff(np.log(bitcoin(p.days, 1))))
    side = lambda lo, hi, q=p: lstsq(q.r[i + lo:i + hi + 1], q.m[i + lo:i + hi + 1], b[i + lo:i + hi + 1], b[i + lo - 1:i + hi])[2:].sum()
    print("Bitcoin beta against a direct regression:", abs(side(31, 250) - side(-250, -31) - crypto_beta(p)[i]))
    q = object.__new__(Panel)
    q.__dict__.update(p.__dict__)
    q.r = p.r + np.where(np.arange(p.n) > i, 0.1 * np.nan_to_num(b), 0.0)
    print("built-in Bitcoin beta of 0.1 comes out as", crypto_beta(q)[i] - crypto_beta(p)[i])
    # information-based trading
    money = np.log(p.turnover)
    un = np.array([np.nanmean(money[t - 200:t]) if t >= 200 else np.nan for t in range(p.n)])
    v = money - un

    def c2(lo, hi, q=p):
        t = np.arange(i + lo, i + hi)
        ok = np.isfinite(v[t]) & np.isfinite(q.r[t]) & np.isfinite(q.r[t + 1])
        t = t[ok]
        return lstsq(q.r[t + 1], q.r[t], v[t] * q.r[t])[2]
    print("information-based trading against a direct regression:", abs(c2(31, 250) - c2(-250, -31) - information_trading(p)[i]))
    # surprise on results days: results days twice as large after the event
    days = s.results_days[r["key"]]["days"]
    x = surprise(p, days)
    j = [k for k in np.unique(np.searchsorted(p.days, np.array(days, "datetime64[D]"))) if i + 2 <= k < i + 250]
    y2 = object.__new__(Panel)
    y2.__dict__.update(p.__dict__)
    y2.r = p.r.copy()
    for k in j:
        y2.r[k:k + 2] = p.m[k:k + 2] + 2 * (p.r - p.m)[k:k + 2]
    print("results days twice as large come out as a factor of", math.exp(surprise(y2, days)[i] - x[i]), "with", len(j), "results days after the event")
    # dip and gain: a built-in late return of 1% for every event
    d, g = dip_and_gain(an)
    a = ratio_test(an, d, g["late_after_dip"], g["dip"], "late_after_dip", "dip", 5)["effect"]
    e = ratio_test(an, d.assign(late_after_dip=d["late_after_dip"] + 0.01 * d["dip"]), g["late_after_dip"], g["dip"], "late_after_dip", "dip", 5)["effect"]
    print("built-in later gain of 0.01 comes out as", round(e - a, 10), "| events with both windows:", len(d))
    # how often the two randomization tests report p < 0.05 at random dates: every calendar month of events anywhere in the price history
    pos, block, n, B = d["gpos"].to_numpy(), d["block"].tolist(), 1000, 400
    st = {k: ShiftTest(g[k], pos, block) for k in g}
    base = st["dip"].random_base(n, np.random.default_rng(11))
    seen, draws = {k: st[k].value(base) for k in g}, {k: st[k].draw(base, B, np.random.default_rng(12)) for k in g}
    for name, o, x in (("pattern", seen["both"], draws["both"]), ("later return after a dip", seen["late_after_dip"] / seen["dip"], draws["late_after_dip"] / draws["dip"])):
        m = np.nanmean(x, 1)
        print(f"share of {n} random-date samples with p < 0.05, {name}: {np.mean((1 + np.sum(np.abs(x - m[:, None]) >= np.abs(o - m)[:, None], 1)) / (1 + B) < 0.05):.3f}")
    x = before_each_month(pd.period_range("2019-01", "2026-08", freq="M"))
    sim = np.random.default_rng(3).poisson(np.exp(5 + 2 * x))
    print("built-in rate of 2 per unit of log return comes out as", rate(sim, x) / math.log(1.1))
    print("Bitcoin series:", BITCOIN.index[0], "to", BITCOIN.index[-1], len(BITCOIN), "days; first announcements:", len(first))


if __name__ == "__main__":
    main()
