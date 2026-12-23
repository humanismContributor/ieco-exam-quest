"""Ten small economic models with movable graphs.

Each lab has  calc(p) -> numbers,  draw(p) -> curves and points,  sliders,  and
challenges: "change this – what happens to that?". The right prediction is always
worked out with calc(), so the answer and the graph cannot disagree."""
import math

import altair as alt
import pandas as pd

PAL = {"light": dict(blue="#257de0", orange="#f47230", aqua="#00b894", violet="#6a4ce2", yellow="#f2a600", good="#0aac23", bad="#dc3c3d",
                     ink="#191919", soft="#666666", grid="#e7e7e7", axis="#c2c2c2", surface="#ffffff"),
       "dark": dict(blue="#338ced", orange="#e76624", aqua="#00a888", violet="#9887ef", yellow="#d28e05", good="#0aac23", bad="#dc3c3d",
                    ink="#efefef", soft="#9c9c9c", grid="#303030", axis="#474747", surface="#191919")}


def line(name, f, a, b, color, n=80, dash=False):
    return dict(name=name, pts=[(a + (b - a) * k / n, f(a + (b - a) * k / n)) for k in range(n + 1)], color=color, dash=dash)


def vline(name, x, y0, y1, color):
    return dict(name=name, pts=[(x, y0), (x, (y0 + y1) / 2), (x, y1)], color=color, dash=False, vert=True)


