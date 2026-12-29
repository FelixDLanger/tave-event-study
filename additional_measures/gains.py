"""Additional exploratory measures, part 3, as fixed in PLAN_3.md: what stands behind the promise of lower cost, whether the share reacts to it,
the default risk that the share price shows, and the extra cost at which a tokenized bond is no longer cheaper.

Run after explore.py; adds its results to the list of all exploratory results and corrects all of them together.
Usage: python additional_measures/gains.py <folder TAVE_Research/v2> <folder with the results of explore.py> [--check]"""
import sys

from explore import *  # the study's code, the saved data and the functions of parts 1 and 2
from explore import DESIGN, OUT, TECHNOLOGY, WORDS, Analysis, Book, More, Path, adjusted, json, load_study, math, mean_over, np, pd, re, sentences, texts
from measures import ECB, HKMA

GAIN = WORDS["cost and automation"] + "|" + WORDS["speed"]
CAPABILITY = {
    "programmability": r"smart contract|programmab\w*|programmatic|self-execut\w*|pre-?(?:defined|programmed)|automat\w*",
    "shared record": r"reconcil\w*|single (?:source|version)|golden (?:record|source)|immutab\w*|shared (?:ledger|record|infrastructure)|same (?:information|data|set of data)|synchroni\w*|record-?keeping",
    "settlement on one ledger": r"\batomic\w*|delivery[- ](?:versus|vs\.?|against)[- ]payment|payment[- ]versus[- ]payment|\bdvp\b|\bpvp\b|\binstant\w*|real[- ]time|same[- ]day|\bt ?(?:\+|=) ?0\b",
    "fewer intermediaries": r"intermediar\w*|paperless|\bpaper-?based\b|away from paper|papierbasiert\w*|vermittler|peer[- ]to[- ]peer|bypass\w*|third party",
    "around the clock": r"24/7|24-7|24 hours|(?:a|')round[- ]the[- ]clock|round-the-clock|always[- ]on|cut-?off",
}
SCHEMES = (("Hong Kong, full grant", "HKG", "HKD", 0.50, 2_500_000, "2024-11-28"), ("Hong Kong, half grant", "HKG", "HKD", 0.50, 1_250_000, "2024-11-28"),
           ("Singapore, from S$200 million", "SES", "SGD", 0.30, 450_000, "2025-01-15"), ("Singapore, from S$100 million", "SES", "SGD", 0.30, 250_000, "2025-01-15"))
FINANCIALS = ("bank", "capital markets")
FUNDING = (r"costs? of (?:\w+[ -]){0,4}(?:issu\w+|capital|fund\w*|borrow\w*|financ\w*|debt|rais\w+)|(?:borrowing|funding|financing|capital-raising|fund-?raising|issuance|issuing|underwriting)[ -](?:costs?|fees?|expenses?)"
           r"|(?:lower|cheaper|reduc\w+|better|favou?rable|attractive|competitive|cost-effective|cost-efficient|efficient)[ ,](?:\w+[ -]){0,3}(?:yields?|coupons?|interest rates?|funding|financing|borrowing|pricing|spreads?|capital raising)\b"
           r"|\b(?:borrow|raise|fund)\w*(?:\s\w+){0,5}\s(?:cheaper|cheaply|at lower|more cheaply)|basis points|\bbps\b")
NODE = {"set_up": 65_000, "per_month": 15_000, "currency": "CAD", "day": "2026-03-05"}      # Bank of Canada, Staff Analytical Paper 2026-8, p. 36


def passage(text):
    """Sentences that name the technology and a gain in cost or speed, each with the sentence before and after it."""
    s = re.split(r"(?<=[.!?”\"])\s+(?=[A-Z“\"])", re.sub(r"\s+", " ", text))
    hit = [i for i, x in enumerate(s) if 25 < len(x) < 700 and re.search(TECHNOLOGY, x, re.I) and re.search(GAIN, x, re.I)]
    return " ".join(s[j] for j in sorted({j for i in hit for j in (i - 1, i, i + 1) if 0 <= j < len(s)}))


def distance(value, v, debt):
    """Naive distance to default of Bharath and Shumway (2008), one year, without drift. Value of equity and debt in the same unit."""
    share = value / (value + debt)
    s = share * v + (1 - share) * (0.05 + 0.25 * v)
    return (np.log((value + debt) / debt) - s * s / 2) / s


