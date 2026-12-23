"""Clicks through the real app (without a browser).  python tests/test_app.py [part]"""
import datetime as dt
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["IECO_SAVE"] = ""
os.environ["IECO_TODAY"] = "2026-12-23"
from streamlit.testing.v1 import AppTest

from quest import engine as E, graphs as G, state as P

F = E.load_fams()


def app(prog=None, page=None):
    a = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    if prog:
        a.session_state["p"], a.session_state["saved"], a.session_state["stamp"] = prog, "", 0
    if page:
        a.session_state["page"] = page
    a.run()
    ok(a)
    return a


def ok(a):
    assert not a.exception, a.exception[0].message + "\n" + "\n".join(a.exception[0].stack_trace or [])


def btn(a, text):
    b = next((b for b in a.button if text in b.label), None)
    assert b, (text, [b.label for b in a.button])
    b.click().run()
    ok(a)


def q_of(a):
    L = a.session_state["loop"]
    return E.make(F[L["fam"]], L["seed"])


def fill(a, q, prefix, right=True):
    """Type right or wrong answers into the widgets of a question."""
    for k, f in enumerate(q["fields"]):
        key = f"{prefix}_{k}"
        if f["k"] == "num":
            v = E.right_text(dict(f, unit="")) if right else (f"{f['traps'][0][0]:g}" if f["traps"] else "987654")
            a.text_input(key=key).input(v)
        elif f["k"] == "tf":
            a.radio(key=key).set_value(E.right_text(f) if right else ("False" if f["a"] else "True"))
        else:
            a.radio(key=key).set_value(next(o[0] for o in f["opts"] if o[1] == right))


def answer(a, right, reason="I calculated it"):
    L = a.session_state["loop"]
    q = q_of(a)
    fill(a, q, f"L{L['n']}", right)
    a.radio(key=f"L{L['n']}r").set_value(reason)
    btn(a, "Check my answer")


def test_pages():
    for g in ("🏠 Home", "🗺️ Quest map", "✏️ Mixed practice", "🔧 Repair shop", "📉 Graph labs", "🃏 Flashcards", "⚡ Lightning round", "🧩 Sort it", "✍️ Written answers", "📝 Exam simulator", "🔎 Attempt review", "🩺 My mistakes", "🚩 Conflicts & sources"):
        app(page=g)


def test_loop(fams=("choice.rotate", "monopoly.graph", "gdp.count", "unemp.rate")):
    os.environ["IECO_TODAY"] = "2026-12-23"
    for fam in fams:
        a = app(page="🔧 Repair shop", prog=dict(P.fresh(), repair={fam: dict(opened="2026-12-20", type="c", proofs=[], wrong=1)}))
        btn(a, "Repair the one")
        btn(a, "Check my answer")                                       # empty answer is refused
        assert a.session_state["loop"]["stage"] == "try"
        answer(a, False)
        assert a.session_state["loop"]["stage"] == "hint", fam
        btn(a, "Check again")                                           # unchanged answer is refused
        assert a.session_state["loop"]["stage"] == "hint"
        fill(a, q_of(a), f"L{a.session_state['loop']['n']}s", True)
        btn(a, "Check again")
        assert a.session_state["loop"]["stage"] == "why"
        assert any("found it yourself" in x.value for x in a.success)
        assert any("What this suggests" in m.value for m in a.markdown)
        btn(a, "Compare with")                                          # needs a sentence
        assert a.session_state["loop"]["stage"] == "why"
        a.text_area[0].input("Because the slope is a price ratio.")
        if a.radio(key=f"L{a.session_state['loop']['n']}y").value is None:
            a.radio(key=f"L{a.session_state['loop']['n']}y").set_value("n")
        btn(a, "Compare with")
        assert a.session_state["loop"]["stage"] == "explain"
        s1 = a.session_state["loop"]["seed"]
        btn(a, "Try a new version")
        assert a.session_state["loop"]["seed"] == s1 + 1 and a.session_state["loop"]["fam"] == fam
        answer(a, True)
        pr = a.session_state["p"]
        assert pr["repair"][fam]["proofs"] == ["2026-12-23"], fam
        btn(a, "Another version")
        answer(a, True)
        assert fam in a.session_state["p"]["repair"], "two proofs on one day must not clear a mistake"
        os.environ["IECO_TODAY"] = "2026-12-24"
        a = app(page="🔧 Repair shop", prog=json.loads(P.dumps(a.session_state["p"])))
        btn(a, "Repair the one")
        answer(a, True)
        pr = a.session_state["p"]
        assert fam not in pr["repair"] and pr["cleared"][0]["fam"] == fam and pr["mistakes"][0]["note"]
        os.environ["IECO_TODAY"] = "2026-12-23"
    a = app(page="✏️ Mixed practice")                                    # a lucky guess goes to the repair shop
    fam = a.session_state["loop"]["fam"]
    answer(a, True, "I guessed")
    assert a.session_state["p"]["repair"][fam]["guessed"]
    btn(a, "Next question")
    assert a.session_state["loop"]["stage"] == "try"


