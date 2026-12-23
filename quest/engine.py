"""Loads the content files, builds questions, checks answers and explains mistakes."""
import random
from pathlib import Path

from quest.numbers import FAMS as NUMBER_FAMS

ROOT = Path(__file__).resolve().parent.parent / "content"
TYPES = {"c": "Mixed-up concept", "r": "Misread question", "n": "Calculation slip", "k": "Missing knowledge"}
TYPE_ICON = {"c": "🔀", "r": "👓", "n": "🧮", "k": "📭"}
TYPE_TIP = {
    "c": "Put the two ideas side by side and say in one sentence what makes them different.",
    "r": "Before you answer, repeat the question in your own words and mark words like *not*, *short run* or *each*.",
    "n": "Write the formula first, then the numbers with units. Check at the end if the size makes sense.",
    "k": "Learn it with the flashcards first, then come back.",
}


def _lines(name):
    for raw in (ROOT / name).read_text(encoding="utf-8").splitlines():
        s = raw.rstrip()
        if s and not (s.startswith("#") and not s.startswith("##")):
            yield s


def load_topics():
    out, t = [], None
    for s in _lines("topics.txt"):
        if s.startswith("@"):
            i, e, title, area, src = [x.strip() for x in s[1:].split("|")]
            t = dict(id=i, icon=e, title=title, area=area, src=src, points=[], traps=[], lab=None, open=None, say="")
            out.append(t)
        elif s.startswith("* "):
            t["points"].append(s[2:])
        elif s.startswith("! "):
            t["traps"].append(s[2:])
        else:
            k, v = s.split(":", 1)
            t[k.strip()] = v.strip()
    return out


def _versions(name):
    fams, f, v = {}, None, None
    for s in _lines(name):
        tag, body = (s[0] if s[1:2] == " " or s[0] == "|" else ""), s[2:].strip()
        if s.startswith("## "):
            p = [x.strip() for x in s[3:].split("|")]
            marks = " ".join(p[3:])
            flag = marks.split("flag:")[1].split()[0] if "flag:" in marks else None
            f = dict(id=p[0], topic=p[0].split(".")[0], title=p[1], src=p[2], flag=flag, extra="extra" in marks, gen=None, versions=[])
            fams[p[0]] = f
        elif tag == "?":
            v = dict(q=body, opts=[], tf=[], hint="", x="")
            f["versions"].append(v)
        elif tag == "|":
            v["q"] += ("\n" if v["q"].split("\n")[-1].startswith("|") else "\n\n") + s
        elif tag == "=":
            v["opts"].append((body, True, "", ""))
        elif tag == "-":
            t, why, ty = [x.strip() for x in body.split("||")]
            v["opts"].append((t, False, why, ty))
        elif tag in ("T", "F"):
            t, why = [x.strip() for x in body.split("||")]
            v["tf"].append((t, tag == "T", why))
        elif tag == "!":
            v["hint"] = body
        elif tag == ">":
            v["x"] = body
        elif v["opts"] or v["tf"] or not v:
            raise ValueError(f"{name}: cannot read line: {s}")
        else:                                     # the question goes on after a table
            v["q"] += "\n\n" + s
    return fams


def load_fams():
    out = {}
    for n in ("questions_micro.txt", "questions_macro.txt"):
        out.update(_versions(n))
    dup = set(out) & set(NUMBER_FAMS)
    if dup:
        raise ValueError(f"family id used twice: {dup}")
    out.update(NUMBER_FAMS)
    order = {t["id"]: k for k, t in enumerate(load_topics())}
    return dict(sorted(out.items(), key=lambda kv: order[kv[1]["topic"]]))


def load_cards():
    return [dict(zip(("topic", "front", "back"), (x.strip() for x in s.split("|", 2)))) for s in _lines("cards.txt")]


def _blocks(name, keys):
    out, b = [], None
    for s in _lines(name):
        if s.startswith("@"):
            b = dict(zip(keys, (x.strip() for x in s[1:].split("|"))), body=[])
            out.append(b)
        else:
            b["body"].append(s)
    return out


def load_written():
    out = []
    for b in _blocks("written.txt", ("id", "topic", "points", "src")):
        d = dict(b, points=int(b["points"]), q="", checks=[], model="")
        for s in b["body"]:
            if s[0] == "?":
                d["q"] = s[2:]
            elif s[0] == "*":
                d["checks"].append(s[2:])
            elif s[0] == ">":
                d["model"] = s[2:]
        out.append(d)
    return out


def load_sorts():
    out = []
    for b in _blocks("sorts.txt", ("id", "topic", "title", "bins")):
        bins = [x.strip() for x in b["bins"].split(";")]
        out.append(dict(b, bins=bins, items=[(int(n) - 1, t.strip(), w.strip()) for n, t, w in (s.split("|") for s in b["body"])]))
    return out