class Debt:
    """Change in the distance to default around every day, debt fixed as a multiple of the market value before."""

    def __init__(self, s):
        self.s = s

    def parts(self, t, e):
        p = self.s.panel(t, e)
        r = p.r.copy()
        r[0] = np.nan
        level, i = np.cumsum(np.nan_to_num(np.log1p(p.r))), np.arange(p.n)
        out = []
        for a, b in ((i - 65, i - 5), (i + 6, i + 66)):
            m, m2 = mean_over(r, a, b, 40), mean_over(r * r, a, b, 40)
            with np.errstate(invalid="ignore"):
                out.append((mean_over(level, a, b, 40), np.sqrt(252 * (m2 - m * m))))
        good = (i >= 66) & (i + 65 < p.n)
        return out, good

    def change(self, multiple):
        def f(t, e):
            ((l0, v0), (l1, v1)), good = self.parts(t, e)
            with np.errstate(invalid="ignore", divide="ignore", over="ignore"):
                x = distance(np.exp(l1 - l0), v1, multiple) - distance(1.0, v0, multiple)
            return np.where(good & np.isfinite(x), x, np.nan)
        return f


def compare(an, book, part, what, h1, h2, flag, seed):
    """Difference between two groups of events for the return and for the price impact."""
    for d, table, col, unit in ((h1, an.car_grid, "car", "return"), (h2, an.change_grid, "change", "log price impact")):
        x = d[flag]
        at = np.flatnonzero(x.notna().to_numpy())
        v = x.iloc[at].to_numpy(float)
        n1, n0 = int(v.sum()), int((1 - v).sum())
        r = an.weighted_test(d, table, col, at, np.where(v == 1, 1 / n1, -1 / n0), B=DESIGN["draws"], seed=seed + len(book)) if min(n1, n0) >= 8 else {"n": len(at)}
        book.note(part, f"{what} ({n1} and {n0} events)", unit, r)


def break_even(ev, s):
    """Extra cost at which the tokenized bond is no longer cheaper, against the expenses at which two public grant schemes reach their cap."""
    a = ev.sort_values("pub_date").drop_duplicates("announcement")
    size = pd.to_numeric(a.loc[a["asset_class"] == "bond", "size_usd"], errors="coerce").dropna()
    rows = []
    for name, x in (("Born et al. (2026)", ECB), ("Leung et al. (2023)", HKMA)):
        for years in (x["years"], 1.0):
            whole = (x["yield"] * years + x["fee"]) / 100
            row = {"advantage": name, "maturity_years": years, "bonds_with_a_size": len(size), "median_size_usd": size.median(), "break_even_share_of_size": whole, "break_even_cost_at_median_size_usd": whole * size.median()}
            for scheme, exch, ccy, part, cap, day in SCHEMES:
                usd = cap / part * s.fx(ccy, day)
                row |= {f"{scheme}: expenses at the cap, usd": usd, f"{scheme}: size needed, usd": usd / whole, f"{scheme}: share of bonds at or above": float((size >= usd / whole).mean())}
            rows.append(row)
    return pd.DataFrame(rows), size