def chart(fig, mode="light", before=None, height=380):
    """fig = dict(lines, points, areas, x, y, xd, yd). `before` is drawn dashed and pale."""
    C = PAL[mode]
    (x0, x1), (y0, y1) = fig["xd"], fig["yd"]
    one = len(fig["lines"]) == 1                                 # a single curve is named by the axis title
    room, need = 0.02, []                                        # space on the right for the curve names
    for l in fig["lines"]:
        end = max([x for x, y in l["pts"] if y0 <= y <= y1 and x0 <= x <= x1], default=x0)
        room = max(room, (end - x0) / (x1 - x0) + .03 + len(l["name"]) * .0195 - 1) if not one else room
        if not one:                                              # narrow window: the space that the name needs in pixels
            need.append(f"{x0} + {end - x0} * width / max(width - {len(l['name']) * 6.3 + 10:.0f}, 60)")
    right = x1 + (x1 - x0) * room
    dom = dict(domainMin=x0, domainMax=alt.ExprRef(f"max({', '.join([str(right), *need])})")) if need else dict(domain=[x0, right])
    X = alt.X("x:Q", title=fig["x"], scale=alt.Scale(**dom, nice=False),
              axis=alt.Axis(values=ticks(x0, x1), grid=True, gridColor=C["grid"], domainColor=C["axis"], tickColor=C["axis"], labelColor=C["soft"], titleColor=C["soft"], format=",~f"))
    Y = alt.Y("y:Q", title=fig["y"], scale=alt.Scale(domain=[y0, y1], nice=False),
              axis=alt.Axis(values=ticks(y0, y1), grid=True, gridColor=C["grid"], domainColor=C["axis"], tickColor=C["axis"], labelColor=C["soft"], titleColor=C["soft"], format=",~f"))
    L = []
    for a in fig.get("areas", []):
        d = pd.DataFrame([dict(x=x, y=lo, y2=hi) for x, lo, hi in a["pts"]])
        L.append(alt.Chart(d).mark_area(color=C[a["color"]], opacity=.22, clip=True).encode(X, Y, alt.Y2("y2:Q")))
    old = {l["name"]: l["pts"] for l in (before or {}).get("lines", [])}
    lines = [dict(name=l["name"], pts=l["pts"], color=l["color"], old=True) for l in (before or {}).get("lines", [])
             if any(m["name"] == l["name"] and not same(m["pts"], l["pts"]) for m in fig["lines"])]
    lines += [dict(l, old=False) for l in fig["lines"]]
    ends = []
    for l in lines:
        vis = [(x, y) for x, y in l["pts"] if y0 - 1e-9 <= y <= y1 + 1e-9 and x0 <= x <= x1]
        if len(vis) < 2:
            continue
        nm = l["name"] + (" (before)" if l["old"] else "")
        d = pd.DataFrame([dict(x=x, y=y, curve=nm) for x, y in vis])
        L.append(alt.Chart(d).mark_line(color=C[l["color"]], strokeWidth=2, strokeDash=[5, 5] if l["old"] or l.get("dash") else [1, 0], opacity=.5 if l["old"] else 1).encode(X, Y, order="x:Q" if not l.get("vert") else "y:Q"))
        if not l["old"]:
            L.append(alt.Chart(d).mark_circle(size=140, opacity=0).encode(X, Y, tooltip=[alt.Tooltip("curve:N", title="Curve"), alt.Tooltip("x:Q", title=fig["x"], format=",.2~f"), alt.Tooltip("y:Q", title=fig["y"], format=",.2~f")]))
            ex, ey = max(vis, key=lambda t: t[1]) if l.get("vert") else vis[-1]
            if not one:
                ends.append([ex, max(ey, y0 + (y1 - y0) * .035), l["name"], l.get("vert", False)])
    gap = (y1 - y0) * .055                                       # push labels apart that would overlap
    near = lambda a, b: abs(a[0] - b[0]) < (len((a if a[0] <= b[0] else b)[2]) * .0195 + .03) * (x1 - x0)
    ends.sort(key=lambda e: e[1])
    for k in range(1, len(ends)):
        for j in range(k):
            if near(ends[k], ends[j]) and ends[k][1] - ends[j][1] < gap:
                ends[k][1] = ends[j][1] + gap
    over = max((e[1] for e in ends), default=0) - (y1 - gap * .4)
    if over > 0:
        for e in sorted(ends, key=lambda e: -e[1]):
            e[1] = min(e[1], y1 - gap * .4 - gap * sum(o is not e and o[1] > e[1] and near(o, e) for o in ends))
    if ends:
        d = pd.DataFrame(ends, columns=["x", "y", "t", "v"])
        L.append(alt.Chart(d).mark_text(align="left", dx=7, fontSize=13, color=C["ink"]).encode(X, Y, text="t:N"))
    pts = [(x, y, t, False) for x, y, t in fig.get("points", [])]
    pts += [(x, y, t + " (before)", True) for x, y, t in (before or {}).get("points", [])
            if any(t == u and abs(x - a) + abs(y - b) > 1e-6 for a, b, u in fig.get("points", []))]
    if pts:
        g = [dict(x=a, y=b, k=k) for k, (x, y, _, o) in enumerate(pts) if not o for a, b in ((x0, y), (x, y), (x, y0))]
        L.append(alt.Chart(pd.DataFrame(g)).mark_line(color=C["soft"], strokeWidth=1, strokeDash=[2, 3]).encode(X, Y, detail="k:N", order=alt.Order("i:Q"))
                 .transform_window(i="row_number()"))
        d = pd.DataFrame(pts, columns=["x", "y", "t", "old"])
        enc = dict(tooltip=[alt.Tooltip("t:N", title="Point"), alt.Tooltip("x:Q", title=fig["x"], format=",.2~f"), alt.Tooltip("y:Q", title=fig["y"], format=",.2~f")])
        L.append(alt.Chart(d[~d.old]).mark_circle(size=110, color=C["ink"], stroke=C["surface"], strokeWidth=2, opacity=1).encode(X, Y, **enc))
        cur = d[~d.old]
        if len(cur) > 1:                                         # name the points if there are several
            far = abs(cur.x.iloc[0] - cur.x.iloc[1]) + abs(cur.y.iloc[0] - cur.y.iloc[1]) > 1e-6
            for k in range(2 if far else 1):
                left = bool(fig.get("split") and far and cur.x.iloc[k] < cur.x.iloc[1 - k])
                L.append(alt.Chart(cur.iloc[[k]]).mark_text(align="right" if left else "left", dx=-10 if left else 10, dy=-9, fontSize=13, color=C["ink"]).encode(X, Y, text="t:N"))
        if d.old.any():
            L.append(alt.Chart(d[d.old]).mark_point(size=90, color=C["soft"], strokeWidth=2, filled=False).encode(X, Y, **enc))
    return alt.layer(*L).properties(height=height).configure_view(stroke=None)


def same(a, b):
    return len(a) == len(b) and all(abs(p[0] - q[0]) + abs(p[1] - q[1]) < 1e-9 for p, q in zip(a, b))


def ticks(a, b, n=6):
    s = 10 ** math.floor(math.log10((b - a) / n))
    s = next(s * m for m in (1, 2, 2.5, 5, 10) if (b - a) / (s * m) <= n)
    k = math.ceil(a / s - 1e-9)
    out = []
    while k * s <= b + 1e-9:
        out.append(round(k * s, 6))
        k += 1
    return out


