"""Independent check: solves every number question a second time, only from the
text and table that the player sees (brute force, other formulas than in the generators)."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from quest import engine as E

F = {k: v for k, v in E.load_fams().items() if v["gen"]}


def nums(t):
    """Bold numbers of the question, in reading order."""
    t = t.replace("'", "").replace("−", "-")
    return [float(m) for b in re.findall(r"\*\*(.+?)\*\*", t) for m in re.findall(r"[-+]?\d+(?:\.\d+)?", b)]


def alln(t):
    return [float(x) for x in re.findall(r"(?<![\w.])-?\d+(?:\.\d+)?", t.replace("'", "").replace("−", "-"))]


def row(q, k):
    return [float(x) for x in q["table"][k][1:]]


def solve(i, q):
    n, t, L = nums(q["q"]), q["q"], [f["label"].replace("'", "") for f in q["fields"]]
    if i == "choice.slope":
        m, (px, py) = n[0], [float(x) for x in re.findall(r"(\d+) francs each", t)]
        x0 = alln(L[2])[0]
        y = 0
        while x0 * px + (y + 1) * py <= m + 1e-9: y += 1
        return m / py, (m / py) / (m / px), y
    if i == "choice.elastic":
        a, b, c, x, y, z = n; return a * x, a * x + b * y + c * z
    if i == "costs.economic":
        rev, rent, staff, job, cap, r = n; return rev - rent - staff, rev - rent - staff - job - cap * r / 100
    if i == "costs.table":
        tc = row(q, 1); k = int(alln(L[0])[0]); at = [tc[j] / j for j in range(1, len(tc))]
        return (tc[k] / k, tc[k] - tc[k - 1], at.index(min(at)) + 1)[:len(L)]
    if i == "comp.profit":
        Q, avc, atc, p = n; run, stop = p * Q - atc * Q, -(atc - avc) * Q
        return run, -stop, "keep producing" if run >= stop else "shut down for now"
    if i == "comp.output":
        p, mc = n[0], row(q, 1); pr = [p * k - sum(mc[:k]) for k in range(8)]
        return max(k for k in range(8) if pr[k] == max(pr)), max(pr)
    if i == "monopoly.table":
        c = n[0]; Q, P = row(q, 0), row(q, 1); pr = [(p - c) * x for x, p in zip(Q, P)]; b = pr.index(max(pr))
        assert pr.count(max(pr)) == 1
        return Q[b], P[b], pr[b]
    if i == "monopoly.graph":
        a, b, c = (q["graph"][1][k] for k in "abc"); g = [x / 100 for x in range(0, 10001)]
        x = max(g, key=lambda v: (a - b * v - c) * v); p = a - b * x
        d = sum((a - b * (x + (k + .5) * x / 5000) - c) * x / 5000 for k in range(5000))
        return x, p, (p - c) * x, d
    if i == "moncomp.numbers":
        Q, p, atc, mc = n
        return (p - atc) * Q, p - mc, "Some rivals open; its demand shifts left" if p > atc else "Some rivals close; its demand shifts right", 0
    if i == "oligo.duopoly":
        Q, P = row(q, 0), row(q, 1); D = dict(zip(Q, P)); k = Q[1]
        best = lambda o: max((x for x in Q if x + o in D), key=lambda x: (D[x + o] * x, -x))
        ne = [x for x in Q if 2 * x in D and D[2 * x] * x >= max(D[y + x] * y for y in Q if x + y in D)]
        pr = [p * x for x, p in zip(Q, P)]
        assert len(ne) == 1, ne
        return Q[P.index(0)], Q[pr.index(max(pr))], 2 * ne[0], D[2 * ne[0]] * ne[0]
    if i == "oligo.cheat":
        e, p, k, s, x = n; assert x == e + k; return p * e, (p - s) * x, (p - s) * e
    if i == "oligo.payoff":
        c = [[tuple(map(float, z.split(","))) for z in r[1:]] for r in q["table"][1:]]
        ne = [(a, b) for a in (0, 1) for b in (0, 1) if c[a][b][0] >= c[1 - a][b][0] and c[a][b][1] >= c[a][1 - b][1]]
        assert ne == [(0, 0)]
        return c[0][1][0], "both advertise", "Yes" if c[1][1][0] > c[0][0][0] else "No"
    if i == "contest.numbers":
        m, y, v = n; return m - m / y, v + m / y, "No, its cost can be recovered"
    if i == "labour.vmpl":
        p, w = n; m = row(q, 1); k = int(re.search(r"worker (\d)", L[0])[1]); p2 = float(re.search(r"rises to (\d+)", L[2])[1])
        h = lambda pp: max(range(9), key=lambda j: (pp * sum(m[:j]) - w * j, j))
        return p * m[k - 1], h(p), h(p2)
    if i == "gdp.real":
        a, b = row(q, 1), row(q, 2); no = b[0] * b[1] + b[2] * b[3]; re_ = a[0] * b[1] + a[2] * b[3]
        return no, re_, 100 * no / re_
    if i == "gdp.expend":
        d = {r[0]: float(r[1]) for r in q["table"][1:]}
        return d["Exports"] - d["Imports"], sum(d.values()) - d["State pensions paid"] - 2 * d["Imports"]
    if i == "gdp.value":
        a, b, c = n; return b - a, a + (b - a) + (c - b)
    if i == "gdp.chain":
        s1, s2, g1, g2, b = n; new = b * (s1 / 100 * (1 + g1 / 100) + s2 / 100 * (1 + g2 / 100)); return (new / b - 1) * 100, new
    if i == "gdp.avgprice":
        a1, a2, b1, b2, qa, qb = [float(x) for x in re.findall(r"cost ([\d.]+) in year 1 and ([\d.]+) in year 2.*?cost ([\d.]+) and ([\d.]+?)\. Year 2 produced (\d+) of A and (\d+)", t)[0]]
        return (a1 + a2) / 2, ((a1 * qa + b1 * qb) + (a2 * qa + b2 * qb)) / 2
    if i == "prices.cpi":
        a, b = n; c = [a * r[1] + b * r[2] for r in q["table"][1:]]; return c[1] / c[0] * 100, (c[2] - c[1]) / c[1] * 100
    if i == "prices.convert":
        o, i1, i2, act = n; v = o / i1 * i2; return v, "higher than before" if act > v else "lower than before"
    if i == "prices.real":
        e, m, a = n; return e + m, e + m - a, "the lender" if a < e else "the borrower"
    if i == "unemp.rate":
        p, i_, u = n; return p - i_, 100 * u / (p - i_), 100 * (p - i_) / p
    if i == "money.m1m2":
        v = [r[1] for r in q["table"][1:]]; return sum(v[:2]), sum(v[:5])
    if i == "central.tender":
        a, *b = n; return a / sum(b) * 100, a / sum(b) * b[0]
    if i == "creation.excess":
        D, R, r = n; d = alln(L[1])[0]; return R - D * r / 100, d - d * r / 100
    if i == "creation.multiplier":
        r, b = n; cd = alln(L[1])[0]
        def chain(c):                       # follow the money through 4000 rounds of lending
            M, new = 0., b
            for _ in range(4000):
                dep = new / (1 + c); M += new; new = dep * (1 - r / 100)
            return M / b
        return chain(0), chain(cd / 100), chain(cd / 100) * b
    if i == "loanable.capital":
        s, g, e = n; return e - s, g - (e - s)
    if i == "loanable.table":
        T, G = n; r, I, S = row(q, 0), row(q, 1), row(q, 2); d = [s + T - G - x for s, x in zip(S, I)]
        for k in range(len(r) - 1):
            if d[k] <= 0 <= d[k + 1]:
                w = -d[k] / (d[k + 1] - d[k]); return "surplus" if T > G else "deficit", r[k] + w * (r[k + 1] - r[k]), I[k] + w * (I[k + 1] - I[k])
    if i == "loanable.bond":
        c, p = n; p2 = alln(L[1])[0]; return c / p * 100, c / p2 * 100
    if i == "loanable.gov":
        S, T, G = n; return T - G, S + T - G, S + T - G
    if i == "moneymkt.mvpy":
        Y = n[0]; g = lambda w: float(re.search(w + r" (?:is )?\*\*([\d.]+)", t.replace("'", ""))[1])
        if L[1] == "Quantity of money": return Y * g("level"), Y * g("level") / g("velocity")
        if L[1] == "Velocity": return Y * g("level"), Y * g("level") / g("money")
        return g("money") * g("velocity"), g("money") * g("velocity") / Y
    if i == "moneymkt.growth":
        m, v, y = n; tg = alln(L[1])[0]; return m + v - y, next(k for k in range(-20, 40) if k + v - y == tg)
    if i == "moneymkt.nominal":
        r, p, tx = n; return r + p, (r + p) * (100 - tx) / 100, (r + p) * (100 - tx) / 100 - p
    if i == "asad.realwage":
        W, P, s = n; return W / (P / 100), s / (P / 100), "produce more, because the real wage fell"
    if i == "asad.multiplier":
        m, g = n; tot = sum(g * m ** k for k in range(3000)); return tot / g, tot, tot - g
    if i == "asad.graph":
        g = q["graph"][1]; r = g["y"] < g["pot"]
        return "a recessionary gap" if r else "an inflationary gap", 100 * (g["y"] - g["pot"]) / g["pot"], "AS shifts right as money wages fall" if r else "AS shifts left as money wages rise"
    raise KeyError(i)


def test_all(seeds=200):
    tot = 0
    for i, f in F.items():
        for s in range(seeds):
            q = E.make(f, s)
            for x, a in zip(q["fields"], solve(i, q), strict=True):
                ok = a == E.right_text(x) if isinstance(a, str) else abs(a - x["a"]) <= max(1e-3, abs(x["a"]) * 1e-3, 0.02 if i == "monopoly.graph" else 0)
                assert ok, (i, s, x["label"], "app", x.get("a", E.right_text(x)), "check", a, q["q"])
                tot += 1
    print(f"{tot} answers of {len(F)} number families solved twice with the same result")


if __name__ == "__main__":
    test_all()