def main():
    s = load_study()
    an, ev, book = Analysis(s), texts(), Book()
    coded = pd.read_csv(Path(__file__).resolve().parent / "gains_coded.csv", encoding="utf-8").fillna("")
    read = ev.sort_values("pub_date").drop_duplicates("announcement")
    read = read[read["text"] != ""]
    assert set(read["announcement"]) == set(coded["announcement"]) and len(read) == len(coded)
    if "--check" in sys.argv:
        return check(s, an)
    # ---- A capabilities
    gain = coded[(coded["lower_cost_or_automation"] == 1) | (coded["more_speed"] == 1)]
    words = dict(zip(read["announcement"], read["text"].map(passage)))
    groups = {"lower cost, efficiency or automation": coded["lower_cost_or_automation"] == 1, "more speed": coded["more_speed"] == 1, "either": coded["announcement"].isin(gain["announcement"]),
              "lower cost only": (coded["lower_cost_or_automation"] == 1) & (coded["more_speed"] == 0), "more speed only": (coded["lower_cost_or_automation"] == 0) & (coded["more_speed"] == 1)}
    rows = []
    for name, g in groups.items():
        x = coded[g]
        row = {"gain": name, "announcements": len(x), "share_of_texts": len(x) / len(coded), "with_a_figure": int((x["figure"] != "").sum()), "reported_as_achieved": int((x["status"] == "achieved").sum())}
        row |= {k: int(x["capability_named"].str.contains(k, regex=False).sum()) for k in CAPABILITY} | {"no capability": int((x["capability_named"] == "").sum())}
        rows.append(row)
    counted = pd.DataFrame(rows)
    counted.to_csv(OUT / "gains_counted.csv", index=False)
    agree = []
    for k, w in CAPABILITY.items():
        a, b = gain["capability_named"].str.contains(k, regex=False).to_numpy(), gain["announcement"].map(lambda i: bool(re.search(w, words[i], re.I))).to_numpy()
        agree.append({"capability": k, "announcements": len(gain), "by_reading": int(a.sum()), "by_fixed_words": int(b.sum()), "same_answer": float((a == b).mean())})
    agree = pd.DataFrame(agree)
    agree.to_csv(OUT / "gains_word_check.csv", index=False)
    # ---- B reaction
    flags = coded.set_index("announcement")
    name = dict(zip(ev["event_id"], ev["announcement"]))
    h1, h2 = an.h1.copy(), an.h2.copy()
    for d in (h1, h2):
        a = d["event_id"].map(name)
        d["cost"], d["speed"] = a.map(flags["lower_cost_or_automation"]).astype(float), a.map(flags["more_speed"]).astype(float)
        with_gain = a.isin(gain["announcement"])
        d["figure"] = a.map(flags["figure"] != "").where(with_gain).astype(float)
    part = "F promise of lower cost or more speed"
    compare(an, book, part, "text promises lower cost or automation less no such promise", h1, h2, "cost", 170)
    compare(an, book, part, "text promises more speed less no such promise", h1, h2, "speed", 170)
    compare(an, book, part, "gain with a figure less gain without one", h1, h2, "figure", 170)
    # ---- C default risk
    debt, bank = Debt(s), an.h2["key"].map(lambda k: s.info[k]["sector"] in FINANCIALS).to_numpy()
    part = "G cost of debt, seen through the share"
    level = {}
    five, half, one = (an._against_matched(an.h2, debt.change(m)) for m in (5.0, 0.5, 1.0))
    for what, x, g, seed in (("distance to default, debt 5 times the market value for banks and capital markets, 0.5 times for others", np.where(bank, five[0], half[0]), np.where(bank[:, None], five[1], half[1]), 181),
                             ("distance to default, debt equal to the market value for all", one[0], one[1], 182)):
        ok = np.isfinite(x)
        book.note(part, what, "standard deviations", an.shift_test(an.h2[ok].assign(v=x[ok]).reset_index(drop=True), g[ok], "v", seed=seed))
    before = []
    for r, b in zip(an.h2.itertuples(), bank):
        c = s.info[r.key]
        ((_l, v0), _after), _good = debt.parts(c["yahoo"], c["exch"])
        before.append((distance(1.0, v0[r.i0], 5.0 if b else 0.5), distance(1.0, v0[r.i0], 1.0), v0[r.i0]))
    level = dict(zip(("distance_before_by_sector", "distance_before_debt_1", "volatility_before"), np.nanmedian(np.array(before), axis=0).round(4).tolist())) | {"events_of_banks_and_capital_markets": int(bank.sum()), "events": len(bank)}
    # ---- D break-even
    even, size = break_even(ev, s)
    even.to_csv(OUT / "break_even.csv", index=False)
    rate = s.fx(NODE["currency"], NODE["day"])
    node = {f"node_{k}": v for k, v in (("set_up_usd", NODE["set_up"] * rate), ("per_year_usd", 12 * NODE["per_month"] * rate))}
    for name, x in (("Born", ECB), ("Leung", HKMA)):
        node[f"node_outstanding_needed_cad_{name}"] = 12 * NODE["per_month"] / (x["yield"] / 100)
        node[f"node_outstanding_needed_usd_{name}"] = node[f"node_outstanding_needed_cad_{name}"] * rate
    # ---- texts that speak of cheaper funding, for reading
    hits = [{"announcement": r.announcement, "words": m.group(0), "passage": t[max(0, m.start() - 120):m.end() + 100]} for r in read.itertuples() for t in [re.sub(r"\s+", " ", r.text)] for m in re.finditer(FUNDING, t, re.I)]
    pd.DataFrame(hits).to_csv(OUT / "funding_hits.csv", index=False)
    # ---- all exploratory results together
    old = pd.read_csv(OUT / "all_exploratory_results.csv")
    t = pd.concat([old[~old["part"].str.startswith(("F promise", "G cost"))], pd.DataFrame(book)], ignore_index=True)
    tested = t["p"].notna()
    t.loc[tested, "p_adjusted"] = adjusted(t.loc[tested, "p"])
    t["interval_leaves_out_zero"] = tested & ((t["low"] > 0) | (t["high"] < 0))
    t["survives_correction"] = t["p_adjusted"] <= 0.10
    t.to_csv(OUT / "all_exploratory_results.csv", index=False)
    (OUT / "facts_part3.json").write_text(json.dumps(level | node | {"funding_hits": len(hits), "tests": int(tested.sum()), "left_out_zero": int(t["interval_leaves_out_zero"].sum()), "survive": int(t["survives_correction"].sum()),
                                                              "smallest_p": float(t["p"].min()), "p_needed_for_the_smallest": 0.10 / int(tested.sum()), "smallest_adjusted_p": float(t["p_adjusted"].min())}, indent=1), encoding="utf-8")
    pd.set_option("display.width", 250, "display.max_colwidth", 120, "display.max_columns", 40)
    print(counted.T.to_string(), agree.to_string(), t.tail(len(book)).to_string(float_format=lambda v: f"{v:.4f}"), even.T.to_string(), (OUT / "facts_part3.json").read_text(), sep="\n\n")