def test_quest(part=slice(None)):
    for t in E.load_topics()[part]:
        a = app(page="🗺️ Quest map")
        a.selectbox(key="topic").set_value(t["id"]).run()
        ok(a)
        answer(a, True)
        btn(a, "Go to the lesson")
        assert a.session_state["step"] == "2 Lesson" and t["id"] in a.session_state["p"]["learned"]
        for s in (["3 Graph"] if t["lab"] else []) + ["4 Practise", "5 Boss"]:
            a.session_state["step"] = s
            a.run()
            ok(a)
        B = a.session_state["boss"]
        for k, (f, s) in enumerate(B["items"]):
            fill(a, E.make(F[f], s), f"B{B['n']}_{k}", k != 0)
        btn(a, "Fight")
        assert a.session_state["p"]["bosses"][t["id"]] >= 80, t["id"]


def test_exam(kinds=("Full", "Short")):
    for kind in kinds:
        total = dict(Full=52, Short=20)[kind]
        a = app(page="📝 Exam simulator")
        r = next(r for r in a.radio if r.label == "Length")
        r.set_value(next(o for o in r.options if o.startswith(kind)))
        btn(a, "Start the exam")
        X = a.session_state["exam"]
        items = [x for _, it in X["sec"] for x in it]
        W = {w["id"]: w["points"] for w in E.load_written()}
        assert sum(x[2] for x in items) + sum(W[i] for i in X["wr"]) == total and len(set(X["wr"])) == len(X["wr"])
        for k, (f, s, _) in enumerate(items):
            if k % 3 != 2:
                fill(a, E.make(F[f], s), f"X{X['n']}_{k}", k % 3 == 0)
        a.run(); ok(a)
        for t in a.text_area:
            t.input("Because prices and wages adjust.")
        a.run(); ok(a)
        a.session_state["page"] = "🏠 Home"; a.run(); ok(a)               # answers survive a visit to another page
        a.session_state["page"] = "📝 Exam simulator"; a.run(); ok(a)
        btn(a, "Hand in")
        assert a.checkbox
        a.checkbox[0].check()
        btn(a, "Show my result")
        A = a.session_state["p"]["attempts"][-1]
        full = [i["score"] for k, i in enumerate(A["items"]) if k % 3 == 0]
        assert all(s == 1 for s in full), full
        assert all(i["score"] == 0 for k, i in enumerate(A["items"]) if k % 3 == 2)
        a = app(page="🔎 Attempt review", prog=json.loads(P.dumps(a.session_state["p"])))
        for v in ("My mistakes", "Answered by me", "Not answered"):
            a.session_state["rf"] = v; a.run(); ok(a)
        app(page="🩺 My mistakes", prog=json.loads(P.dumps(a.session_state["p"])))
        P.valid(json.loads(P.dumps(a.session_state["p"])))


