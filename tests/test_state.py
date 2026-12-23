import datetime as dt
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from quest import state as P

D = dt.date(2026, 12, 28)
day = lambda n: D + dt.timedelta(days=n)


def test_proof_rule():
    p = P.fresh()
    r = lambda sc, n, **k: P.record(p, "a.b", "a", sc, day(n), **k)
    assert r(.5, 0) == "wrong" and P.due(p, D) == ["a.b"]
    assert r(1, 0) == "proof" and P.due(p, D) == [] and P.due(p, day(1)) == ["a.b"]
    assert r(1, 0) == "proof" and len(p["repair"]["a.b"]["proofs"]) == 1        # the same day counts once
    assert r(0, 4) == "wrong" and p["repair"]["a.b"]["proofs"] == []             # a new mistake starts again
    assert r(1, 4) == "proof" and r(1, 5, guessed=True) == "guess" and len(p["repair"]["a.b"]["proofs"]) == 1
    assert r(1, 6) == "cleared" and not p["repair"] and "a.b" in p["best"]
    assert r(1, 7) == "right" and r(1, 8, guessed=True) == "guess" and "a.b" in p["repair"] and "a.b" not in p["best"]


def test_streak():
    p = P.fresh()
    for n in (0, 1, 2, 5):                                                       # over the new year
        P.touch(p, day(n))
    assert P.streak(p, day(2)) == 3 and P.streak(p, day(3)) == 3 and P.streak(p, day(4)) == 0 and P.streak(p, day(5)) == 1


def test_files():
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "my_progress.json"
        assert P.load(f) == (P.fresh(), None)
        p = P.fresh()
        P.record(p, "a.b", "a", 0, D)
        p["mistakes"].append(dict(note="weil «Preis» ≠ Kosten 📈"))
        P.save(p, f)
        assert P.load(f) == (p, None) and len(list(Path(d).iterdir())) == 1
        for junk in ("", "[]", '{"version": 1, "xp": "a"}', '{"version": 1, "exam_date": "soon"}', '{"version":1,"repair":{"x":{}}}', "{"):
            f.write_text(junk, encoding="utf-8")
            q, msg = P.load(f)
            assert q == P.fresh() and msg and not f.exists()
            for k in Path(d).glob("*unreadable*"):
                assert k.read_text(encoding="utf-8") == junk                     # the bad file is kept
                k.unlink()


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
            print("ok", k)
