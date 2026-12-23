"""Question families with fresh numbers. Every function gets a random generator and
returns one question. Typical wrong results are listed as "traps" with a diagnosis."""
FAMS = {}


def fam(fid, title, src, flag=None, extra=False):
    def deco(fn):
        FAMS[fid] = dict(id=fid, topic=fid.split(".")[0], title=title, src=src,
                         flag=flag, extra=extra, gen=fn, versions=None)
        return fn
    return deco


def num(label, a, unit="", traps=(), tol=None):
    """A number to type in. traps = [(wrong value, diagnosis, type)]"""
    a = round(float(a), 4)
    if tol is None:
        tol = max(0.011, abs(a) * 0.004)
    return dict(k="num", label=label, a=a, unit=unit, tol=tol,
                traps=[(round(float(v), 4), w, t) for v, w, t in traps])


def mc(label, right, wrong):
    return dict(k="mc", label=label,
                opts=[(right, True, "", "")] + [(t, False, w, ty) for t, w, ty in wrong])


def Q(q, fields, hint, x, table=None, graph=None):
    return dict(q=q, fields=fields, hint=hint, x=x, table=table, graph=graph)


def f(v, d=2):
    """Number for reading: 1'250 or 12.5"""
    s = f"{v:,.{d}f}".replace(",", "'")
    return s.rstrip("0").rstrip(".") if "." in s else s


# ───────────────────────── Micro ─────────────────────────
@fam("choice.slope", "Budget line in numbers", "Ch4 slides 15–19; PSet 1")
def _(r):
    px, py = r.choice([(6, 3), (8, 2), (12, 4), (10, 5), (9, 3), (15, 5)])
    n = r.choice([10, 20, 30])
    m = px * py * n // 2 if (px * py * n) % 2 == 0 else px * py * n
    gx, gy = r.choice([("pizza", "cola"), ("cinema tickets", "snacks"), ("burgers", "juices"), ("lunches", "coffees")])
    x0 = r.choice([2, 4, 5])
    y0 = (m - x0 * px) / py
    return Q(f"You have **{f(m)} francs** for {gx} (horizontal axis, {px} francs each) and {gy} (vertical axis, {py} francs each).",
             [num(f"How many {gy} can you buy at most?", m / py, "", [(m / px, f"That is the maximum number of {gx}. You divided by the wrong price.", "r")]),
              num("Slope of the budget line (as a positive number)", px / py, "",
                  [(py / px, "You turned the fraction round. Slope = price of the good on the horizontal axis ÷ price of the good on the vertical axis.", "c")]),
              num(f"You buy {x0} {gx}. How many {gy} can you still afford?", y0, "",
                  [(m / py - x0, f"You took away {x0} units one for one. Each unit on the horizontal axis costs {f(px/py)} of the other good.", "c"),
                   (m - x0 * px, "That is the money left, not the number of items. Divide by the price.", "n")])],
             "Intercept = income ÷ price of that good.",
             f"{f(m)} ÷ {py} = {f(m/py)}. Slope = {px} ÷ {py} = {f(px/py)}: each extra unit on the horizontal axis costs {f(px/py)} units of the other good. "
             f"Money left: {f(m)} − {x0}×{px} = {f(m-x0*px)}, divided by {py} = {f(y0)}.")


@fam("choice.elastic", "Adding up elasticities", "PSet 3 (demand elasticities)")
def _(r):
    ep, ey, ec = -r.choice([0.8, 1.2, 1.5, 2.0]), r.choice([0.5, 0.8, 1.2]), r.choice([0.4, 0.6, 0.9])
    dp, dy, dc = r.choice([-5, -4, 5, 10]), r.choice([2, 3, 5]), r.choice([-5, 5, 10])
    a1, a2, a3 = ep * dp, ey * dy, ec * dc
    t = a1 + a2 + a3
    return Q(f"An iced-tea maker knows three elasticities of its demand: own price **{ep}**, income **{ey}**, and the price of a rival **{ec}**.\n\n"
             f"Its own price changes by **{dp:+}%**, incomes by **{dy:+}%** and the rival's price by **{dc:+}%**.",
             [num("Effect of its own price change", a1, "%", [(-a1, "Sign slip. Own-price elasticity is negative: minus times minus is plus.", "n"),
                                                               (dp / ep, "You divided. % change in quantity = elasticity × % change in price.", "c")], .02),
              num("Total change in quantity demanded", t, "%",
                  [(-a1 + a2 + a3, "The own-price part has the wrong sign.", "n"), (a1 + a2 - a3, "The rival's price has the wrong sign. For substitutes the elasticity is positive.", "c"),
                   (a1, "That is only the first effect. Add the income and the rival's effect.", "r")], .02)],
             "Three small multiplications, then add them. Watch the signs.",
             f"{ep}×{dp:+} = {a1:+.1f}%, {ey}×{dy:+} = {a2:+.1f}%, {ec}×{dc:+} = {a3:+.1f}%. Together {t:+.1f}%.")


@fam("costs.economic", "Accounting or economic profit", "Ch5 slides 8–13; Ch6 slides 12–14; PSet 4")
def _(r):
    who, biz = r.choice([("Aline", "a bike shop"), ("Marco", "a bakery"), ("Sofia", "a yoga studio"), ("Reto", "a boat rental")])
    rev = r.choice([180, 220, 260, 300]) * 1000
    rent, staff = r.choice([20, 24, 30]) * 1000, r.choice([60, 70, 90]) * 1000
    job = r.choice([70, 80, 95]) * 1000
    cap, i = r.choice([100, 200, 300]) * 1000, r.choice([3, 4, 5])
    expl, intr = rent + staff, cap * i / 100
    acc = rev - expl
    eco = acc - job - intr
    return Q(f"{who} runs {biz}. Sales are **{f(rev)}** a year, rent **{f(rent)}** and staff **{f(staff)}**. {who} left a job that paid **{f(job)}** "
             f"and put **{f(cap)}** of own savings into the business. That money used to earn **{i}%** interest.",
             [num("Accounting profit", acc, "francs", [(eco, "That is the *economic* profit. The accountant ignores the lost salary and interest.", "c"),
                                                       (acc - cap, "The savings are not spent, they are tied up. Only the lost interest is a cost, and only for the economist.", "c")]),
              num("Economic profit", eco, "francs",
                  [(acc - job, "You forgot the interest the savings could have earned.", "k"), (acc - intr, "You forgot the salary that was given up.", "k"),
                   (acc - job - cap, "Take off the lost *interest*, not the whole amount of savings.", "c"), (acc, "That is the accounting profit. Implicit costs are missing.", "c")])],
             "First subtract what is really paid. Then ask what else was given up.",
             f"Explicit costs: {f(expl)}, so accounting profit = {f(acc)}. Implicit costs: {f(job)} salary + {f(intr)} interest = {f(job+intr)}. "
             f"Economic profit = {f(eco)}. " + ("The owner would do better elsewhere." if eco < 0 else "The business beats the next best option."))