def test_exam_builder():
    app(page="🏠 Home")
    src = (ROOT / "app.py").read_text(encoding="utf-8")
    ns = dict(FAMS=F, C=dict(written=E.load_written()), TOPIC={t["id"]: t for t in E.load_topics()}, random=__import__("random"))
    a, b = src.index("EXAMS = {"), src.index("def page_exam")
    exec(src[a:b], ns)
    for kind, e in ns["EXAMS"].items():
        for _ in range(300):
            sec, wr = ns["build_exam"](e["plan"])
            assert [len(i) for _, i in sec] == [e["plan"]["mc"], e["plan"]["tf"], e["plan"]["micro"][0], e["plan"]["macro"][0]]
            fams = [f for _, i in sec for f, *_ in i]
            assert all(E.make(F[f], s)["fields"][0]["k"] == "mc" for f, s, _ in sec[0][1]) and all(E.make(F[f], s)["fields"][0]["k"] == "tf" for f, s, _ in sec[1][1])
            assert len(set(wr)) == len(wr)


def test_games():
    a = app(page="⚡ Lightning round")
    btn(a, "Start")
    for k in range(10):
        R = a.session_state["lr"]
        q = E.make(F[R["items"][R["i"]][0]], R["items"][R["i"]][1])
        j = next(j for j, o in enumerate(q["fields"][0]["opts"]) if o[1] == (k != 4))
        a.button(key=f"lr_{k}_{j}").click().run(); ok(a)
        btn(a, "Next ➡")
    assert a.session_state["p"]["attempts"][0]["got"] == 9 and len(a.session_state["p"]["repair"]) == 1
    a = app(page="🃏 Flashcards")
    for _ in range(4):
        btn(a, "flip"); btn(a, "I knew it"); btn(a, "flip"); btn(a, "Not yet")
    assert len(a.session_state["p"]["cards"]) >= 4
    for s in E.load_sorts():
        a = app(page="🧩 Sort it")
        a.selectbox[0].set_value(s["id"]).run(); ok(a)
        want = {t: s["bins"][b] for b, t, _ in s["items"]}
        for r in a.radio:
            if r.label in want:
                r.set_value(want[r.label])
        btn(a, "Check")
        assert a.session_state["p"]["sorts"][s["id"]] == len(s["items"])
    a = app(page="✍️ Written answers")
    a.text_area[0].input("One two three four five six.")
    btn(a, "Compare"); a.checkbox[0].check(); btn(a, "Save my marks")
    assert a.session_state["p"]["written"]


def test_labs(part=slice(None)):
    for i, lab in list(G.LABS.items())[part]:
        a = app(page="📉 Graph labs")
        a.selectbox(key="lab").set_value(i).run(); ok(a)
        for k, c in enumerate(lab["challenges"]):
            for j, y in enumerate(c["ask"]):
                a.radio(key=f"pr_{i}_{k}_{j}").set_value(G.direction(lab, c, y))
            btn(a, "Lock my")
            if k < len(lab["challenges"]) - 1:
                btn(a, "Next")
        assert len(a.session_state["p"]["labs"][i]) == len(lab["challenges"]), i
        a.session_state[f"mode_{i}"] = "🎛️ Move it yourself"
        a.run(); ok(a)
        for s in a.slider:
            s.set_value(s.max)
        a.run(); ok(a)


PARTS = {"pages": test_pages, "games": test_games, "builder": test_exam_builder,
         "loop1": lambda: test_loop(("choice.rotate", "monopoly.graph")), "loop2": lambda: test_loop(("gdp.count", "unemp.rate")),
         "quest1": lambda: test_quest(slice(0, 6)), "quest2": lambda: test_quest(slice(6, 12)), "quest3": lambda: test_quest(slice(12, 18)),
         "exam1": lambda: test_exam(("Full",)), "exam2": lambda: test_exam(("Short",)), "labs1": lambda: test_labs(slice(0, 5)), "labs2": lambda: test_labs(slice(5, 10))}

if __name__ == "__main__":
    for k in sys.argv[1:] or PARTS:
        PARTS[k]()
        print("ok", k)
