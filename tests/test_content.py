"""Checks every question: python -m pytest tests -q   (or: python tests/test_content.py)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from quest import engine as E

F, T = E.load_fams(), E.load_topics()
SEEDS = 300


def test_topics():
    ids = {t["id"] for t in T}
    assert len(ids) == 18
    for t in T:
        assert t["open"] in F and F[t["open"]]["topic"] == t["id"], t["id"]
        assert len(t["points"]) >= 6 and t["traps"] and t["say"] and t["src"]
        assert sum(f["topic"] == t["id"] for f in F.values()) >= 3, t["id"]
    for x in [*E.load_cards(), *E.load_written(), *E.load_sorts()]:
        assert x["topic"] in ids
    for s in E.load_sorts():
        assert {i[0] for i in s["items"]} == set(range(len(s["bins"]))), s["id"]
    flags = {f["id"] for f in E.load_flags()}
    for f in F.values():
        assert f["src"] and (f["flag"] is None or f["flag"] in flags), f["id"]


def test_static():
    longest = n = 0
    for f in F.values():
        for v in f["versions"] or []:
            w = f["id"], v["q"][:50]
            assert v["hint"] and v["x"], w
            assert bool(v["opts"]) != bool(v["tf"]), w
            if v["opts"]:
                assert sum(o[1] for o in v["opts"]) == 1 and len(v["opts"]) >= 3, w
                assert len({o[0].lower() for o in v["opts"]}) == len(v["opts"]), w
                for o in v["opts"]:
                    assert o[1] or (len(o[2]) > 15 and o[3] in E.TYPES), (w, o)
                L = {o[1]: 0 for o in v["opts"]}
                right = next(len(o[0]) for o in v["opts"] if o[1])
                longest += right > max(len(o[0]) for o in v["opts"] if not o[1]) * 1.15
                n += 1
            else:
                assert len(v["tf"]) >= 4 and {t[1] for t in v["tf"]} == {True, False}, w
        if f["versions"] is not None:
            assert len(f["versions"]) >= 3, f["id"]
    print(f"clearly longest option is right in {longest}/{n}")
    assert longest / n < 0.35


def test_generated():
    for f in F.values():
        if not f["gen"]:
            continue
        seen = set()
        for s in range(SEEDS):
            q = E.make(f, s)
            seen.add(q["q"] + str(q["table"]) + str(q["graph"]))
            assert q["hint"] and q["x"] and "nan" not in q["x"]
            assert E.make(f, s)["q"] == q["q"]
            for x in q["fields"]:
                if x["k"] == "mc":
                    assert sum(o[1] for o in x["opts"]) == 1 and len({o[0] for o in x["opts"]}) == len(x["opts"]), f["id"]
                    assert all(o[1] or o[3] in E.TYPES and o[2] for o in x["opts"]), f["id"]
                else:
                    for w, why, ty in x["traps"]:
                        assert why and ty in E.TYPES, (f["id"], x["label"])
                assert E.field_ok(x, E.right_text(x)), (f["id"], s, x["label"], E.right_text(x))
            ok, sc = E.grade(q, [E.right_text(x) for x in q["fields"]])
            assert sc == 1
        assert len(seen) >= 8, (f["id"], len(seen))


def test_parse():
    for a, b in {"1'250.5": 1250.5, "1250,5": 1250.5, "1,250": 1250, "−3 %": -3, "0,125": .125, "12 francs": 12, "1.250,5": 1250.5, "abc": None, "": None, "nan": None}.items():
        assert E.parse(a) == b, (a, E.parse(a))


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
            print("ok", k)