# ───────────── 1 budget line ─────────────
def budget_calc(p):
    x, y = p["m"] / 2 / p["px"], p["m"] / 2 / p["py"]
    return {"Most pizza you can buy": p["m"] / p["px"], "Most cola you can buy": p["m"] / p["py"], "Slope (relative price)": p["px"] / p["py"],
            "Best pizza": x, "Best cola": y}


def budget_draw(p):
    c = budget_calc(p)
    x, y, mx = c["Best pizza"], c["Best cola"], c["Most pizza you can buy"]
    return dict(x="Pizza", y="Cola", xd=(0, 40), yd=(0, 60),
                lines=[line("Budget line", lambda q: (p["m"] - p["px"] * q) / p["py"], 0, min(mx, 40), "blue"),
                       line("Indifference curve", lambda q: x * y / q, max(x * y / 60, .5), 40, "orange", 160)], points=[(x, y, "Best choice")])


# ───────────── 2 competitive firm ─────────────
def _vc(q, a):
    return a * q - 1.2 * q * q + .06 * q ** 3


def firm_calc(p):
    a, F, P = p["a"], p["F"], p["P"]
    atc = lambda q: (_vc(q, a) + F) / q
    be = min(atc(k / 100) for k in range(100, 3000))
    sd = a - 6.0                                                   # lowest AVC, at q = 10
    q = (2.4 + math.sqrt(2.4 ** 2 - 4 * .18 * (a - P))) / .36 if P >= sd else 0.0
    return {"Output": q, "Profit": P * q - (_vc(q, a) if q else 0) - F, "Shutdown price (lowest AVC)": sd, "Break-even price (lowest ATC)": be}


def firm_draw(p):
    a, F, P = p["a"], p["F"], p["P"]
    c = firm_calc(p)
    q = c["Output"]
    f = dict(x="Output", y="Price, cost", xd=(0, 25), yd=(0, 30),
             lines=[line("MC", lambda q: a - 2.4 * q + .18 * q * q, .2, 25, "orange"), line("ATC", lambda q: (_vc(q, a) + F) / q, 1, 25, "violet", 160),
                    line("AVC", lambda q: _vc(q, a) / q, .2, 25, "aqua"), line("Price = MR", lambda q: P, 0, 25, "blue")], points=[], areas=[])
    if q:
        at = (_vc(q, a) + F) / q
        f["points"] = [(q, P, "Best output")]
        f["areas"] = [dict(color="good" if P >= at else "bad", pts=[(0, min(P, at), max(P, at)), (q, min(P, at), max(P, at))])]
    return f


# ───────────── 3 monopoly ─────────────
def mono_calc(p):
    a, b, c = p["a"], p["b"], p["c"]
    q = max(0, (a - c) / (2 * b))
    pr = a - b * q
    return {"Quantity": q, "Price": pr, "Profit": (pr - c) * q, "Consumer surplus": .5 * (a - pr) * q, "Deadweight loss": .5 * (pr - c) * q, "Efficient quantity": 2 * q}


def mono_draw(p, answers=True):
    a, b, c = p["a"], p["b"], p["c"]
    r = mono_calc(p)
    top, xm = math.ceil(a / 10) * 10, a / b
    xm = math.ceil(xm / 10) * 10
    if "xm" in p:
        xm, top = p["xm"], p["top"]
    f = dict(x="Quantity", y="Price, cost", xd=(0, xm), yd=(0, top),
             lines=[line("Demand", lambda q: a - b * q, 0, xm, "blue", 240), line("MR", lambda q: a - 2 * b * q, 0, xm, "aqua", 240), line("MC", lambda q: c, 0, xm, "orange")])
    if answers:
        q, P = r["Quantity"], r["Price"]
        f["points"] = [(q, P, "Monopoly"), (2 * q, c, "Efficient")]
        f["areas"] = [dict(color="good", pts=[(0, c, P), (q, c, P)]), dict(color="bad", pts=[(q, c, P), (2 * q, c, c)])]
    return f


# ───────────── 4 monopolistic competition ─────────────
def mon_calc(p):
    a, b, c, F = 24 - 2 * p["n"], .5, 4, p["F"]
    q = (a - c) / (2 * b)
    P = a - b * q
    return {"Quantity": q, "Price": P, "Average total cost": c + F / q, "Profit": (P - c) * q - F, "Mark-up over MC": P - c}