@fam("costs.table", "From total cost to ATC and MC", "Ch5 slides 25–43; PSet 4")
def _(r):
    fc = r.choice([24, 36, 48, 60])
    a, b = r.choice([(2, 1), (4, 2), (3, 1), (6, 2)])
    tc = {q: fc + a * q + b * q * q for q in range(0, 9)}
    q = r.choice([3, 4, 5, 6])
    best = min(range(1, 9), key=lambda k: (tc[k] / k, k))
    ties = [k for k in range(1, 9) if abs(tc[k] / k - tc[best] / best) < 1e-9]
    ats = " or ".join(map(str, ties))
    fld = [num(f"Average total cost of {q} units", tc[q] / q, "", [((tc[q] - fc) / q, "That is average *variable* cost. Fixed cost belongs to the total.", "c"),
                                                                    (tc[q] - tc[q - 1], "That is marginal cost: the *extra* cost of one unit.", "c")], .02),
           num(f"Marginal cost of unit number {q}", tc[q] - tc[q - 1], "", [(tc[q] / q, "That is the average of all units, not the cost of one more.", "c"),
                                                                           (tc[q + 1] - tc[q], f"That is the cost of the *next* unit, number {q+1}.", "r")], .02)]
    if len(ties) == 1:
        fld.append(num("Efficient scale (units)", best, "", [(1, "You looked for the lowest *marginal* cost. Efficient scale is the lowest average total cost.", "c")], .01))
    return Q("The table shows the total cost of a small workshop.", fld,
             "ATC = total cost ÷ units. MC = total cost now − total cost one unit before.",
             f"ATC({q}) = {tc[q]} ÷ {q} = {f(tc[q]/q)}. MC of unit {q} = {tc[q]} − {tc[q-1]} = {tc[q]-tc[q-1]}. The lowest ATC is {f(tc[best]/best)} at {ats} units: the efficient scale.",
             table=[["Units"] + [str(k) for k in tc], ["Total cost"] + [str(v) for v in tc.values()]])


@fam("comp.profit", "Profit and decision of a price taker", "Ch6 slides 23–35")
def _(r):
    avc = r.choice([6, 8, 10, 12])
    atc = avc + r.choice([4, 5, 6])
    case = r.choice(["profit", "loss", "shut"])
    p = {"profit": atc + r.choice([2, 3]), "loss": avc + 2, "shut": avc - r.choice([1, 2])}[case]
    q = r.choice([50, 80, 100, 200])
    fc = (atc - avc) * q
    pr = (p - atc) * q
    acts = {"stay": "keep producing", "shut": "shut down for now"}
    ok = "shut" if case == "shut" else "stay"
    return Q(f"At its best output of **{q} units**, a competitive firm has average variable cost **{avc}** and average total cost **{atc}**. The market price is **{p}**.",
             [num("Profit if it produces (loss = minus)", pr, "", [((p - avc) * q, "You used AVC. Profit compares the price with average *total* cost.", "c"),
                                                                    (p - atc, "That is the profit per unit. Multiply by the quantity.", "n"), (-pr, "Check the sign: price minus cost.", "n")]),
              num("Total fixed cost", fc, "", [(atc * q, "That is the total cost. Fixed cost = (ATC − AVC) × Q.", "c"), (atc - avc, "That is fixed cost per unit.", "n")]),
              mc("In the short run it should …", acts[ok],
                 [(acts["stay" if ok == "shut" else "shut"],
                   "A loss alone is no reason to stop. The price is above AVC, so each unit still helps to pay the fixed cost." if ok == "stay"
                   else "The price does not even cover the variable cost, so every unit makes the loss bigger.", "c")])],
             "Compare the price with ATC for the profit, and with AVC for the shutdown decision.",
             f"Profit = ({p} − {atc}) × {q} = {f(pr)}. Fixed cost = ({atc} − {avc}) × {q} = {f(fc)}. "
             + (f"P < AVC: producing loses {f(-pr)}, closing loses only {f(fc)}." if case == "shut" else
                f"P ≥ AVC, so producing is better than closing, which would lose {f(fc)}." + (" In the long run it exits." if pr < 0 else "")))


@fam("comp.output", "How much to produce at a given price", "Ch6 slides 15–22")
def _(r):
    base = r.choice([4, 5, 6])
    step = r.choice([2, 3])
    mcs = [base + step * k for k in range(7)]
    n = r.choice([3, 4, 5])
    p = mcs[n - 1] + r.choice([0, 1])
    tot = sum(mcs[:n])
    return Q(f"A price taker can sell every box for **{p}**. The table shows the marginal cost of each box. There are no fixed costs.",
             [num("How many boxes should it make?", n, "", [(n + 1, "The last box costs more than it brings in.", "n"), (n - 1, "One more box still costs no more than it brings in.", "n"),
                                                             (1, "You picked the box with the biggest gain. Keep going as long as price ≥ marginal cost.", "c"), (7, "You made everything possible. Stop when MC is above the price.", "c")], .01),
              num("Profit", n * p - tot, "", [(n * p, "That is revenue. Subtract the cost of all boxes.", "n"),
                                              (n * (p - mcs[n - 1]), "You used the cost of the last box for all boxes. The earlier ones were cheaper.", "c")])],
             "Go box by box: does this one bring in at least what it costs?",
             f"MC of box {n} is {mcs[n-1]} ≤ {p}, box {n+1} would cost {mcs[n]} > {p}. Revenue {n*p} − cost {tot} = {n*p-tot}.",
             table=[["Box"] + [str(k + 1) for k in range(7)], ["Marginal cost"] + [str(m) for m in mcs]])


