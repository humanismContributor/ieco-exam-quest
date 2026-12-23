"""Progress of the player. Plain data, so it can be saved as a file.

The learning loop lives here:
  a mistake opens a *repair*. It closes only when a NEW version was solved
  on two different days (PROOFS)."""
import datetime as dt
import json
import os
import tempfile
from pathlib import Path

PROOFS = 2
EXAM_DATE = "2027-01-20"                       # can be changed in the sidebar
VERSION = 1
SAVE = Path(__file__).resolve().parent.parent / "my_progress.json"
BOX_DAYS = [0, 1, 3, 7, 14]


def fresh():
    return dict(version=VERSION, xp=0, days=[], seeds={}, best={}, repair={}, cleared=[], mistakes=[],
                stats={}, cards={}, attempts=[], notes={}, learned=[], bosses={}, light=0, sorts={}, written={}, labs={}, exam_date=EXAM_DATE)


def valid(d):
    base = fresh()
    if not isinstance(d, dict) or d.get("version") != VERSION:
        raise ValueError("This is not an IECO Exam Quest progress file.")
    for k, v in base.items():
        if k not in d:
            d[k] = v
        elif not isinstance(d[k], type(v)) and not (k == "exam_date" and d[k] is None):
            raise ValueError(f"The progress file is damaged ({k}).")
    if d["exam_date"]:
        dt.date.fromisoformat(d["exam_date"])
    for v in d["repair"].values():
        for x in [v["opened"], *v["proofs"]]:
            dt.date.fromisoformat(x)
    return {k: d[k] for k in base}


def next_seed(p, fam):
    s = p["seeds"].get(fam, -1) + 1
    p["seeds"][fam] = s
    return s


def touch(p, today):
    d = today.isoformat()
    if d not in p["days"]:
        p["days"].append(d)


def streak(p, today):
    days, n = set(p["days"]), 0
    d = today if today.isoformat() in days else today - dt.timedelta(days=1)
    while d.isoformat() in days:
        n += 1
        d -= dt.timedelta(days=1)
    return n


def record(p, fam, topic, score, today, guessed=False, help_used=False):
    """One finished first attempt at a version. Returns a word that says what happened."""
    touch(p, today)
    ok = score >= 0.999
    s = p["stats"].setdefault(topic, [0, 0])
    s[0] += ok
    s[1] += 1
    t = today.isoformat()
    rep = p["repair"].get(fam)
    if ok and not guessed and not help_used:
        p["xp"] += 10
        if rep:
            if t not in rep["proofs"]:
                rep["proofs"].append(t)
                p["xp"] += 5
            if len(rep["proofs"]) >= PROOFS:
                p["cleared"].append(dict(fam=fam, opened=rep["opened"], closed=t, type=rep["type"]))
                del p["repair"][fam]
                p["best"][fam] = t
                p["xp"] += 25
                return "cleared"
            return "proof"
        p["best"][fam] = t
        return "right"
    p["xp"] += 3                                   # trying and finding the error is progress too
    if rep:
        if not ok:
            rep["proofs"] = []                     # wrong again: start the proof from zero
            rep["wrong"] = rep.get("wrong", 1) + 1
    else:
        p["repair"][fam] = dict(opened=t, type="", proofs=[], wrong=0 if ok else 1, guessed=bool(ok and guessed))
    p["best"].pop(fam, None)
    return "guess" if ok else "wrong"


def log_mistake(p, fam, seed, given, typ, note, today):
    m = dict(fam=fam, seed=seed, given=given, type=typ, note=note, day=today.isoformat())
    p["mistakes"].append(m)
    if fam in p["repair"]:
        p["repair"][fam]["type"] = typ
    return m


def due(p, today):
    """Repairs that can earn a proof today (no proof yet today)."""
    t = today.isoformat()
    return [f for f, r in p["repair"].items() if t not in r["proofs"]]


def mastery(p, topic, fams):
    """Share of the topic's question families that are solved and not in repair."""
    ids = [f for f, v in fams.items() if v["topic"] == topic]
    return sum(f in p["best"] for f in ids) / len(ids)


def card_due(p, i, today):
    c = p["cards"].get(str(i))
    return c is None or c["due"] <= today.isoformat()


def card_result(p, i, knew, today):
    c = p["cards"].get(str(i), dict(box=0))
    box = min(c["box"] + 1, len(BOX_DAYS) - 1) if knew else 0
    p["cards"][str(i)] = dict(box=box, due=(today + dt.timedelta(days=BOX_DAYS[box])).isoformat())
    p["xp"] += 2 if knew else 1
    touch(p, today)


# ───────────────────────── files ─────────────────────────
def dumps(p):
    return json.dumps(p, ensure_ascii=False, indent=1)


def save(p, path=SAVE):
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(dumps(p))
        os.replace(tmp, path)
    except OSError:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def load(path=SAVE):
    """Returns (progress, message). An unreadable file is kept as a copy, never deleted."""
    if not path.exists():
        return fresh(), None
    try:
        return valid(json.loads(path.read_text(encoding="utf-8"))), None
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        keep = path.with_name(f"my_progress_unreadable_{dt.datetime.now():%Y%m%d_%H%M%S}.json")
        os.replace(path, keep)
        return fresh(), f"Your progress file could not be read ({e}). I kept it as {keep.name} and started a new one."