def mon_draw(p):
    a, b, c, F = 24 - 2 * p["n"], .5, 4, p["F"]
    r = mon_calc(p)
    q, P, at = r["Quantity"], r["Price"], r["Average total cost"]
    return dict(x="Meals per hour", y="Price, cost", xd=(0, 50), yd=(0, 25),
                lines=[line("Demand", lambda x: a - b * x, 0, 50, "blue", 200), line("MR", lambda x: a - 2 * b * x, 0, 50, "aqua", 200), line("MC", lambda x: c, 0, 50, "orange"),
                       line("ATC", lambda x: c + F / x, 1, 50, "violet", 200)], points=[(q, P, "Restaurant's choice")],
                areas=[dict(color="good" if P >= at else "bad", pts=[(0, min(P, at), max(P, at)), (q, min(P, at), max(P, at))])])


# ───────────── 5 duopoly ─────────────
def duo_calc(p):
    P = max(0, 120 - p["qa"] - p["qb"])
    return {"Market price": P, "Profit of A": P * p["qa"], "Profit of B": P * p["qb"], "Joint profit": P * (p["qa"] + p["qb"])}


def duo_draw(p):
    r = duo_calc(p)
    best = (120 - p["qb"]) / 2
    f = lambda x: max(0, 120 - x - p["qb"]) * x
    return dict(x="Quantity of A", y="Profit of A", xd=(0, 90), yd=(0, 3000), split=True, lines=[line("Profit of A, given B's quantity", f, 0, 90, "blue", 180)] ,
                points=[(p["qa"], r["Profit of A"], "A is here"), (best, f(best), "A's best answer")])


# ───────────── 6 labour market ─────────────
def lab_calc(p):
    k, s, mw, mono = p["pp"], p["s"], p["mw"], p["mono"]
    D = lambda L: k * (40 - .4 * L)
    Ls = lambda w: max(0, (w - s) / .2)
    Ld = lambda w: max(0, (40 - w / k) / .4)
    if mono:
        L = (40 * k - s) / (.4 * k + .4)
        w = s + .2 * L
        if mw > w:
            w = mw
            L = min(Ls(w), Ld(w))
    else:
        L = (40 * k - s) / (.4 * k + .2)
        w = s + .2 * L
        if mw > w:
            w, L = mw, Ld(mw)
    return {"Wage": w, "Jobs": L, "People looking for a job": max(0, Ls(w) - L)}


def lab_draw(p):
    k, s = p["pp"], p["s"]
    r = lab_calc(p)
    ls = [line("Demand = VMPL", lambda L: k * (40 - .4 * L), 0, 100, "blue"), line("Supply", lambda L: s + .2 * L, 0, 100, "orange")]
    if p["mono"]:
        ls.append(line("Marginal labour cost", lambda L: s + .4 * L, 0, 100, "violet"))
    if p["mw"] > 0:
        ls.append(line("Minimum wage", lambda L: p["mw"], 0, 100, "yellow"))
    return dict(x="Workers", y="Wage", xd=(0, 100), yd=(0, 55), lines=ls, points=[(r["Jobs"], r["Wage"], "Result")])


# ───────────── 7 loanable funds ─────────────
def _loan(p):
    S = lambda r: 20 + 10 * r + p["sav"] + (max(0, -p["bud"]) if p["rb"] else 0) + max(0, p["bud"])
    D = lambda r: 120 - 10 * r + p["prof"] + max(0, -p["bud"])
    r = (120 + p["prof"] + max(0, -p["bud"]) - (S(0))) / 20
    return S, D, r


def loan_calc(p):
    S, D, r = _loan(p)
    return {"Real interest rate (%)": r, "Private investment": 120 - 10 * r + p["prof"], "Total loanable funds": S(r)}


def loan_draw(p):
    S, D, r = _loan(p)
    inv = lambda q, b: (b - q) / 10
    s0, d0 = S(0), D(0)
    return dict(x="Loanable funds (bn)", y="Real interest rate (%)", xd=(0, 160), yd=(0, 10),
                lines=[line("Demand", lambda q: (d0 - q) / 10, 0, 160, "blue"), line("Supply", lambda q: (q - s0) / 10, 0, 160, "orange")], points=[(S(r), r, "Equilibrium")])


# ───────────── 8 money market ─────────────
def mm_calc(p):
    R = p["y"] * p["k"] / 10 - p["M"] * 10 / p["P"]
    return {"Nominal interest rate (%)": R, "Price of a bond that pays 5 a year": 500 / R if R > 0.05 else float("nan")}