@fam("monopoly.table", "Monopoly from a demand table", "Chapter 11 slides 20–31; PSet 7")
def _(r):
    b = r.choice([1, 2])
    n = r.choice([3, 4, 5])
    c = r.choice([2, 4, 6])
    a = c + 2 * b * n                      # best Q would be n for P = a − bQ
    qs = list(range(0, 2 * n + 1))
    P = {q: a - b * q for q in qs}
    prof = {q: (P[q] - c) * q for q in qs}
    best = max(prof.values())
    p = P[n]
    return Q(f"A village has one ice-cream van. Each ice cream costs it **{c}** (no fixed cost). The table shows demand per hour.",
             [num("Best quantity", n, "", [(2 * n, "That is the *efficient* quantity, where price = marginal cost. The monopolist stops earlier.", "c"),
                                           (a // (2 * b), "You maximised revenue. The cost per ice cream matters too.", "c")], .01),
              num("Price it charges", p, "", [(c, "That is marginal cost. Read the price from the demand table.", "c")], .01),
              num("Profit per hour", best, "", [(p * n, "That is revenue. Subtract the costs.", "n"), (p - c, "That is the profit per ice cream.", "n")], .01)],
             "Calculate (price − cost) × quantity for each column, or compare MR with MC.",
             f"At Q = {n} the price is {p}, so profit = ({p} − {c}) × {n} = {best}. One unit more would give {prof[n+1]}, one unit less {prof[n-1]}. Efficient would be Q = {2*n}, where P = MC.",
             table=[["Quantity"] + [str(q) for q in qs], ["Price"] + [str(P[q]) for q in qs]])


@fam("monopoly.graph", "Read a monopoly graph", "Chapter 11 slides 25–38")
def _(r):
    b, n, c = r.choice([1, 2]), r.choice([10, 15, 20]), r.choice([5, 10])
    a = c + 2 * b * n
    p = a - b * n
    dwl = 0.5 * n * (p - c)
    return Q("The graph shows demand, marginal revenue and constant marginal cost of a monopoly. There are no fixed costs.",
             [num("Monopoly quantity", n, "", [(2 * n, "That is where *demand* meets MC: the efficient quantity. The monopolist uses MR = MC.", "c")], .3),
              num("Monopoly price", p, "", [(c, "You read the height where MR meets MC. Go up from there to the demand curve.", "c"), (a, "That is where demand starts, at quantity zero.", "r")], .6),
              num("Profit", (p - c) * n, "", [(p * n, "That is revenue. Subtract MC × quantity.", "n"), (dwl, "That is the area of the deadweight loss triangle.", "c")]),
              num("Deadweight loss", dwl, "", [((p - c) * n, "That is the profit rectangle. The loss is the triangle to its right.", "c"),
                                               (2 * dwl, "A triangle needs the ½.", "n")])],
             "First find where MR crosses MC. Then go up to demand.",
             f"MR = MC at Q = {n}. Demand there gives P = {p}. Profit = ({p} − {c}) × {n} = {f((p-c)*n)}. The efficient quantity is {2*n}, so the loss is ½ × ({2*n} − {n}) × ({p} − {c}) = {f(dwl)}.",
             graph=("monopoly", dict(a=a, b=b, c=c)))


@fam("moncomp.numbers", "A café today and tomorrow", "Ch12 slides 9–22; PSet 8")
def _(r):
    q = r.choice([100, 120, 150])
    mcst = r.choice([3, 4])
    atc = mcst + r.choice([2, 3])
    good = r.random() < .5
    p = atc + (r.choice([1, 2]) if good else -1)
    pr = (p - atc) * q
    right, wrong = ("Some rivals open; its demand shifts left", "Some rivals close; its demand shifts right")
    if not good:
        right, wrong = wrong, right
    return Q(f"A café in monopolistic competition sells its best quantity of **{q}** cups at **{p}**. Average total cost is **{atc}**, marginal cost **{mcst}**.",
             [num("Profit now (loss = minus)", pr, "", [((p - mcst) * q, "You used marginal cost. Profit compares price with average *total* cost.", "c"), (-pr, "Check the sign.", "n")]),
              num("Mark-up over marginal cost", p - mcst, "", [(p - atc, "That is profit per cup. The mark-up is price minus *marginal* cost.", "c")], .02),
              mc("What happens over time?", right, [(wrong, "Profit attracts firms, losses drive them out. You have the reaction the wrong way round.", "c"),
                                                      ("Nothing, the market is in long-run equilibrium", "Long-run equilibrium needs zero profit, so P = ATC.", "c")]),
              num("Economic profit in the long run", 0, "", [(pr, "Entry and exit do not stop until profit is zero.", "c")], .01)],
             "Profit uses ATC, the mark-up uses MC.",
             f"Profit = ({p} − {atc}) × {q} = {f(pr)}. Mark-up = {p} − {mcst} = {p-mcst}. "
             + ("Profit attracts entry" if good else "Losses cause exit") + " until P = ATC and profit is zero. The mark-up over MC stays.")


@fam("oligo.duopoly", "Competition, duopoly, monopoly in one table", "Ch13 slides 7–20; PSet 8")
def _(r):
    k = r.choice([10, 20, 30])            # step
    s = r.choice([1, 2, 5])               # price step
    P = {q: s * (12 - i) for i, q in enumerate(range(0, 13 * k, k))}
    good, two = r.choice([("spring water", "Two farmers"), ("honey", "Two beekeepers"), ("firewood", "Two foresters")])
    qc, qm, qd = 12 * k, 6 * k, 8 * k
    return Q(f"{two} sell the same {good}. Producing it costs **nothing extra** (MC = 0). The table shows market demand.",
             [num("Total quantity in perfect competition", qc, "", [(qm, "That is the monopoly quantity. Competition goes on until P = MC = 0.", "c")], .5),
              num("Total quantity if they act as one monopoly", qm, "", [(qc, "That is competition. A monopoly looks for the highest price × quantity.", "c"), (qd, "That is the duopoly result.", "c")], .5),
              num("Total quantity in the Nash equilibrium", qd, "", [(qm, "They could agree on that, but each would gain by producing more.", "c"), (qc, "They stop before the price reaches zero.", "c"),
                                                                      (qd / 2, "That is one seller's share. The question asks for both together.", "r")], .5),
              num("Profit of each seller in the Nash equilibrium", P[qd] * qd / 2, "", [(P[qd] * qd, "That is both together. Divide by two.", "r"), (P[qm] * qm / 2, "That is each one's profit if they collude.", "c")])],
             "With MC = 0, profit = price × quantity. For the Nash equilibrium, test: would one seller gain by adding one more step?",
             f"Competition: P = 0 at {qc}. Monopoly: highest revenue at {qm} (price {P[qm]}). Nash: each sells {qd//2}, total {qd}, price {P[qd]}, profit {f(P[qd]*qd/2)} each. "
             f"One step more would give {f(P[qd+k]*(qd//2+k))}, so nobody moves. Shortcut with straight demand and MC = 0: duopoly = ⅔ of the competitive quantity.",
             table=[["Quantity"] + [str(q) for q in P], ["Price"] + [str(v) for v in P.values()]])


@fam("oligo.cheat", "What does cheating bring?", "Ch13 slides 13–18")
def _(r):
    k, s = r.choice([10, 20, 30]), r.choice([1, 2, 3, 4, 5])
    each = 3 * k
    pm = s * 6
    pn = s * 5
    return Q(f"Two sellers with MC = 0 agree to sell **{each}** units each at a price of **{pm}**. Every extra **{k}** units on the market push the price down by **{s}**. "
             f"Seller A secretly sells **{each+k}** instead.",
             [num("Profit of each seller if both keep the deal", pm * each, "", [(2 * pm * each, "That is the profit of both together.", "r")]),
              num("Profit of A after cheating", pn * (each + k), "", [(pm * (each + k), "The price does not stay the same: the extra units push it down.", "c"), (pn * each, "A sells more units than before.", "n")]),
              num("Profit of the honest seller B", pn * each, "", [(pm * each, "B also gets the lower market price.", "c")])],
             "Find the new market price first. Both sellers get it.",
             f"Before: {pm} × {each} = {pm*each} each. New price {pn}. A: {pn} × {each+k} = {pn*(each+k)}, B: {pn} × {each} = {pn*each}. "
             f"A gains, B loses, and together they earn less. That is why cartels are unstable.")


@fam("oligo.payoff", "Find the equilibrium in a payoff table", "Ch13 slides 25–39")
def _(r):
    # prisoners' dilemma or a game without one, always solvable by dominance
    A, B = r.choice([("SkyJet", "AirGo"), ("Migra", "Copo"), ("Alpina", "Rivella Sun")])
    w, x, y, z = 20, 12, 6, 2
    d = r.choice([0, 1, 3])
    w, x, y, z = w + d, x + d, y + d, z + d
    pd = r.random() < .6
    if pd:   # advertise dominant, both lose compared with no advertising
        cell = {("Ad", "Ad"): (y, y), ("Ad", "No"): (w, z), ("No", "Ad"): (z, w), ("No", "No"): (x, x)}
        ne, better = "both advertise", True
    else:    # advertising grows the market: dominant and best
        cell = {("Ad", "Ad"): (w, w), ("Ad", "No"): (x, y), ("No", "Ad"): (y, x), ("No", "No"): (z, z)}
        ne, better = "both advertise", False
    g = lambda a, b: f"{cell[(a,b)][0]}, {cell[(a,b)][1]}"
    fld = [num(f"{A}'s profit if it advertises and {B} does not", cell[("Ad", "No")][0], "", [(cell[("Ad", "No")][1], f"That is {B}'s profit. The first number belongs to {A}.", "r"),
                                                                                                   (cell[("No", "Ad")][0], "You read the wrong cell.", "r")], .01),
           mc("The Nash equilibrium is …", ne,
              [("nobody advertises", "Check it: one firm alone could do better by advertising. So it is not stable.", "c"),
               ("only one firm advertises", "The other firm would want to change its choice.", "c")]),
           mc("Is it a prisoners' dilemma?", "Yes" if better else "No",
              [("No" if better else "Yes", "Compare the equilibrium with 'nobody advertises': " + ("both would earn more there, but it is not stable." if better else "the equilibrium is already best for both."), "c")])]
    return Q(f"Two firms decide at the same time whether to advertise. Each cell shows profit of **{A}**, then **{B}**.", fld,
             "For each firm: what is best if the other advertises? And if the other does not?",
             f"Advertising is better for each firm whatever the other does, so both advertise. "
             + ("Together they would earn more without adverts: a prisoners' dilemma." if better else "Here that is also the best result for both, so there is no dilemma."),
             table=[["", f"{B}: advertise", f"{B}: no adverts"], [f"{A}: advertise", g("Ad", "Ad"), g("Ad", "No")], [f"{A}: no adverts", g("No", "Ad"), g("No", "No")]])


@fam("contest.numbers", "Can a hit-and-run firm break even?", "Ch14 slides 13–15")
def _(r):
    yrs = r.choice([4, 5])
    dep = r.choice([30, 40, 50, 60])
    vc = r.choice([5, 10, 15])
    mach = yrs * dep
    resale = mach - dep
    return Q(f"To make one unit a year you need a machine for **{mach}** that lasts **{yrs} years** and loses the same value every year. Variable cost is **{vc}** a unit. "
             f"After one year you can sell the machine for exactly what it is still worth.",
             [num("Resale value after one year", resale, "", [(dep, "That is what it *lost* in the year.", "r")], .01),
              num("Price for a normal (zero economic) profit", vc + dep, "", [(vc, "That covers only the variable cost.", "c"), (vc + mach, "You charged the whole machine to one year. It can be sold again.", "c")], .01),
              mc("Is the machine a barrier to entry here?", "No, its cost can be recovered", [("Yes, because it is a fixed cost", "Fixed is not the point. Sunk is.", "c")])],
             "The yearly fixed cost is what the machine loses in value.",
             f"It loses {mach} ÷ {yrs} = {dep} a year, so it sells for {resale}. Price = {vc} + {dep} = {vc+dep}. The money comes back, so the cost is fixed but not sunk.")


@fam("labour.vmpl", "How many workers?", "Ch15 slides 10–18; PSet 9")
def _(r):
    top = r.choice([9, 10, 12])
    mpl = [top - k for k in range(8)]
    p = r.choice([2, 3, 4, 5])
    n = r.choice([3, 4, 5, 6])
    w = p * mpl[n - 1] - r.choice([0, 1])
    p2 = p + 1
    n2 = sum(1 for m in mpl if m * p2 >= w)
    rise = n2 > n
    return Q(f"A bakery sells bread for **{p}** a loaf. A worker costs **{w}** an hour. The table shows how many extra loaves each worker adds per hour.",
             [num(f"Value of the marginal product of worker {n}", p * mpl[n - 1], "", [(mpl[n - 1], "That is loaves, not money. Multiply by the price.", "c")], .01),
              num("How many workers should it hire?", n, "", [(n + 1, "The last worker costs more than the loaves bring in.", "n"), (n - 1, "One more worker still pays for himself or herself.", "n"),
                                                              (1, "You took the most productive worker only. Hire as long as VMPL ≥ wage.", "c")], .01),
              num(f"The price of bread rises to {p2}. How many workers now?", n2, "", [(n, "The higher price raises every worker's VMPL, so check again.", "c")] if rise else [], .01)],
             "VMPL = price × marginal product. Compare it with the wage, worker by worker.",
             f"VMPL of worker {n}: {p} × {mpl[n-1]} = {p*mpl[n-1]} ≥ {w}; of worker {n+1}: {p*mpl[n]} < {w}. So {n} workers. At a price of {p2} labour demand *shifts right*, and {n2} workers have VMPL ≥ {w}.",
             table=[["Worker"] + [str(k + 1) for k in range(8)], ["Extra loaves (MPL)"] + [str(m) for m in mpl]])


# ───────────────────────── Macro ─────────────────────────
@fam("gdp.real", "Nominal GDP, real GDP, deflator", "GDP slides 24–28")
def _(r):
    a, b = r.choice([("apples", "bread"), ("salad", "dressing"), ("cheese", "wine"), ("bikes", "helmets")])
    p1, q1 = [r.choice([2, 3, 4]), r.choice([5, 6, 8])], [r.choice([100, 120, 150]), r.choice([40, 50, 60])]
    p2, q2 = [p1[0] + 1, p1[1] + r.choice([1, 2])], [q1[0] + r.choice([10, 20, 30]), q1[1] + r.choice([5, 10])]
    n1 = p1[0] * q1[0] + p1[1] * q1[1]
    n2 = p2[0] * q2[0] + p2[1] * q2[1]
    r2 = p1[0] * q2[0] + p1[1] * q2[1]
    d = n2 / r2 * 100
    mix = p2[0] * q1[0] + p2[1] * q1[1]
    return Q("An economy makes two goods. Year 1 is the base year.",
             [num("Nominal GDP in year 2", n2, "", [(r2, "You used base-year prices. That gives *real* GDP.", "c"), (mix, "You used the quantities of year 1.", "r")]),
              num("Real GDP in year 2", r2, "", [(n2, "You used the prices of year 2. That is *nominal* GDP.", "c"), (n1, "That is GDP in year 1.", "r"), (mix, "Mixed up: real GDP = *new* quantities × *old* prices.", "c")]),
              num("GDP deflator in year 2 (one decimal)", d, "", [(r2 / n2 * 100, "Upside down. Deflator = nominal ÷ real × 100.", "c"), (n2 / n1 * 100, "You divided by last year's GDP. That mixes price and quantity changes.", "c"), (d - 100, "That is the price increase in %. The index itself starts at 100.", "r")], .15)],
             "Nominal: this year's prices. Real: base-year prices. Always this year's quantities.",
             f"Nominal: {p2[0]}×{q2[0]} + {p2[1]}×{q2[1]} = {f(n2)}. Real: {p1[0]}×{q2[0]} + {p1[1]}×{q2[1]} = {f(r2)}. Deflator = {f(n2)} ÷ {f(r2)} × 100 = {d:.1f}.",
             table=[["", f"Price of {a}", f"Quantity of {a}", f"Price of {b}", f"Quantity of {b}"], ["Year 1", p1[0], q1[0], p1[1], q1[1]], ["Year 2", p2[0], q2[0], p2[1], q2[1]]])


@fam("gdp.expend", "Add up GDP without the traps", "GDP slides 20–22, 33; class note on imports")
def _(r):
    c, i, inv, g, t, ex, im = r.choice([400, 420, 450]), r.choice([90, 100, 120]), r.choice([5, 10, 15]), r.choice([80, 90, 110]), r.choice([40, 50, 60]), r.choice([200, 220, 250]), r.choice([160, 170, 185])
    y = c + i + inv + g + ex - im
    return Q("Calculate GDP with the expenditure approach (in billions).",
             [num("Net exports", ex - im, "bn", [(im - ex, "Exports minus imports, not the other way round.", "n"), (ex + im, "Imports are subtracted.", "c")], .01),
              num("GDP", y, "bn", [(y + t, "You counted the pensions. They are transfers: nothing is produced in return.", "c"), (y - inv, "You left out the extra stock. Unsold new goods count as investment.", "k"),
                                   (y + 2 * im, "You added imports. They are already inside C, I and G and must come out.", "c"), (y + im, "You forgot to subtract imports.", "k"), (y - ex, "Exports are missing.", "n"),
                                   (y + t - inv, "Two things to fix: pensions do not count, extra stock does.", "c")], .01)],
             "One line in this table does not belong in GDP.",
             f"{c} + {i} + {inv} + {g} + ({ex} − {im}) = {y}. The {t} of state pensions are a transfer. Extra stock is part of investment.",
             table=[["Item", "bn"], ["Household consumption", c], ["Machines and new buildings", i], ["Rise in firms' unsold stock", inv], ["Government purchases", g], ["State pensions paid", t], ["Exports", ex], ["Imports", im]])


@fam("gdp.value", "Value added step by step", "GDP slide 31 (three methods)")
def _(r):
    who = r.choice([("Farmer", "Mill", "Bakery", "bread"), ("Forest owner", "Sawmill", "Carpenter", "tables"), ("Sheep farm", "Weaver", "Tailor", "coats")])
    a = r.choice([40, 50, 60])
    b = a + r.choice([30, 50, 70])
    c = b + r.choice([20, 40, 60])
    return Q(f"The {who[0].lower()} sells its output for **{a}** to the {who[1].lower()}. The {who[1].lower()} sells for **{b}** to the {who[2].lower()}, who sells {who[3]} for **{c}** to households. The first one buys no inputs.",
             [num(f"Value added of the {who[1].lower()}", b - a, "", [(b, "That is its sales. Take off what it bought.", "c")], .01),
              num("GDP from this chain", c, "", [(a + b + c, "You added all sales. The early stages are counted two or three times.", "c"), (c - b, "That is only the last firm's value added.", "r")], .01)],
             "Value added = own sales − inputs bought from others.",
             f"Value added: {a} + {b-a} + {c-b} = {c}. That equals the final price, and it equals all incomes earned along the chain.")


@fam("gdp.chain", "Chain-linked growth", "chain_GDP worked example; GDP Chain linking")
def _(r):
    s1 = r.choice([40, 50, 60])
    g1, g2 = r.choice([20, 30, 25]), r.choice([-10, -5, 2, 4])
    base = r.choice([200, 400, 500])
    g = (s1 * g1 + (100 - s1) * g2) / 100
    return Q(f"Computers make up **{s1}%** of this year's spending, trucks **{100-s1}%**. The *quantity* of computers grew by **{g1}%**, the quantity of trucks changed by **{g2:+}%**. "
             f"Last year's chain-linked total was **{base}**.",
             [num("Average growth rate", g, "%", [((g1 + g2) / 2, "That is the simple average. Weight each growth rate by its share of spending.", "c") if s1 != 50 else (g1 + g2, "Add the *weighted* rates.", "c"),
                                                 (g1 + g2, "You added the rates without weights.", "c")], .06),
              num("This year's chain-linked total", base * (1 + g / 100), "", [(base + g, "You added the percentage as if it were an amount.", "n"), (base * g / 100, "That is only the increase.", "r")], .3)],
             "Share × growth for each good, then add.",
             f"{s1/100:g} × {g1} + {(100-s1)/100:g} × {g2} = {g:.1f}%. New total = {base} × {1+g/100:.3f} = {f(base*(1+g/100))}. The weights are updated every year, so cheap computers do not get too much weight.")


@fam("gdp.avgprice", "Chain linking with average prices", "Method of an example exam")
def _(r):
    p1, p2 = r.choice([(5, 6), (4, 5), (3, 4)]), r.choice([(2, 2.5), (2, 3), (1, 1.5)])
    q = (r.choice([300, 400, 450]), r.choice([100, 200]))
    m1, m2 = sum(p1) / 2, sum(p2) / 2
    v = m1 * q[0] + m2 * q[1]
    return Q(f"In one exam, chain-linked GDP was worked out with the **average of both years' prices** and the quantities of year 2. "
             f"Good A cost {p1[0]} in year 1 and {p1[1]} in year 2. Good B cost {p2[0]} and {p2[1]}. Year 2 produced {q[0]} of A and {q[1]} of B.",
             [num("Average price of A", m1, "", [(sum(p1), "Divide by two.", "n")], .01),
              num("Chain-linked GDP of year 2", v, "", [(p1[0] * q[0] + p2[0] * q[1], "Those are the prices of year 1 only: ordinary real GDP.", "c"), (p1[1] * q[0] + p2[1] * q[1], "Those are the prices of year 2 only: nominal GDP.", "c")])],
             "Average the two prices of each good first.",
             f"A: {m1} × {q[0]} = {f(m1*q[0])}, B: {m2} × {q[1]} = {f(m2*q[1])}, together {f(v)}. It lies between the result with old and with new prices.")


@fam("prices.cpi", "Build a CPI from a basket", "Cost of living slides 6–9")
def _(r):
    qa, qb = r.choice([4, 5, 10]), r.choice([2, 3, 4])
    a, b = r.choice([("coffees", "sandwiches"), ("salads", "burgers"), ("bus tickets", "films")])
    pa = [r.choice([2, 3, 4])]
    pb = [r.choice([5, 6, 8])]
    pa += [pa[0] + 1, pa[0] + 2]
    pb += [pb[0] + 1, pb[0] + r.choice([2, 3])]
    c = [qa * pa[k] + qb * pb[k] for k in range(3)]
    i2, i3 = c[1] / c[0] * 100, c[2] / c[0] * 100
    inf = (i3 / i2 - 1) * 100
    return Q(f"The basket is **{qa} {a}** and **{qb} {b}**. Year 1 is the base year.",
             [num("CPI in year 2 (one decimal)", i2, "", [(c[1], "That is the cost of the basket in francs. Divide by the base-year cost and multiply by 100.", "c"),
                                                          (c[0] / c[1] * 100, "Upside down. This year on top, base year below.", "n"), (i2 - 100, "That is the inflation rate. The index is 100 higher.", "r")], .15),
              num("Inflation from year 2 to year 3 (one decimal)", inf, "%", [(i3 - i2, "You subtracted index points. Divide by the index of year 2.", "c"),
                                                                             (i3 - 100, "That is the price rise since the *base year*, over two years.", "r")], .15)],
             "First the cost of the basket in each year. Keep the quantities fixed.",
             f"Basket: {c[0]}, {c[1]}, {c[2]}. CPI: 100, {i2:.1f}, {i3:.1f}. Inflation = ({i3:.1f} − {i2:.1f}) ÷ {i2:.1f} = {inf:.1f}%.",
             table=[["", f"Price of {a}", f"Price of {b}"]] + [[f"Year {k+1}", pa[k], pb[k]] for k in range(3)])


@fam("prices.convert", "Money of different years", "Cost of living slides 26–28")
def _(r):
    old, i1, i2 = r.choice([2, 20, 400, 3000]), r.choice([40, 50, 80]), r.choice([100, 120, 160])
    v = old * i2 / i1
    act = round(v * r.choice([1.2, 1.5, .8]), 2)
    what, yr = {2: ("A cinema ticket", 1985), 20: ("A pair of shoes", 1980), 400: ("The monthly rent of a room", 1985), 3000: ("A monthly salary", 1980)}[old]
    dear = act > v
    return Q(f"{what} was **{f(old)}** francs in {yr}, when the price index was **{i1}**. Today the index is **{i2}** and the actual amount is **{f(act)}**.",
             [num("The old amount in today's money", v, "francs", [(old * i1 / i2, "Upside down: the index of the year you want goes on top.", "n"), (old + i2 - i1, "Index points are not francs. Use the ratio.", "c")]),
              mc("In real terms, the amount today is …", "higher than before" if dear else "lower than before",
                 [("lower than before" if dear else "higher than before", "Compare today's amount with the converted one, not with the old number.", "c"), ("the same as before", "Only if today's amount equalled the converted one.", "n")])],
             "Multiply by (index now ÷ index then).",
             f"{f(old)} × {i2} ÷ {i1} = {f(v)}. Today it is {f(act)}, so in real terms it is {'higher' if dear else 'lower'}.")


@fam("prices.real", "Real interest and surprise inflation", "Cost of living slides 29–30; Money & inflation slide 53", flag="lender")
def _(r):
    e, m = r.choice([2, 3, 4, 5]), r.choice([1, 2, 3])
    act = r.choice([x for x in (0, 1, 2, 3, 6, 7, 8) if x != e and (e, m, x) != (5, 2, 3)])
    R = e + m
    win = "the lender" if act < e else "the borrower"
    lose = "the borrower" if act < e else "the lender"
    return Q(f"A bank expects **{e}%** inflation, wants a real return of **{m}%** and lends at a fixed rate. Inflation turns out to be **{act}%**. (Use the simple approximation.)",
             [num("Nominal interest rate it charges", R, "%", [(m, "That is the *real* rate it wants. Add the expected inflation.", "c"), (abs(e - m), "Add expected inflation, do not subtract it.", "c"), (m + act, "It cannot know actual inflation in advance. It uses the *expected* rate.", "r")], .01),
              num("Real rate it actually earns", R - act, "%", [(R + act, "Inflation *reduces* the real return.", "c"), (R, "That is the nominal rate.", "c"), (act - R, "Sign: nominal minus inflation.", "n")], .01),
              mc("Who is better off than planned?", win, [(lose, "Compare the actual real rate with the planned one: " + ("it is higher, which is good for whoever *receives* it." if act < e else "it is lower, which is good for whoever *pays* it."), "c"),
                                                              ("nobody, the rate is fixed", "The nominal rate is fixed, but the real rate changed.", "c")])],
             "Nominal = real + expected inflation. Afterwards: real = nominal − actual inflation.",
             f"Rate: {m} + {e} = {R}%. Real return: {R} − {act} = {R-act}% instead of {m}%. So {win} gains and {lose} loses.")


@fam("unemp.rate", "Unemployment rate and participation", "Unemployment slides 8–12")
def _(r):
    L = r.choice([40, 50, 80, 100, 120])
    un = r.choice([2, 3, 4, 5, 6])
    ina = r.choice([20, 25, 30, 40])
    pop = L + ina
    rate, part = un / L * 100, L / pop * 100
    emp = L - un
    return Q(f"A country has **{pop} million** adults. **{ina} million** are inactive (students, carers, retired) and **{un} million** are unemployed.",
             [num("Labour force", L, "million", [(pop, "That includes the inactive people.", "c"), (emp, "Those are only the *employed*. The unemployed belong to the labour force.", "c"), (pop - un, "You took away the unemployed instead of the inactive.", "r")], .01),
              num("Unemployment rate (one decimal)", rate, "%", [(un / pop * 100, "You divided by all adults. Take out the inactive first.", "c"), (un / emp * 100, "You divided by the employed. The labour force includes the unemployed.", "c"),
                                                                 (un / 100 * L, "Divide, do not multiply.", "n")], .06),
              num("Participation rate (one decimal)", part, "%", [(emp / pop * 100, "That is the *employment* rate. Participation includes the unemployed.", "c"), (ina / pop * 100, "That is the inactive share.", "r")], .06)],
             "Who is in the labour force? Start there.",
             f"Labour force = {pop} − {ina} = {L}. Unemployment rate = {un} ÷ {L} = {rate:.1f}%. Participation = {L} ÷ {pop} = {part:.1f}%.")


@fam("money.m1m2", "Calculate M1 and M2", "1 The Monetary System slide 10; quiz Monetary Policy 1–2")
def _(r):
    cur, chk, sav, tim, mmf = r.choice([200, 250, 300]), r.choice([350, 400, 500]), r.choice([900, 1000]), r.choice([500, 600]), r.choice([300, 400])
    vault, cc = r.choice([20, 40, 60]), r.choice([80, 150])
    m1 = cur + chk
    m2 = m1 + sav + tim + mmf
    return Q("Use the table (in billions) to find the two measures of money.",
             [num("M1", m1, "bn", [(m1 + vault, "Cash in the bank's vault does not count. Only money held by the public does.", "c"), (m1 + cc, "Credit card balances are loans, not money.", "c"), (cur, "Checkable deposits are missing: you can pay with them directly.", "k"),
                                   (m1 + sav, "Savings deposits belong to M2.", "c"), (m1 + cc + vault, "Neither vault cash nor credit card balances are in M1.", "c")], .01),
              num("M2", m2, "bn", [(m2 - m1, "M2 *includes* M1.", "c"), (m2 + cc, "Credit card balances are not in M2.", "c"), (m2 + vault, "Vault cash is not in M2.", "c"), (m2 + cc + vault, "Leave out vault cash and credit card balances.", "c"), (m2 - mmf, "Money market funds belong to M2.", "k"), (m2 - tim, "Small time deposits belong to M2.", "k")], .01)],
             "Two lines in the table are not money at all.",
             f"M1 = {cur} + {chk} = {m1}. M2 = {m1} + {sav} + {tim} + {mmf} = {m2}. Vault cash and credit card balances are not counted.",
             table=[["Item", "bn"], ["Currency held by the public", cur], ["Checkable deposits", chk], ["Savings deposits", sav], ["Small time deposits", tim], ["Money market funds", mmf], ["Cash in bank vaults", vault], ["Credit card balances", cc]])


@fam("central.tender", "ECB tender with partial allotment", "2 ECB and SNB slide 14")
def _(r):
    bids = r.sample([20, 30, 40, 50, 60, 70, 80], 3)
    s = sum(bids)
    pct = r.choice([50, 60, 75, 80])
    amt = s * pct / 100
    return Q(f"The ECB offers **{f(amt)} million** in a fixed-rate tender. Three banks bid **{bids[0]}**, **{bids[1]}** and **{bids[2]} million**.",
             [num("Percentage of allotment", pct, "%", [(100 / 3, "Banks do not get equal parts. Everybody gets the same *percentage* of the bid.", "c"), (s / amt * 100, "Upside down: offer ÷ total bids.", "n")], .1),
              num(f"Amount for bank 1 (bid {bids[0]})", bids[0] * pct / 100, "million", [(amt / 3, "Not equal parts. Use the percentage on its bid.", "c"), (bids[0], "That would be *full* allotment.", "c")], .06)],
             "Offer ÷ sum of all bids.",
             f"{f(amt)} ÷ {s} = {pct}%. Bank 1 gets {pct}% of {bids[0]} = {f(bids[0]*pct/100)}. With full allotment it would get {bids[0]}.")


@fam("creation.excess", "Desired and excess reserves", "3 Fed slides 18–29")
def _(r):
    D, rr = r.choice([200, 400, 500, 800]), r.choice([4, 5, 8, 10])
    des = D * rr / 100
    res = des + r.choice([10, 20, 30])
    dep = r.choice([1000, 2000, 3000, 4000])
    return Q(f"A bank has deposits of **{D} million** and reserves of **{f(res)} million**. It wants to keep **{rr}%** of deposits as reserves.",
             [num("Excess reserves", res - des, "million", [(des, "Those are the *desired* reserves. Excess = actual − desired.", "r"), (res, "Those are all reserves.", "c"), (D - res, "That is deposits minus reserves.", "c")], .02),
              num(f"A customer pays in {f(dep)} francs. How much of *this* deposit can the bank lend?", dep * (1 - rr / 100), "francs",
                  [(dep * rr / 100, "That is what it *keeps*.", "r"), (dep * 100 / rr, "That is what the *whole banking system* can create in total. One bank lends only its excess reserves.", "c"), (dep, "It wants to keep a part as reserves.", "c")])],
             "Desired reserves = ratio × deposits.",
             f"Desired: {rr}% of {D} = {f(des)}. Excess: {f(res)} − {f(des)} = {f(res-des)}. From {f(dep)} it keeps {f(dep*rr/100)} and lends {f(dep*(1-rr/100))}.")


@fam("creation.multiplier", "Money multiplier with and without cash", "3 Fed slides 27–32")
def _(r):
    rr, cd = r.choice([5, 10, 20]), r.choice([20, 40, 50])
    b = r.choice([10, 20, 50])
    simple, full = 100 / rr, (1 + cd / 100) / (rr / 100 + cd / 100)
    return Q(f"Banks keep **{rr}%** of deposits as reserves. The central bank raises the monetary base by **{b} billion**.",
             [num("Multiplier if nobody holds extra cash", simple, "", [(rr, "The multiplier is 1 ÷ the ratio, not the ratio itself.", "c"), (100 / (100 - rr), "Divide by the reserve ratio, not by the part that is lent.", "c")], .02),
              num(f"Multiplier if people hold {cd}% as much cash as deposits (two decimals)", full, "",
                  [(1 / (rr / 100 + cd / 100), "The top is 1 + C/D, not 1.", "k"), (simple, "Cash that leaves the banks cannot be lent again. Use the full formula.", "c")], .012),
              num("Rise in the quantity of money in the second case (bn)", b * full, "bn", [(b * simple, "That uses the multiplier without cash.", "r"), (b, "That is the rise of the *base*.", "c")], max(.12, b * .012))],
             "Simple: 1 ÷ R/D. Full: (1 + C/D) ÷ (R/D + C/D).",
             f"Simple: 1 ÷ {rr/100:g} = {f(simple)}. Full: {1+cd/100:g} ÷ ({rr/100:g} + {cd/100:g}) = {full:.2f}. Money rises by {b} × {full:.2f} ≈ {b*full:.1f} bn. The cash drain makes the multiplier smaller.")


@fam("loanable.capital", "Gross and net investment", "4 Finance slides 4–6; quiz Saving 1")
def _(r):
    k0, g, d = r.choice([20, 30, 50]), r.choice([10, 15, 18]), r.choice([4, 6, 8])
    return Q(f"A firm starts the year with machines worth **{k0} million**. It buys new machines for **{g} million**. At the end of the year its machines are worth **{k0+g-d} million**.",
             [num("Net investment", g - d, "million", [(g, "That is *gross* investment. Take off what was lost.", "c"), (k0 + g - d, "That is the capital stock at the end.", "r")], .01),
              num("Depreciation", d, "million", [(g - d, "That is net investment.", "r")], .01)],
             "Net investment = change in the capital stock.",
             f"Net = {k0+g-d} − {k0} = {g-d}. Gross = {g}, so depreciation = {g} − {g-d} = {d}.")


@fam("loanable.table", "Equilibrium with a government budget", "4 Finance slides 37, 41–44; quiz Saving 2 Q16")
def _(r):
    base = r.choice([20, 30, 40])
    sur = r.choice([-20, -10, 10, 20])
    G = r.choice([40, 60])
    T = G + sur
    rates = [2, 3, 4, 5, 6, 7, 8]
    S = {k: base + 10 * (k - 2) for k in rates}
    I = {k: base + 60 - 10 * (k - 2) for k in rates}          # private equilibrium at 5%
    eq = 5 - sur // 20 if sur % 20 == 0 else 5 - sur / 20
    qi = base + 60 - 10 * (eq - 2)
    kind = "surplus" if sur > 0 else "deficit"
    other = "deficit" if sur > 0 else "surplus"
    ft = [mc("The government has a budget …", kind, [(other, "Compare net taxes with spending: taxes above spending is a surplus.", "n")]),
          num("Real interest rate at equilibrium", eq, "%", [(5, "That is the equilibrium *without* the government.", "c"), (5 + sur / 20, "You moved the rate the wrong way. " + ("A surplus adds supply and lowers it." if sur > 0 else "A deficit takes funds away and raises it."), "c")], .01),
          num("Private investment at equilibrium", qi, "bn", [(base + 30, "That is investment without the government.", "c"), (base + 10 * (eq - 2), "That is private *saving* at this rate.", "r")], .1)]
    return Q(f"The table shows investment and private saving (bn). Net taxes are **{T}** and government spending is **{G}**. The economy is closed and there is no Ricardo–Barro effect. (Between two rows, the values change evenly.)",
             ft, "Supply = private saving + (net taxes − spending). Where does it equal investment?",
             f"Budget: {T} − {G} = {sur:+}. Investment = private saving {'+' if sur>0 else '−'} {abs(sur)} at {f(eq)}%, where investment is {f(qi)}. "
             + ("A surplus lowers the rate and helps investment." if sur > 0 else "The deficit raises the rate above 5% and crowds out investment."),
             table=[["Real rate (%)"] + [str(k) for k in rates], ["Investment"] + [str(I[k]) for k in rates], ["Private saving"] + [str(S[k]) for k in rates]])


@fam("loanable.bond", "Price and yield", "4 Finance slides 23–24; quiz Saving 1")
def _(r):
    c, y = r.choice([6, 8, 12, 20]), r.choice([4, 5, 8, 10])
    p = c / y * 100
    y2 = r.choice([v for v in (2, 4, 5, 8, 10) if v != y])
    p2 = c / y2 * 100
    return Q(f"A security pays **{c} francs** every year. Its price is **{f(p)} francs**. (Yield = yearly payment ÷ price.)",
             [num("Yield", y, "%", [(c, "Those are the francs it pays. Divide by the price.", "c"), (p / c, "Upside down: payment ÷ price.", "n"), (y / 100, "Right number, but the answer is asked in %.", "n")], .02),
              num(f"The price changes to {f(p2)}. New yield?", y2, "%", [(y * p2 / p, "Price and yield move in *opposite* directions.", "c"), (y, "The payment is fixed, but the yield depends on the price.", "c")], .02)],
             "The payment never changes. Only the price does.",
             f"{c} ÷ {f(p)} = {y}%. At the new price: {c} ÷ {f(p2)} = {y2}%. Price {'up' if p2>p else 'down'}, yield {'down' if p2>p else 'up'}.")


@fam("loanable.gov", "Public and national saving", "4 Finance slides 41–44", flag="deficit")
def _(r):
    S, T, d, sgn = r.choice([240, 250, 300]), r.choice([200, 260, 270]), r.choice([20, 30, 40]), r.choice([-1, 1])
    G = T - sgn * d
    nat = S + sgn * d
    return Q(f"Closed economy (bn): private saving **{S}**, net taxes **{T}**, government spending **{G}**.",
             [num("Government saving (deficit = minus)", sgn * d, "bn", [(-sgn * d, "Net taxes minus spending, not the other way round.", "n"), (T, "Spending has to be subtracted.", "c")], .01),
              num("National saving", nat, "bn", [(S - sgn * d, "A deficit *reduces* national saving, a surplus adds to it.", "c"), (S, "That is private saving only.", "c"), (S + T, "Net taxes are not all saved. The state spends most of them.", "c")], .01),
              num("Investment that can be financed", nat, "bn", [(S, "The state also takes part in this market.", "c")], .01)],
             "Government saving = net taxes − spending. In a closed economy investment = national saving.",
             f"{T} − {G} = {sgn*d:+}. National saving = {S} {'+' if sgn>0 else '−'} {d} = {nat} = investment. "
             + ("" if sgn > 0 else f"The slides draw the same thing differently: total *demand* for funds = investment {nat} + deficit {d} = {S}, which equals private saving."))


@fam("moneymkt.mvpy", "Equation of exchange", "Money & Interest slides 30–32")
def _(r):
    V, P, Y = r.choice([2, 4, 5]), r.choice([1.5, 2, 2.5]), r.choice([200, 400, 600, 800])
    M = P * Y / V
    ask = r.choice(["M", "V", "P"])
    lab = {"M": "Quantity of money", "V": "Velocity", "P": "Price level"}[ask]
    val = dict(M=M, V=V, P=P)
    giv = {"M": f"velocity is **{V}**, the price level **{P}**", "V": f"the quantity of money is **{f(M)}**, the price level **{P}**", "P": f"the quantity of money is **{f(M)}**, velocity **{V}**"}[ask]
    traps = {"M": [(P * Y, "That is nominal GDP. Divide by velocity.", "n"), (Y / V, "You left out the price level.", "k"), (P * Y * V, "Divide by velocity, do not multiply.", "n")],
             "V": [(Y / M, "You left out the price level.", "k"), (M / (P * Y), "Upside down. Velocity = nominal GDP ÷ money.", "n")],
             "P": [(Y / (M * V), "Upside down.", "n"), (M / Y, "You left out velocity.", "k")]}[ask]
    return Q(f"Real GDP is **{Y}**, {giv}.", [num("Nominal GDP", P * Y, "", [(Y, "That is *real* GDP. Multiply by the price level.", "c")]) if ask != "P" else num("Total spending M × V", M * V, "", [(M + V, "Multiply.", "n")]),
                                              num(lab, val[ask], "", traps, .012 if ask != "M" else None)],
             "M × V = P × Y",
             f"M × V = P × Y: {f(M)} × {V} = {P} × {Y} = {f(P*Y)}. So {lab.lower()} = {f(val[ask])}.")


@fam("moneymkt.growth", "Inflation from money growth", "Money & Interest slides 33–36")
def _(r):
    m, v, y = r.choice([2, 4, 6, 8, 10]), r.choice([0, 1, 2, -1]), r.choice([1, 2, 3])
    pi = m + v - y
    tgt = r.choice([1, 2])
    return Q(f"In the long run, the quantity of money grows by **{m}%** a year, velocity by **{v}%** and real GDP by **{y}%**.",
             [num("Inflation rate", pi, "%", [(m + v + y, "Subtract real growth: more goods absorb part of the money.", "c"), (m, "That is only right if velocity and real GDP stay constant.", "c"), (m - v - y, "Velocity growth adds to spending, so it adds to inflation.", "c"), (-pi, "Sign slip.", "n")], .01),
              num(f"Money growth needed for {tgt}% inflation", tgt + y - v, "%", [(tgt, "The central bank must also leave room for real growth.", "c"), (tgt - y + v, "The signs are turned round.", "n")], .01)],
             "money growth + velocity growth = inflation + real GDP growth",
             f"{m} + {v} = π + {y}, so π = {pi}%. For {tgt}%: money growth = {tgt} + {y} − {v} = {tgt+y-v}%.")


@fam("moneymkt.nominal", "Nominal, real and after-tax rate", "Money & Interest slides 5, 48")
def _(r):
    rr, i, t = r.choice([2, 3, 4]), r.choice([2, 4, 6, 8]), r.choice([20, 25, 30])
    R = rr + i
    at = R * (1 - t / 100)
    return Q(f"The real interest rate is **{rr}%**, inflation is **{i}%** and interest income is taxed at **{t}%**. (Use the simple approximation.)",
             [num("Nominal interest rate", R, "%", [(abs(rr - i), "Add inflation to the real rate.", "c")], .01),
              num("Nominal rate after tax", at, "%", [(R * t / 100, "That is the tax. Subtract it.", "r"), (R - t, "The tax is a percentage *of the interest*, not percentage points.", "c")], .02),
              num("Real rate after tax", at - i, "%", [(rr * (1 - t / 100), "The tax is taken from the *nominal* rate, including the part that only makes up for inflation.", "c"), (at, "Now subtract inflation.", "n")], .02)],
             "Tax comes first, on the nominal rate. Then subtract inflation.",
             f"R = {rr} + {i} = {R}%. After {t}% tax: {at:.2f}%. Minus {i}% inflation: {at-i:.2f}%. Without inflation it would be {rr*(1-t/100):.2f}%. That is how inflation punishes saving.")


@fam("asad.realwage", "Real wage and purchasing power", "6 AS-AD slides 9, 23")
def _(r):
    W, P0, P1 = r.choice([24, 30, 33, 36]), 100, r.choice([110, 120, 125])
    w = W * 100 / P1
    s, = [r.choice([10000, 20000, 60000])]
    return Q(f"Lia earns **{W} francs** an hour. The price level rises from 100 to **{P1}** and her wage stays the same. She also has **{f(s)} francs** in savings.",
             [num("Her real wage now (base-year francs, two decimals)", w, "francs", [(W * P1 / 100, "Divide by the price level, do not multiply.", "n"), (W - (P1 - 100) / 100 * W, "You subtracted the percentage. Divide by the index instead.", "n"), (W, "That is the money wage.", "c")], .02),
              num("Buying power of her savings (base-year francs)", s * 100 / P1, "francs", [(s * P1 / 100, "Higher prices make money worth *less*.", "c"), (s * (1 - (P1 - 100) / 100), "Divide by the index instead of taking off the percentage.", "n")]),
              mc("What do firms do in the short run?", "produce more, because the real wage fell", [("produce less, because the real wage fell", "A lower real wage makes hiring *cheaper* for firms.", "c"), ("nothing, because the money wage is fixed", "The money wage is fixed, but they sell at higher prices.", "c")])],
             "Real = nominal × 100 ÷ price level.",
             f"{W} × 100 ÷ {P1} = {w:.2f}. Savings: {f(s)} × 100 ÷ {P1} = {f(s*100/P1)}. Labour is cheaper in real terms, so output rises along the short-run AS curve.")


@fam("asad.multiplier", "Spending multiplier", "6 AS-AD slides 36–37")
def _(r):
    mpc, g = r.choice([.5, .6, .75, .8, .9]), r.choice([20, 40, 100, 200])
    k = 1 / (1 - mpc)
    return Q(f"Households spend **{mpc:g}** of each extra franc of income. Investment rises by **{g} million**.",
             [num("Multiplier", k, "", [(1 / mpc, "Divide by the part that is *saved*: 1 − MPC.", "c"), (mpc / (1 - mpc), "The top of the fraction is 1.", "k")], .02),
              num("Total rise in aggregate demand", g * k, "million", [(g * (1 + mpc), "That is only the first and the second round.", "c"), (g * mpc, "That is only the second round.", "r"), (g * mpc / (1 - mpc), "That is the extra *consumption*. Add the first round.", "r")]),
              num("Part of it that is extra consumption", g * (k - 1), "million", [(g * k, "That is the total. Take off the first round.", "r")])],
             "Multiplier = 1 ÷ (1 − MPC).",
             f"1 ÷ (1 − {mpc:g}) = {f(k)}. {g} × {f(k)} = {f(g*k)} million, of which {f(g*(k-1))} is extra consumption.")


@fam("asad.graph", "Read an AS–AD graph", "6 AS-AD slides 41–43; quiz AS-AD 1", )
def _(r):
    pot = r.choice([14, 15, 16])
    gap = r.choice([-1, -.5, .5, 1])
    y, p = pot + gap, r.choice([105, 110, 115])
    rec = gap < 0
    og = (y / pot - 1) * 100
    return Q("The economy is where AS and AD cross. The vertical line is potential GDP (in trillions).",
             [mc("There is …", "a recessionary gap" if rec else "an inflationary gap",
                 [("an inflationary gap" if rec else "a recessionary gap", "Compare the crossing point with the vertical line. " + ("Left of it means production *below* potential." if rec else "Right of it means production *above* potential."), "c"),
                  ("a full-employment equilibrium", "Then all three lines would meet in one point.", "r")]),
              num("Output gap (one decimal)", og, "%", [(gap, "That is the gap in trillions. Divide by potential GDP.", "n"), (-og, "Sign: real GDP ÷ potential GDP − 1.", "n")], .25),
              mc("How does the gap close by itself?", "AS shifts right as money wages fall" if rec else "AS shifts left as money wages rise",
                 [("AS shifts left as money wages rise" if rec else "AS shifts right as money wages fall", "Look at the labour market: " + ("many people without a job push wages down." if rec else "firms compete for workers, so wages go up."), "c"),
                  ("AD shifts " + ("right" if rec else "left") + " as money wages change", "Wages are a cost of production. They move supply.", "c")])],
             "Is the crossing point left or right of potential GDP?",
             f"Real GDP {y:g} against potential {pot}: {og:.1f}%. " + ("Labour surplus → wages fall → AS shifts right → the price level falls." if rec else "Labour shortage → wages rise → AS shifts left → the price level rises."),
             graph=("asad", dict(pot=pot, y=y, p=p)))