def check(s, an):
    """Without a result: the distance to default against a direct calculation, and built-in changes that have to come out."""
    r = an.h2.iloc[7]
    c = s.info[r["key"]]
    i, p, px = int(r["i0"]), s.panel(c["yahoo"], c["exch"]), s.prices.get(c["yahoo"]).set_index("date")
    adj = px.loc[p.days, "adj"].to_numpy(float)
    ret = adj[1:] / adj[:-1] - 1
    v0, v1 = (np.std(ret[a - 1:b - 1]) * math.sqrt(252) for a, b in ((i - 65, i - 5), (i + 6, i + 66)))
    ratio = math.exp(np.log(adj[i + 6:i + 66]).mean() - np.log(adj[i - 65:i - 5]).mean())

    def direct(e, v, f):
        sv = e / (e + f) * v + f / (e + f) * (0.05 + 0.25 * v)
        return (math.log((e + f) / f) - 0.5 * sv ** 2) / (sv * math.sqrt(1))
    for m in (5.0, 0.5, 1.0):
        print(f"distance to default, debt {m}: difference to a direct calculation", abs(direct(ratio, v1, m) - direct(1, v0, m) - Debt(s).change(m)(c["yahoo"], c["exch"])[i]))
    print("a safer share (volatility 30% to 25%) has a larger distance:", distance(1.0, 0.25, 1.0) > distance(1.0, 0.30, 1.0), "| a higher market value too:", distance(1.1, 0.30, 1.0) > distance(1.0, 0.30, 1.0))
    # a built-in difference of one percent between two groups has to come out as one percent
    d = an.h1.reset_index(drop=True).assign(flag=lambda x: (np.arange(len(x)) % 2).astype(float))
    at, v = np.arange(len(d)), d["flag"].to_numpy()
    w = np.where(v == 1, 1 / v.sum(), -1 / (1 - v).sum())
    a = an.weighted_test(d, an.car_grid, "car", at, w, B=200, seed=1)["effect"]
    b = an.weighted_test(d.assign(car=d["car"] + 0.01 * v), an.car_grid, "car", at, w, B=200, seed=1)["effect"]
    print("built-in difference of 0.01 comes out as", round(b - a, 10))
    print("US dollars per unit on the first day of the schemes:", {x[2]: round(float(s.fx(x[2], x[5])), 4) for x in SCHEMES})
    print("passage keeps neighbors:", passage("First sentence here. The tokenized bond lowers costs for the issuer. Another sentence follows. A last one stands apart."))


if __name__ == "__main__":
    main()