def mm_draw(p):
    R = mm_calc(p)["Nominal interest rate (%)"]
    f = lambda q: p["y"] * p["k"] / 10 - q * 10 / p["P"]
    return dict(x="Quantity of money (bn)", y="Nominal interest rate (%)", xd=(40, 160), yd=(0, 12),
                lines=[line("Money demand", f, 40, 160, "blue"), vline("Money supply", p["M"], 0, 11.4, "orange")], points=[(p["M"], R, "Equilibrium")])


# ───────────── 9 AS–AD ─────────────
def as_calc(p):
    y = (p["d"] - p["w"] - p["oil"] + 10 * p["pot"] + 150) / 20
    P = 110 + p["d"] - 10 * (y - 15)
    return {"Real GDP": y, "Price level": P, "Output gap (%)": (y / p["pot"] - 1) * 100}


def as_draw(p, answers=True):
    r = as_calc(p)
    c = p["w"] + p["oil"]
    return dict(x="Real GDP (trillions)", y="Price level", xd=(12, 18), yd=(85, 140),
                lines=[line("AD", lambda y: 110 + p["d"] - 10 * (y - 15), 12, 18, "blue", 160), line("AS", lambda y: 110 + c + 10 * (y - p["pot"]), 12, 18, "orange", 160),
                       vline("Potential GDP", p["pot"], 85, 138, "violet")], points=[(r["Real GDP"], r["Price level"], "Economy")] if answers else [])


# ───────────── 10 money multiplier ─────────────
def mult_calc(p):
    c, r = p["cd"] / 100, p["rr"] / 100
    m = (1 + c) / (r + c)
    return {"Money multiplier": m, "Rise in the monetary base": p["base"], "Rise in the quantity of money": m * p["base"]}


def mult_rounds(p, n=12):
    c, r, new, out, tot = p["cd"] / 100, p["rr"] / 100, p["base"], [], 0
    for k in range(1, n + 1):
        tot += new
        out.append(dict(round=k, new=new, total=tot))
        new = new / (1 + c) * (1 - r)
    return out