def load_flags():
    out = []
    for b in _blocks("flags.txt", ("id", "title", "where")):
        d = dict(b)
        for s in b["body"]:
            d[s[0]] = s[2:].strip()
        out.append(d)
    return out


# ───────────────────────── questions ─────────────────────────
def is_number(fam):
    return fam["gen"] is not None


def make(fam, seed):
    """The same family and seed always give the same question."""
    r = random.Random(f"{fam['id']}/{seed}")
    if fam["gen"]:
        q = dict(fam["gen"](r))
        for fld in q["fields"]:
            if fld["k"] == "mc":
                r.shuffle(fld["opts"])
        return dict(q, fam=fam["id"], seed=seed)
    v = fam["versions"][seed % len(fam["versions"])]
    if v["tf"]:
        rows = v["tf"][:]
        r.shuffle(rows)
        fields = [dict(k="tf", label=t, a=a, why=w) for t, a, w in rows]
    else:
        o = v["opts"][:]
        r.shuffle(o)
        fields = [dict(k="mc", label="", opts=o)]
    return dict(q=v["q"], fields=fields, hint=v["hint"], x=v["x"], table=None, graph=None, fam=fam["id"], seed=seed)


def parse(s):
    """Reads 1'250.5, 1250,5, -3 %, 12 francs … and returns a number or None."""
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    t = str(s).strip().replace("−", "-").replace("–", "-")
    for ch in ("'", "’", " ", "\u00a0", "\u202f", "%", "€", "$"):
        t = t.replace(ch, "")
    for w in ("francs", "chf", "eur", "million", "bn", "mio"):
        if t.lower().endswith(w):
            t = t[:-len(w)]
    if "," in t and "." in t:                    # the last sign is the decimal sign
        t = t.replace(",", "") if t.rfind(".") > t.rfind(",") else t.replace(".", "").replace(",", ".")
    elif t.count(",") == 1:
        a, b = t.split(",")
        t = a + b if len(b) == 3 and a.lstrip("-") not in ("", "0") else a + "." + b
    elif t.count(",") > 1:
        t = t.replace(",", "")
    try:
        v = float(t)
    except ValueError:
        return None
    return v if v == v and abs(v) != float("inf") else None


def right_text(fld):
    if fld["k"] == "mc":
        return next(o[0] for o in fld["opts"] if o[1])
    if fld["k"] == "tf":
        return "True" if fld["a"] else "False"
    return f"{fld['a']:,.2f}".replace(",", "'").rstrip("0").rstrip(".") + (f" {fld['unit']}" if fld["unit"] else "")


def field_ok(fld, ans):
    if ans in (None, ""):
        return False
    if fld["k"] == "num":
        v = parse(ans)
        return v is not None and abs(v - fld["a"]) <= fld["tol"] + 1e-9
    return ans == right_text(fld)


def grade(q, answers):
    ok = [field_ok(f, a) for f, a in zip(q["fields"], answers)]
    return ok, sum(ok) / len(ok)


def diagnose(fld, ans):
    """What does this wrong answer suggest? Returns (text, type or None)."""
    if ans in (None, ""):
        return "No answer given. In the exam, always write something: your two example exams show no minus points.", "k"
    if fld["k"] == "mc":
        return next(((o[2], o[3]) for o in fld["opts"] if o[0] == ans), ("", None))
    if fld["k"] == "tf":
        return fld["why"], "c"
    v = parse(ans)
    if v is None:
        return "I could not read this as a number.", "r"
    a = fld["a"]
    for w, why, ty in fld["traps"]:
        if abs(v - w) <= max(0.011, abs(w) * 0.004) and abs(w - a) > fld["tol"]:
            return why, ty
    if a and abs(v + a) <= fld["tol"]:
        return "The number is right but the sign is wrong.", "n"
    for k in (10, 100, 1000):
        if a and (abs(v - a * k) <= fld["tol"] * k or abs(v - a / k) <= max(fld["tol"] / k, 1e-3)):
            return f"You are off by a factor of {k}. Check the units, the % sign and the zeros.", "n"
    if a and abs(v - a) <= abs(a) * 0.03:
        return "Very close. This looks like a rounding error: round only at the very end.", "n"
    return "This does not match a typical slip I know. Compare your steps with the solution below, line by line, and find the first line that differs.", None


def suggest_type(q, answers):
    """The most common error type among the wrong parts of an answer."""
    ty = [diagnose(f, a)[1] for f, a in zip(q["fields"], answers) if not field_ok(f, a)]
    ty = [t for t in ty if t]
    return max(sorted(set(ty)), key=ty.count) if ty else None
