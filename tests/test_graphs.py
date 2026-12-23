import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from quest import engine as E, graphs as G

WANT = {  # expected from the slides, written down by hand: r = rises, f = falls, s = stays the same
    "budget": ["rs", "rsf", "sff"], "firm": ["ffs", "sfr", "fr"], "monopoly": ["frf", "rrr", "fs"], "moncomp": ["fff", "ff", "sf"],
    "duopoly": ["rff", "ffr", "f"], "labour": ["ff", "fr", "rr", "fr"], "loanable": ["rf", "ss", "rf", "rr"],
    "moneymkt": ["fr", "r", "f", "rf"], "asad": ["ff", "rf", "fr", "rf"], "multiplier": ["ff", "rr", "sr"]}


def test_directions():
    for i, lab in G.LABS.items():
        got = ["".join(G.direction(lab, c, k)[0] for k in c["ask"]) for c in lab["challenges"]]
        assert got == WANT[i], (i, got)


def test_draw_all():
    for i, lab in G.LABS.items():
        p = G.defaults(lab)
        for mode in ("light", "dark"):
            G.lab_chart(i, p, mode).to_dict()
            for c in lab["challenges"]:
                b = {**p, **c["base"]}
                G.lab_chart(i, {**b, **c["change"]}, mode, b).to_dict()
        for s in lab["sliders"]:                    # corners of every slider
            for v in ((s[2], s[3]) if s[2] is not None else (True, False)):
                q = {**p, s[0]: v}
                assert all(x == x for k, x in lab["calc"](q).items() if "bond" not in k), (i, s[0], v)
                G.lab_chart(i, q, "light").to_dict()


def test_numbers():
    c = G.duo_calc
    assert c(dict(qa=40, qb=30))["Profit of A"] == 2000 and c(dict(qa=40, qb=30))["Profit of B"] == 1500      # Ch13 slides
    assert c(dict(qa=40, qb=40))["Profit of A"] == 1600
    assert abs(G.mon_calc(dict(n=5, F=50))["Profit"]) < 1e-9
    assert abs(G.as_calc(dict(d=-20, w=-20, oil=0, pot=15))["Real GDP"] - 15) < 1e-9
    assert abs(G.mult_calc(dict(rr=10, cd=50, base=1))["Money multiplier"] - 2.5) < 1e-9                       # 3 Fed slides
    f = G.firm_calc(dict(P=14, F=60, a=10))
    prof = lambda q: 14 * q - G._vc(q, 10) - 60
    assert abs(max(prof(k / 1000) for k in range(1, 30000)) - f["Profit"]) < 1e-3
    assert abs(min(G._vc(k / 100, 10) / (k / 100) for k in range(1, 3000)) - f["Shutdown price (lowest AVC)"]) < 1e-6
    fam = E.load_fams()["asad.graph"]
    for s in range(50):
        G.question_chart(*E.make(fam, s)["graph"], "light").to_dict()


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
            print("ok", k)