def mult_chart(p, mode="light", before=None, height=380):
    C = PAL[mode]
    d = pd.DataFrame(mult_rounds(p))
    ax = dict(domainColor=C["axis"], tickColor=C["axis"], labelColor=C["soft"], titleColor=C["soft"])
    top = max(1000, 0)
    X = alt.X("round:O", title="Lending round", axis=alt.Axis(labelAngle=0, **ax))
    Y = alt.Y("total:Q", title="Money created so far (bn)", scale=alt.Scale(domain=[0, max(d.total.max(), 0) * 1.1]), axis=alt.Axis(gridColor=C["grid"], tickCount=6, **ax))
    tip = [alt.Tooltip("round:O", title="Round"), alt.Tooltip("new:Q", title="New money (bn)", format=".1f"), alt.Tooltip("total:Q", title="Total (bn)", format=".1f")]
    L = [alt.Chart(d).mark_bar(color=C["blue"], cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(X, Y, tooltip=tip)]
    if before:
        b = pd.DataFrame(mult_rounds(before))
        Y = alt.Y("total:Q", title="Money created so far (bn)", scale=alt.Scale(domain=[0, max(d.total.max(), b.total.max()) * 1.1]), axis=alt.Axis(gridColor=C["grid"], tickCount=6, **ax))
        L = [alt.Chart(d).mark_bar(color=C["blue"], cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(X, Y, tooltip=tip),
             alt.Chart(b).mark_tick(color=C["ink"], thickness=2, width=30).encode(X, Y)]
    return alt.layer(*L).properties(height=height).configure_view(stroke=None)


# ───────────────────────── the labs ─────────────────────────
def ch(story, change, ask, why, base=None):
    return dict(story=story, change=change, ask=ask, why=why, base=base or {})


LABS = {
    "budget": dict(title="Budget line", icon="🍕", topic="choice", src="Ch4 slides 15–51", calc=budget_calc, draw=budget_draw,
        note="This shopper always spends half of the budget on each good.",
        sliders=[("m", "Income", 60, 240, 10, 120), ("px", "Price of pizza", 4, 20, 1, 8), ("py", "Price of cola", 2, 10, 1, 4)],
        challenges=[ch("Your income rises from 120 to 180. Prices stay the same.", dict(m=180), ["Most pizza you can buy", "Slope (relative price)"], "Income moves both ends of the line in proportion: a **parallel shift**. The relative price is the same."),
                    ch("The price of pizza falls from 8 to 5.", dict(px=5), ["Most pizza you can buy", "Most cola you can buy", "Slope (relative price)"], "Only the pizza end moves. The line **rotates** around the cola end and gets flatter."),
                    ch("The price of cola rises from 4 to 6.", dict(py=6), ["Most pizza you can buy", "Most cola you can buy", "Slope (relative price)"], "The cola end drops, the pizza end stays. Cola got dearer, so pizza is *relatively* cheaper: the slope falls.")]),
    "firm": dict(title="Competitive firm", icon="🌾", topic="comp", src="Ch5 slides 36–43, Ch6 slides 15–35", calc=firm_calc, draw=firm_draw,
        note="Green area = profit, red area = loss. Below the lowest AVC the firm shuts down.",
        sliders=[("P", "Market price", 2, 25, .5, 14), ("F", "Fixed cost", 20, 120, 10, 60), ("a", "Input cost level", 8, 14, .5, 10)],
        challenges=[ch("The market price falls from 14 to 8.", dict(P=8), ["Output", "Profit", "Shutdown price (lowest AVC)"], "The firm moves **down along its MC curve**. Now it makes a loss, but 8 is above the lowest AVC of 4, so it keeps producing."),
                    ch("The fixed cost (rent) rises from 60 to 100. The price stays at 14.", dict(F=100), ["Output", "Profit", "Break-even price (lowest ATC)"], "Fixed cost does **not** touch MC or AVC, so output and the shutdown price stay. Only profit and ATC change."),
                    ch("An input gets dearer, so every unit costs 2 more.", dict(a=12), ["Output", "Shutdown price (lowest AVC)"], "MC and AVC move up. At the same price fewer units are worth making.")]),
    "monopoly": dict(title="Monopoly and deadweight loss", icon="👑", topic="monopoly", src="Chapter 11 slides 25–38", calc=mono_calc, draw=mono_draw,
        note="Green = profit, red = deadweight loss.", fixed=dict(xm=100, top=120),
        sliders=[("a", "Demand: highest price", 60, 120, 5, 100), ("b", "Demand: steepness", 1, 3, .25, 1), ("c", "Marginal cost", 0, 50, 5, 20)],
        challenges=[ch("Marginal cost rises from 20 to 40.", dict(c=40), ["Quantity", "Price", "Profit"], "MR = MC now at a lower quantity. The price rises by only **10**, half of the cost increase, because MR is twice as steep as demand."),
                    ch("The product becomes popular: demand shifts up from 100 to 120.", dict(a=120), ["Quantity", "Price", "Deadweight loss"], "Both quantity and price rise. The gap between price and MC gets bigger, so the lost trades are worth more as well."),
                    ch("Demand gets steeper: buyers now have fewer alternatives (1 → 2).", dict(b=2), ["Quantity", "Price"], "The highest price is unchanged, so with straight demand the monopoly price stays halfway between 100 and MC. The quantity is halved.")]),
    "moncomp": dict(title="Restaurants with free entry", icon="🍽️", topic="moncomp", src="Ch12 slides 9–22", calc=mon_calc, draw=mon_draw,
        note="Move the number of rivals until profit is zero. That is the long run: demand just touches ATC.",
        sliders=[("n", "New rivals", 0, 7, 1, 0), ("F", "Fixed cost", 20, 100, 10, 50)],
        challenges=[ch("Three new restaurants open next door.", dict(n=3), ["Quantity", "Price", "Profit"], "Demand for *this* restaurant **shifts left**. It sells less at a lower price and its profit shrinks."),
                    ch("Now there are five new rivals instead of three.", dict(n=5), ["Profit", "Mark-up over MC"], "Profit is now exactly **zero**, but the mark-up is not: P = ATC and still P > MC.", dict(n=3)),
                    ch("The rent rises from 50 to 80. No rival comes or goes.", dict(F=80), ["Price", "Profit"], "Fixed cost does not change MR or MC, so the price stays. Only profit falls. In the long run some restaurants close.")]),
    "duopoly": dict(title="Two water sellers", icon="♟️", topic="oligo", src="Ch13 slides 7–20", calc=duo_calc, draw=duo_draw,
        note="Market price = 120 − total quantity, and water costs nothing to pump. In the Nash equilibrium A stands on the top of its own curve, and so does B.",
        sliders=[("qa", "Quantity of A", 0, 80, 5, 30), ("qb", "Quantity of B", 0, 80, 5, 30)],
        challenges=[ch("A and B agreed on 30 each. A secretly pumps 40.", dict(qa=40), ["Profit of A", "Profit of B", "Joint profit"], "A gains 200, B loses 300. **Cheating pays for one and hurts the group.**"),
                    ch("B answers and also pumps 40.", dict(qb=40), ["Market price", "Profit of A", "Profit of B"], "Now both earn 1'600, less than with the agreement (1'800). But neither wants to change alone: a **Nash equilibrium**.", dict(qa=40)),
                    ch("Both pump 40. A tries 50.", dict(qa=50), ["Profit of A"], "A falls off the top of its curve. At 40/40 no one gains by moving alone.", dict(qa=40, qb=40))]),
    "labour": dict(title="Labour market", icon="👷", topic="labour", src="Ch15 slides 14–48", calc=lab_calc, draw=lab_draw,
        note="Switch to one big employer to see a monopsony.",
        sliders=[("pp", "Price of the product", .6, 1.3, .1, 1.0), ("s", "Supply: lowest wage people accept", 0, 20, 2, 10), ("mw", "Minimum wage (0 = none)", 0, 35, 1, 0), ("mono", "One big employer (monopsony)", None, None, None, False)],
        challenges=[ch("The price of the product falls from 1.0 to 0.8.", dict(pp=.8), ["Wage", "Jobs"], "Each worker's output is worth less, so labour **demand shifts left**."),
                    ch("Competitive market: the state sets a minimum wage of 25.", dict(mw=25), ["Jobs", "People looking for a job"], "Firms hire less, more people want to work: a **surplus of labour**. (Standard model. See the 🚩 page for newer research.)"),
                    ch("One big employer: the state sets a minimum wage of 18.", dict(mw=18), ["Wage", "Jobs"], "In a **monopsony** the minimum wage can raise both. The employer no longer gains by hiring few people to keep pay low.", dict(mono=True)),
                    ch("Many workers move to the region: at every wage more people want to work.", dict(s=4), ["Wage", "Jobs"], "**Supply shifts right.** More jobs at a lower wage: firms move down along their demand curve.")]),
    "loanable": dict(title="Loanable funds", icon="🏗️", topic="loanable", src="4 Finance slides 27–47", calc=loan_calc, draw=loan_draw,
        note="As in the slides: a deficit adds to demand, a surplus adds to supply.",
        sliders=[("bud", "Government budget (− deficit, + surplus)", -40, 40, 10, 0), ("prof", "Expected profit", -30, 30, 10, 0), ("sav", "Wish to save", -30, 30, 10, 0), ("rb", "Ricardo–Barro: people save for future taxes", None, None, None, False)],
        challenges=[ch("The government runs a deficit of 40.", dict(bud=-40), ["Real interest rate (%)", "Private investment"], "The state competes for the same savings: the rate rises and private investment is **crowded out**."),
                    ch("Same deficit of 40, but people save the full amount for future taxes.", dict(bud=-40, rb=True), ["Real interest rate (%)", "Private investment"], "Demand and supply shift by the same amount. **Ricardo–Barro**: no change in the rate, no crowding out."),
                    ch("Share prices boom, people feel rich and save 20 less.", dict(sav=-20), ["Real interest rate (%)", "Private investment"], "More *wealth* → less saving → **supply shifts left**."),
                    ch("Firms expect much higher profits.", dict(prof=20), ["Real interest rate (%)", "Private investment"], "**Demand shifts right**. The rate rises, but investment is still higher than before.")]),
    "moneymkt": dict(title="Money market", icon="📈", topic="moneymkt", src="Money, Interest and Inflation slides 3–28", calc=mm_calc, draw=mm_draw,
        note="The interest rate moves until people want to hold exactly the money that exists.",
        sliders=[("M", "Quantity of money", 80, 140, 5, 100), ("P", "Price level", 80, 140, 5, 100), ("y", "Real GDP", 80, 120, 5, 100), ("k", "Need for money (falls with cards and apps)", 1.2, 1.7, .05, 1.5)],
        challenges=[ch("The central bank raises the quantity of money from 100 to 120.", dict(M=120), ["Nominal interest rate (%)", "Price of a bond that pays 5 a year"], "People hold too much money and buy bonds. **Bond prices rise, the rate falls.** This is the short run."),
                    ch("Long run: money is at 120 and now the price level has risen by 20% as well.", dict(P=120), ["Nominal interest rate (%)"], "Money demand grows with the price level. The rate goes back to 5%: only the **price level** has changed in the end.", dict(M=120)),
                    ch("Almost everybody starts to pay with credit cards.", dict(k=1.3), ["Nominal interest rate (%)"], "People need to hold less money: **demand shifts left** and the rate falls."),
                    ch("A boom: real GDP rises from 100 to 115.", dict(y=115), ["Nominal interest rate (%)", "Price of a bond that pays 5 a year"], "More purchases need more money: **demand shifts right**. With a fixed supply the rate rises.")]),
    "asad": dict(title="AS–AD", icon="🌍", topic="asad", src="6 AS-AD slides 17–56", calc=as_calc, draw=as_draw,
        note="Try it: create a gap with demand, then move the money wage until real GDP is back at potential.",
        sliders=[("d", "Aggregate demand", -20, 20, 5, 0), ("w", "Money wages", -20, 20, 5, 0), ("oil", "Oil price", 0, 20, 5, 0), ("pot", "Potential GDP", 14.0, 16.0, .5, 15.0)],
        challenges=[ch("World trade collapses and exports fall.", dict(d=-20), ["Real GDP", "Price level"], "**AD shifts left** along the short-run AS curve: a recessionary gap."),
                    ch("Long run: after the collapse, money wages fall.", dict(w=-20), ["Real GDP", "Price level"], "**AS shifts right.** GDP is back at potential, at an even lower price level.", dict(d=-20)),
                    ch("The oil price jumps.", dict(oil=20), ["Real GDP", "Price level"], "**AS shifts left**: lower GDP *and* higher prices. That is **stagflation**."),
                    ch("New technology raises potential GDP from 15 to 16.", dict(pot=16.0), ["Real GDP", "Price level"], "Both AS and potential GDP move right. More output at lower prices. (In the short run demand does not fully keep up, so a gap opens.)")]),
    "multiplier": dict(title="Money multiplier", icon="🔁", topic="creation", src="3 Fed slides 16–36", calc=mult_calc, draw=None,
        note="Each round: part of the money stays in people's pockets, part stays as reserves, the rest is lent again. After a challenge, the black ticks show the situation before.",
        sliders=[("rr", "Desired reserve ratio (%)", 2, 50, 1, 10), ("cd", "Cash per 100 of deposits", 0, 60, 5, 20), ("base", "New monetary base (bn)", 10, 100, 10, 50)],
        challenges=[ch("After a crisis, banks want to hold 40% reserves instead of 10%.", dict(rr=40), ["Money multiplier", "Rise in the quantity of money"], "Less is lent in every round, so the **multiplier falls**. That happened after 2008."),
                    ch("People stop using cash (cash ratio from 20 to 0).", dict(cd=0), ["Money multiplier", "Rise in the quantity of money"], "No money leaks out of the banks, so more is lent again. The multiplier is now simply 1 ÷ 0.10 = **10**."),
                    ch("The central bank buys 80 instead of 50 of bonds.", dict(base=80), ["Money multiplier", "Rise in the quantity of money"], "The base rises one for one, money rises by a multiple. The **multiplier itself does not change**.")]),
}


def defaults(lab):
    return {**{s[0]: s[5] for s in lab["sliders"]}, **lab.get("fixed", {})}


def direction(lab, c, key):
    p0 = {**defaults(lab), **c["base"]}
    a, b = lab["calc"](p0)[key], lab["calc"]({**p0, **c["change"]})[key]
    return "stays the same" if abs(a - b) < 1e-6 else "rises" if b > a else "falls"


def lab_chart(lid, p, mode, before=None):
    lab = LABS[lid]
    if lid == "multiplier":
        return mult_chart(p, mode, before)
    return chart(lab["draw"](p), mode, lab["draw"](before) if before else None)


def question_chart(kind, a, mode):
    """Graphs inside exam questions: no result points, so nothing is given away."""
    if kind == "monopoly":
        return chart(mono_draw(a, answers=False), mode, height=360)
    w = a["p"] - 110 - 10 * (a["y"] - a["pot"])
    d = a["p"] - 110 + 10 * (a["y"] - 15)
    return chart(as_draw(dict(d=d, w=w, oil=0, pot=a["pot"]), answers=False), mode, height=360)
