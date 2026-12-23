"""IECO Exam Quest: a learning game for economics (BFH, module IECO).

Try it → find the error → explain it yourself → try a new version → prove it on another day."""
import datetime as dt
import json
import os
import random
import re
import time
import uuid
from zoneinfo import ZoneInfo

import altair as alt
import pandas as pd
import streamlit as st

from quest import engine as E
from quest import browser as B
from quest import graphs as G
from quest import state as P

st.set_page_config(page_title="IECO Exam Quest", page_icon="📈", layout="wide")


@st.cache_resource
def content():
    return dict(topics=E.load_topics(), fams=E.load_fams(), cards=E.load_cards(), written=E.load_written(), sorts=E.load_sorts(), flags=E.load_flags())


C = content()
FAMS, TOPICS = C["fams"], C["topics"]
TOPIC = {t["id"]: t for t in TOPICS}
FLAG = {f["id"]: f for f in C["flags"]}
S = st.session_state
LEVELS = ["Barter trader", "Price taker", "Entrepreneur", "Market maker", "Economist", "Chief economist", "Central banker", "Nobel laureate"]
REASONS = ["I know the rule", "I calculated it", "I ruled out the others", "Two options looked right", "I guessed"]
MODE = "dark" if (st.context.theme.type or "light") == "dark" else "light"


# ───────────────────────── date, saving ─────────────────────────
def today():
    if os.environ.get("IECO_TODAY"):                      # only for tests
        return dt.date.fromisoformat(os.environ["IECO_TODAY"])
    try:
        return dt.datetime.now(ZoneInfo(st.context.timezone)).date()
    except Exception:                                     # unknown time zone: use the clock of this computer
        return dt.date.today()


def saving():
    """Where progress is kept: "file" on your own computer, "browser" on a website, "" in tests.
    A website must not use the file, because all visitors would share it."""
    mode = os.environ.get("IECO_SAVE")
    if mode is not None:
        return mode
    host = re.sub(r"^https?://", "", st.context.url or "").split("/")[0].rsplit(":", 1)[0]
    return "" if not host else "file" if host in ("localhost", "127.0.0.1", "[::1]") else "browser"


SAVING = saving()


def stamp():
    return P.SAVE.stat().st_mtime_ns if P.SAVE.exists() else 0


def known(d):
    """Refuses progress that belongs to another version of the questions."""
    if any(f not in FAMS for f in [*d["repair"], *(m["fam"] for m in d["mistakes"]), *(i["fam"] for a in d["attempts"] for i in a["items"])]):
        raise ValueError("It belongs to another version of the game.")
    return d


def start():
    if "p" in S:
        return
    msg = None
    if SAVING == "browser":
        S.setdefault("sid", uuid.uuid4().hex)
        got, _ = B.sync(S.sid, "")
        if got is None:                                   # the browser answers within a moment
            st.markdown("📈 **IECO Exam Quest** is loading your progress …")
            st.caption("If this takes longer than a few seconds, reload the page.")
            st.stop()
        S.p = P.fresh()
        if got.get("error"):
            msg = "This browser does not allow saving, so progress is lost when you close the tab. Use **Save progress as a file** in the sidebar."
        elif got["text"]:
            try:
                S.p = known(P.valid(json.loads(got["text"])))
            except (ValueError, KeyError, TypeError, AttributeError) as e:
                S.old_text = got["text"]
                msg = f"The progress in this browser could not be read ({e}). To keep it, download the old file in the sidebar **before you close this tab**. The game starts new."
    else:
        S.p, msg = P.load() if SAVING == "file" else (P.fresh(), None)
    S.saved, S.stamp = P.dumps(S.p), stamp() if SAVING == "file" else 0
    if msg:
        S.notice = msg
    if SAVING == "browser":
        st.rerun()                                        # the storage may appear only once per run


def autosave():
    now = P.dumps(S.p)
    if SAVING != "file" or now == S.saved:
        return
    if stamp() != S.stamp:
        S.conflict = True
        return
    try:
        P.save(S.p)
        S.saved, S.stamp = now, stamp()
        S.pop("save_error", None)
    except OSError as e:
        S.save_error = str(e)


slot = st.container()                                     # the invisible browser storage always sits here
with slot:
    start()
autosave()
p, TODAY = S.p, today()


def rerun():
    autosave()
    st.rerun()


def go(page, **kw):
    """For buttons: open another page."""
    S.page = page
    for k, v in kw.items():
        S[k] = v


# ───────────────────────── small helpers ─────────────────────────
def tname(i):
    return f"{TOPIC[i]['icon']} {TOPIC[i]['title']}"


def plain(t):
    return re.sub(r"[*_`#|]", "", t)


def speak(text, label="🔊 Listen"):
    payload = json.dumps(plain(text)).replace("</", "<\\/")
    fg = "#efefef" if MODE == "dark" else "#191919"
    st.iframe(f"""<style>body{{margin:0;font:14px sans-serif;color:{fg}}}button,select{{padding:6px 12px;border-radius:8px;border:1px solid #888;background:transparent;color:inherit;cursor:pointer}}option{{color:#191919}}</style>
<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:2px"><button id="a">{label}</button><button id="b">⏹ Stop</button>
<label>speed <select id="r"><option>0.8</option><option selected>1</option><option>1.2</option></select></label></div>
<script>const t={payload},s=window.speechSynthesis,g=i=>document.getElementById(i);
g("a").onclick=()=>{{s.cancel();const u=new SpeechSynthesisUtterance(t);u.lang="en-GB";u.rate=parseFloat(g("r").value);
const v=s.getVoices().find(v=>v.lang&&v.lang.startsWith("en"));if(v)u.voice=v;s.speak(u)}};g("b").onclick=()=>s.cancel();</script>""", height=44)


def md_table(rows):
    e = lambda r: "| " + " | ".join(str(x) if str(x) else " " for x in r) + " |"
    st.markdown("\n".join([e(rows[0]), "|" + "---|" * len(rows[0]), *map(e, rows[1:])]))


def sources(f):
    st.caption(f"📚 Source of the idea: {f['src']}" + (" · **extra**: from an article, not from the lecture slides" if f["extra"] else ""))
    if f["flag"]:
        with st.expander(f"🚩 Your material disagrees here: {FLAG[f['flag']]['title']}"):
            flag_text(FLAG[f["flag"]])


def flag_text(x):
    st.markdown(f"**The conflict.** {x['a']}\n\n**What the slides support.** {x['b']}\n\n**In the exam.** {x['c']}")
    st.caption(x["where"])


def show_question(q, key):
    st.markdown(q["q"])
    if q["table"]:
        md_table(q["table"])
    if q["graph"]:
        st.altair_chart(G.question_chart(*q["graph"], MODE), width="stretch", key=f"g_{key}", alt="Graph for the question. Hover over a curve to read exact values.")


def fields_input(q, key, old=None):
    """The answer widgets. Returns a list of answers (text or None)."""
    out = []
    for k, f in enumerate(q["fields"]):
        prev = old[k] if old else None
        if f["k"] == "mc":
            opts = [o[0] for o in f["opts"]]
            out.append(st.radio(f["label"] or "Choose one:", opts, index=opts.index(prev) if prev in opts else None, key=f"{key}_{k}"))
        elif f["k"] == "tf":
            out.append(st.radio(f["label"], ["True", "False"], index=["True", "False"].index(prev) if prev in ("True", "False") else None, horizontal=True, key=f"{key}_{k}"))
        else:
            v = st.text_input(f["label"] + (f" ({f['unit']})" if f["unit"] else ""), value=prev or "", key=f"{key}_{k}", placeholder="Type a number", max_chars=30)
            out.append(v.strip() or None)
    return out


def shown(f, a):
    return "no answer" if a in (None, "") else a


def show_solution(q, ans, full=True):
    """All options and parts with ✅/❌, as after an exam."""
    for f, a in zip(q["fields"], ans):
        ok = E.field_ok(f, a)
        if f["k"] == "mc":
            if f["label"]:
                st.markdown(f"**{f['label']}**")
            L = []
            for t, r, why, _ in f["opts"]:
                mark = "✅" if r else "❌" if t == a else "▫️"
                L.append(f"- {mark} {'**' + t + '**' if r else t}" + (" ← *your answer*" if t == a else "") + (f"  \n  <small>{why}</small>" if full and why else ""))
            st.markdown("\n".join(L), unsafe_allow_html=True)
        else:
            why = f"  \n<small>{f['why']}</small>" if f["k"] == "tf" else "" if ok or a in (None, "") else f"  \n<small>{E.diagnose(f, a)[0]}</small>"
            st.markdown(f"{'✅' if ok else '❌'} {f['label']}: **{E.right_text(f)}**" + ("" if ok else f" (you: {shown(f, a)})") + why, unsafe_allow_html=True)
    st.info(f"**Why?** {q['x']}")
    sources(FAMS[q["fam"]])


# ───────────────────────── the learning loop ─────────────────────────
def loop_start(fam, where, queue=()):
    S.loop = dict(fam=fam, seed=P.next_seed(p, fam), stage="try", where=where, queue=list(queue), n=S.get("loop", {}).get("n", 0) + 1)


def loop(where, next_fam=None):
    """Try → hint and second try → what your answer suggests → your own words → model answer → new version."""
    L = S.loop
    f, q, key = FAMS[L["fam"]], E.make(FAMS[L["fam"]], L["seed"]), f"L{L['n']}"
    rep = p["repair"].get(L["fam"])
    steps = ["1 Try it", "2 Find the error", "3 Explain it", "4 New version"]
    now = dict(try_=0, hint=1, why=1, explain=2, right=3).get(L["stage"].replace("try", "try_"), 0)
    st.caption("  →  ".join(f"**{s}**" if k == now else s for k, s in enumerate(steps)) + "  →  5 Prove it on another day")
    head = f"{tname(f['topic'])} · {f['title']}"
    if rep and rep["wrong"]:
        head += f" · 🔧 in repair, proof {len(rep['proofs'])} of {P.PROOFS}"
    st.markdown(f"##### {head}")

    if L["stage"] == "try":
        with st.form(f"{key}t", border=True):
            show_question(q, key)
            ans = fields_input(q, key)
            why = st.radio("How did you get there?", REASONS, index=None, horizontal=True, key=f"{key}r", help="Be honest: a lucky guess is not knowledge, so it comes back later.")
            ok = st.form_submit_button("Check my answer", type="primary")
        if ok:
            if not any(ans):
                st.warning("Give an answer first. A wrong try is more useful than no try.")
            elif why is None:
                st.warning("Also choose how you got there. It helps to find out what went wrong.")
            else:
                L["first"], L["reason"] = ans, why
                score = E.grade(q, ans)[1]
                L["result"] = P.record(p, L["fam"], f["topic"], score, TODAY, guessed=why == REASONS[4])
                L["stage"] = "right" if score > .999 else "hint"
                rerun()

    elif L["stage"] == "hint":
        good, _ = E.grade(q, L["first"])
        n = len(good)
        st.warning("**Not yet.** " + (f"{sum(good)} of {n} parts are right. Which ones? Check each part again." if n > 1 else "Look at it again before I show you the error.") + f"\n\n💡 **Hint:** {q['hint']}")
        with st.form(f"{key}h", border=True):
            show_question(q, key)
            ans = fields_input(q, key + "s", L["first"])
            a, b = st.columns(2)
            again = a.form_submit_button("Check again", type="primary", width="stretch")
            stop = b.form_submit_button("Show me the error", width="stretch")
        if again and ans == L["first"]:
            st.warning("Nothing has changed yet. Use the hint, or choose **Show me the error**.")
        elif again or stop:
            L["second"] = ans if again else L["first"]
            L["stage"] = "why"
            rerun()

    elif L["stage"] == "why":
        fixed = E.grade(q, L["second"])[1] > .999
        (st.success if fixed else st.error)("**You found it yourself with the hint.** Now make sure you know what went wrong the first time." if fixed else "**Let's find the error.**")
        with st.container(border=True):
            show_question(q, key)
        for fl, a, b in zip(q["fields"], L["first"], L["second"]):
            if E.field_ok(fl, a) and E.field_ok(fl, b):
                continue
            bad = a if not E.field_ok(fl, a) else b
            seen = [bad] + ([b] if not E.field_ok(fl, b) and b != bad else [])
            with st.container(border=True):
                if fl["label"]:
                    st.markdown(f"**{fl['label']}**")
                for x in seen:
                    st.markdown(f"❌ You answered: **{shown(fl, x)}**")
                    st.markdown(f"🔎 **What this suggests:** {E.diagnose(fl, x)[0]}")
                st.markdown(f"✅ Right: **{E.right_text(fl)}**")
        sug = E.suggest_type(q, L["first"])
        ty = list(E.TYPES)
        typ = st.radio("**What kind of mistake was it?**", ty, index=ty.index(sug) if sug else None, format_func=lambda t: f"{E.TYPE_ICON[t]} {E.TYPES[t]}", horizontal=True, key=f"{key}y",
                       help="This is my suggestion. Change it if you know better.")
        note = st.text_area("**Explain it yourself:** in one sentence, why is the right answer right?", key=f"{key}w", placeholder="Because …", max_chars=400, height=80)
        a, b = st.columns(2)
        done = a.button("Compare with the model explanation", type="primary", width="stretch")
        skip = b.button("Skip writing this time", width="stretch")
        if done and not note.strip():
            st.warning("Write one sentence first. Explaining it in your own words is what makes it stick.")
        elif (done or skip) and not typ:
            st.warning("Choose the kind of mistake first.")
        elif done or skip:
            L["note"], L["type"] = note.strip(), typ
            P.log_mistake(p, L["fam"], L["seed"], [shown(x, a) for x, a in zip(q["fields"], L["first"])], typ, note.strip(), TODAY)
            p["xp"] += 5 if note.strip() else 0
            L["stage"] = "explain"
            rerun()

    elif L["stage"] == "explain":
        with st.expander("The question again"):
            show_question(q, key)
            for fl in q["fields"]:
                st.markdown(f"- {fl['label'] + ': ' if fl['label'] else ''}**{E.right_text(fl)}**")
        if L["note"]:
            a, b = st.columns(2)
            a.container(border=True).markdown("**Your words**\n\n" + L["note"])
            b.container(border=True).markdown("**Model explanation**\n\n" + q["x"])
            st.caption("Does your sentence contain the same reason? If not, say the model explanation out loud once.")
        else:
            st.container(border=True).markdown("**Model explanation**\n\n" + q["x"])
        st.markdown(f"{E.TYPE_ICON[L['type']]} **{E.TYPES[L['type']]}:** {E.TYPE_TIP[L['type']]}")
        sources(f)
        lab = TOPIC[f["topic"]]["lab"]
        a, b, c = st.columns(3)
        if a.button("🔁 Try a new version", type="primary", width="stretch"):
            loop_start(L["fam"], where, L["queue"])
            rerun()
        if lab:
            b.button(f"📉 See it in a graph: {G.LABS[lab]['title']}", width="stretch", on_click=go, args=("📉 Graph labs",), kwargs=dict(lab=lab))
        if c.button("📖 Go to the lesson" if where.startswith("open:") else "Later: next question", width="stretch"):
            loop_next(where, next_fam)
            rerun()

    else:
        r = L["result"]
        if r == "cleared":
            st.balloons()
            st.success("🏅 **Mistake cleared!** You solved new versions on two different days. +40 XP")
        elif r == "proof":
            st.success(f"✅ **Right, and in a new version.** Proof {len(rep['proofs']) if rep else 1} of {P.PROOFS} is done. The next one counts from tomorrow, so your memory has to work.")
        elif r == "guess":
            st.warning("✅ Right, but you said it was a guess. It goes to the repair shop, so you can prove it with a new version.")
        else:
            st.success("✅ **Right!** +10 XP" + (" Two options looked right to you, so read why the others are wrong." if L["reason"] == REASONS[3] else ""))
        with st.container(border=True):
            show_question(q, key)
            show_solution(q, L["first"], full=True)
        a, b = st.columns(2)
        if a.button("📖 Go to the lesson" if where.startswith("open:") else "Next question ➡", type="primary", width="stretch"):
            loop_next(where, next_fam)
            rerun()
        if b.button("🔁 Another version of this one", width="stretch"):
            loop_start(L["fam"], where, L["queue"])
            rerun()


def loop_next(where, next_fam):
    L = S.loop
    if where.startswith("open:"):
        S.loop, S.next_step = dict(where="", n=L["n"]), "2 Lesson"
    elif L["queue"]:
        loop_start(L["queue"][0], where, L["queue"][1:])
    else:
        f = next_fam() if next_fam else None
        if f:
            loop_start(f, where)
        else:
            S.loop = dict(where="", n=L["n"])


def pick(topics, only=None):
    """Next idea to practise: new ones first, then repairs that are due, then the longest unseen."""
    last = S.get("loop", {}).get("fam")
    pool = [f for f in FAMS if FAMS[f]["topic"] in topics and f != last and (only is None or only(FAMS[f]))] or [f for f in FAMS if FAMS[f]["topic"] in topics]
    due = [f for f in P.due(p, TODAY) if f in pool]
    new = [f for f in pool if f not in p["seeds"]]
    if due and (not new or random.random() < .4):
        return random.choice(due)
    if new:
        return random.choice(new)
    return min(pool, key=lambda f: (p["best"].get(f, ""), random.random()))


# ───────────────────────── pages ─────────────────────────
def page_home():
    st.title("📈 IECO Exam Quest")
    st.markdown("Economics for the BFH module **IECO**, built around how you learn: **try it → find the error → explain it yourself → try a new version → prove it on another day.**")
    due, cards = P.due(p, TODAY), sum(P.card_due(p, i, TODAY) and str(i) in p["cards"] for i in range(len(C["cards"])))
    m = {t["id"]: P.mastery(p, t["id"], FAMS) for t in TOPICS}
    nxt = next((t["id"] for t in TOPICS if t["id"] not in p["learned"]), min(m, key=m.get))
    a, b, c, d = st.columns(4)
    a.metric("Ideas solved", f"{sum(f in p['best'] for f in FAMS)} / {len(FAMS)}")
    b.metric("In repair", len(p["repair"]))
    c.metric("Mistakes cleared", len(p["cleared"]))
    d.metric("Day streak", f"🔥 {P.streak(p, TODAY)}")
    st.subheader("Today's route")
    a, b, c = st.columns(3)
    with a.container(border=True):
        st.markdown(f"**1 · Repair**\n\n{len(due)} idea{'s' * (len(due) != 1)} can earn a proof today." if due else "**1 · Repair**\n\nNothing to repair right now.")
        st.button("🔧 Open the repair shop", on_click=go, args=("🔧 Repair shop",), width="stretch", disabled=not p["repair"], type="primary" if due else "secondary")
    with b.container(border=True):
        st.markdown(f"**2 · New topic**\n\n{tname(nxt)}")
        st.button("🗺️ Start this topic", on_click=go, args=("🗺️ Quest map",), kwargs=dict(topic=nxt, step="1 Try first"), width="stretch", type="secondary" if due else "primary")
    with c.container(border=True):
        st.markdown(f"**3 · Refresh**\n\n{cards} flashcard{'s' * (cards != 1)} to repeat" if cards else "**3 · Refresh**\n\nStart with some new flashcards.")
        st.button("🃏 Flashcards", on_click=go, args=("🃏 Flashcards",), width="stretch")
    st.subheader("Your map")
    for area in ("Micro", "Macro"):
        st.markdown(f"**{area}economics**")
        cols = st.columns(3)
        for k, t in enumerate(x for x in TOPICS if x["area"] == area):
            with cols[k % 3].container(border=True):
                r = sum(FAMS[f]["topic"] == t["id"] for f in p["repair"])
                st.button(f"{t['icon']} {t['title']}" + (" ⭐" if p["bosses"].get(t["id"], 0) >= 80 else ""), key=f"map_{t['id']}", on_click=go, args=("🗺️ Quest map",), kwargs=dict(topic=t["id"], step="1 Try first" if t["id"] not in p["learned"] else "4 Practise"), width="stretch")
                st.progress(m[t["id"]], text=f"{m[t['id']]:.0%} solved" + (f" · 🔧 {r}" if r else ""))


def page_quest():
    st.title("🗺️ Quest map")
    if S.get("topic") not in TOPIC:
        S.topic = TOPICS[0]["id"]
    S.topic = S.topic                                       # keep the choice when this page is left
    tid = st.selectbox("Topic", list(TOPIC), format_func=lambda i: ("⭐ " if p["bosses"].get(i, 0) >= 80 else "") + tname(i), key="topic")
    t = TOPIC[tid]
    steps = ["1 Try first", "2 Lesson", "3 Graph", "4 Practise", "5 Boss"]
    if not t["lab"]:
        steps.remove("3 Graph")
    if "next_step" in S:
        S.step = S.pop("next_step")
    if S.get("step") not in steps:
        S.step = steps[0]
    S.step = S.step
    step = st.segmented_control("Step", steps, key="step", required=True, label_visibility="collapsed")
    if step == "1 Try first":
        st.markdown("Try this question **before** the lesson. It is fine to be wrong: you will know what to look for.")
        w = f"open:{tid}"
        if S.get("loop", {}).get("where") != w:
            loop_start(t["open"], w)
        loop(w)
        if S.get("loop", {}).get("stage") in ("right", "explain", None):
            if tid not in p["learned"]:
                p["learned"].append(tid)
    elif step == "2 Lesson":
        if tid not in p["learned"]:
            st.info("Tip: do step 1 first. A question you got wrong makes the lesson easier to remember.")
        st.subheader(tname(tid))
        st.caption(f"📚 {t['src']}")
        speak(t["title"] + ". " + " ".join(t["points"]) + " Watch out: " + " ".join(t["traps"]), "▶ Read the lesson aloud")
        st.markdown("\n".join(f"- {x}" for x in t["points"]))
        for x in t["traps"]:
            st.warning(f"**Trap:** {x}")
        st.success(f"**In short:** {t['say']}")
        a, b = st.columns(2)
        if t["lab"]:
            a.button("📉 Move the graph", on_click=go, args=("🗺️ Quest map",), kwargs=dict(step="3 Graph"), width="stretch")
        b.button("✏️ Practise", on_click=go, args=("🗺️ Quest map",), kwargs=dict(step="4 Practise"), type="primary", width="stretch")
    elif step == "3 Graph":
        lab_view(t["lab"])
    elif step == "4 Practise":
        w = f"topic:{tid}"
        if S.get("loop", {}).get("where") != w:
            loop_start(pick([tid]), w)
        loop(w, lambda: pick([tid]))
    else:
        boss(tid)


def boss(tid):
    B = S.get("boss")
    if not B or B["tid"] != tid:
        ids = [f for f in FAMS if FAMS[f]["topic"] == tid]
        random.shuffle(ids)
        items = [(f, P.next_seed(p, f)) for f in (ids * 5)[:5]]
        B = S.boss = dict(tid=tid, items=items, done=False, n=S.get("boss", {}).get("n", 0) + 1)
    st.subheader(f"🐉 Boss battle: {t_title(tid)}")
    st.markdown(f"Five questions without hints. **80%** or more earns the ⭐. Your best: {p['bosses'].get(tid, 0)}%")
    qs = [E.make(FAMS[f], s) for f, s in B["items"]]
    if not B["done"]:
        with st.form(f"boss{B['n']}"):
            ans = []
            for k, q in enumerate(qs):
                with st.container(border=True):
                    st.markdown(f"**{k+1}.** {FAMS[q['fam']]['title']}")
                    show_question(q, f"B{B['n']}_{k}")
                    ans.append(fields_input(q, f"B{B['n']}_{k}"))
            if st.form_submit_button("⚔️ Fight", type="primary"):
                B["ans"], B["done"] = ans, True
                items = [finish_item(q, a, 1) for q, a in zip(qs, ans)]
                B["pct"] = round(100 * sum(i["score"] for i in items) / 5)
                old = p["bosses"].get(tid, 0)
                p["bosses"][tid] = max(old, B["pct"])
                p["xp"] += 50 if B["pct"] >= 80 > old else 0
                store_attempt(f"Boss: {TOPIC[tid]['title']}", items)
                rerun()
        return
    if B["pct"] >= 80:
        st.balloons()
        st.success(f"🏆 Boss beaten with {B['pct']}%")
    else:
        st.info(f"{B['pct']}%. The ideas you missed are now in the repair shop. Repair them, then come back.")
    for k, (q, a) in enumerate(zip(qs, B["ans"])):
        with st.expander(f"{'✅' if E.grade(q, a)[1] > .999 else '❌'} {k+1}. {FAMS[q['fam']]['title']}"):
            show_question(q, f"BR{B['n']}_{k}")
            show_solution(q, a)
    if st.button("🔁 New boss with new versions"):
        S.boss = dict(tid="", n=B["n"])
        rerun()


def t_title(i):
    return TOPIC[i]["title"]


def finish_item(q, ans, pts):
    """Grade one question of a boss, a lightning round or an exam. Mistakes go to the repair shop."""
    score = E.grade(q, ans)[1]
    fam = FAMS[q["fam"]]
    P.record(p, q["fam"], fam["topic"], score, TODAY)
    if score < .999 and any(ans):
        P.log_mistake(p, q["fam"], q["seed"], [shown(f, a) for f, a in zip(q["fields"], ans)], E.suggest_type(q, ans) or "c", "", TODAY)
    return dict(fam=q["fam"], seed=q["seed"], pts=pts, ans=ans, score=score)


def store_attempt(kind, items, written=(), minutes=None):
    total = sum(i["pts"] for i in items) + sum(w["pts"] for w in written)
    got = sum(i["pts"] * i["score"] for i in items) + sum(w["got"] for w in written)
    p["attempts"].append(dict(when=f"{TODAY:%d %b %Y}, {local_time()}", kind=kind, items=items, written=list(written), got=round(got, 2), total=total, minutes=minutes))


def local_time():
    try:
        return f"{dt.datetime.now(ZoneInfo(st.context.timezone)):%H:%M}"
    except Exception:
        return f"{dt.datetime.now():%H:%M}"


def page_practice():
    st.title("✏️ Mixed practice")
    a, b = st.columns([3, 2])
    S.setdefault("pt", [])
    S.pt = S.pt
    ts = a.multiselect("Topics (empty = all)", list(TOPIC), format_func=tname, key="pt")
    S.setdefault("pk", "Everything")
    S.pk = S.pk
    kind = b.segmented_control("Kind", ["Everything", "Concepts", "Numbers"], key="pk", required=True)
    only = {"Everything": None, "Concepts": lambda f: not E.is_number(f), "Numbers": E.is_number}[kind]
    ts = ts or list(TOPIC)
    ids = [f for f in FAMS if FAMS[f]["topic"] in ts and (not only or only(FAMS[f]))]
    if not ids:
        st.info("These topics have no questions of this kind. Choose another kind or topic.")
        return
    w = "practice:" + ",".join(ts) + kind
    if S.get("loop", {}).get("where") != w:
        loop_start(pick(ts, only), w)
    loop(w, lambda: pick(ts, only))


def page_repair():
    st.title("🔧 Repair shop")
    st.markdown("A mistake is only cleared when you solve **new versions on two different days**. If you get one wrong, the proofs start again.")
    if S.get("loop", {}).get("where") == "repair":
        if st.button("⬅ Back to the list"):
            S.loop = dict(where="", n=S.loop["n"])
            rerun()
        loop("repair")
        return
    due = P.due(p, TODAY)
    if not p["repair"]:
        st.success("Nothing to repair. 🎉 Practise something new, or take a boss battle.")
        return
    if due and st.button(f"▶ Repair all {len(due)} that are due today" if len(due) > 1 else "▶ Repair the one that is due today", type="primary"):
        loop_start(due[0], "repair", due[1:])
        rerun()
    for f, r in sorted(p["repair"].items(), key=lambda kv: (kv[0] not in due, kv[1]["opened"])):
        with st.container(border=True):
            a, b, c = st.columns([5, 3, 2], vertical_alignment="center")
            tag = f"{E.TYPE_ICON[r['type']]} {E.TYPES[r['type']]}" if r["type"] else "🎲 Lucky guess" if r.get("guessed") else "❔ Type not chosen"
            a.markdown(f"**{FAMS[f]['title']}**  \n{tname(FAMS[f]['topic'])}")
            b.markdown(f"{tag}  \nProofs: {'🟢' * len(r['proofs'])}{'⚪' * (P.PROOFS - len(r['proofs']))}")
            if f in due:
                if c.button("Repair now", key=f"rep_{f}", width="stretch"):
                    loop_start(f, "repair")
                    rerun()
            else:
                c.caption("⏳ Next proof from tomorrow")


def reading(v):
    return "no value" if v != v else f"{v:,.2f}".replace(",", "'").rstrip("0").rstrip(".") if abs(v) > 5e-3 else "0"


def lab_view(lid):
    lab = G.LABS[lid]
    st.subheader(f"{lab['icon']} {lab['title']}")
    st.caption(f"📚 {lab['src']}")
    S.setdefault(f"mode_{lid}", "🔮 Predict first")
    S[f"mode_{lid}"] = S[f"mode_{lid}"]
    how = st.segmented_control("Mode", ["🔮 Predict first", "🎛️ Move it yourself"], key=f"mode_{lid}", required=True, label_visibility="collapsed")
    if how == "🔮 Predict first":
        done = p["labs"].setdefault(lid, [])
        n = len(lab["challenges"])
        k = min(S.get(f"ch_{lid}", 0), n - 1)
        c = lab["challenges"][k]
        base = {**G.defaults(lab), **c["base"]}
        after = {**base, **c["change"]}
        lock = S.get(f"lock_{lid}_{k}")
        st.markdown(f"**Prediction {k+1} of {n}** {'✅' if k in done else ''}\n\n### {c['story']}")
        a, b = st.columns([3, 2])
        with a:
            st.altair_chart(G.lab_chart(lid, after if lock else base, MODE, base if lock else None), width="stretch", key=f"c_{lid}_{k}_{bool(lock)}", alt=f"{lab['title']}: graph. The numbers are listed next to it.")
            if lock and lid != "multiplier":
                st.caption("Dashed and pale = before. Hover over a curve to read exact values.")
        with b:
            if not lock:
                st.markdown("**What will happen?** Decide before you see it.")
                with st.form(f"pred_{lid}_{k}"):
                    g = [st.radio(x, ["rises", "stays the same", "falls"], index=None, horizontal=True, key=f"pr_{lid}_{k}_{j}") for j, x in enumerate(c["ask"])]
                    if st.form_submit_button("🔒 Lock my prediction and show me", type="primary"):
                        if None in g:
                            st.warning("Make a prediction for every line.")
                        else:
                            S[f"lock_{lid}_{k}"] = g
                            P.touch(p, TODAY)
                            if k not in done:
                                p["xp"] += 5
                                if all(x == G.direction(lab, c, y) for x, y in zip(g, c["ask"])):
                                    p["xp"] += 5
                                    done.append(k)
                            rerun()
            else:
                r0, r1 = lab["calc"](base), lab["calc"](after)
                for x, y in zip(lock, c["ask"]):
                    t = G.direction(lab, c, y)
                    st.markdown(f"{'✅' if t == x else '❌'} **{y}** {t}: {reading(r0[y])} → {reading(r1[y])}" + ("" if t == x else f"  \nYou predicted: {x}"))
                st.info(c["why"])
                if any(x != G.direction(lab, c, y) for x, y in zip(lock, c["ask"])):
                    if st.button("🔁 Predict again", width="stretch"):
                        S.pop(f"lock_{lid}_{k}")
                        rerun()
            x, y = st.columns(2)
            if x.button("⬅ Previous", disabled=k == 0, key=f"pv_{lid}", width="stretch"):
                S[f"ch_{lid}"] = k - 1
                rerun()
            if y.button("Next ➡", disabled=k == n - 1, key=f"nx_{lid}", width="stretch", type="primary" if lock else "secondary"):
                S[f"ch_{lid}"] = k + 1
                rerun()
        return
    a, b = st.columns([3, 2])
    q = dict(lab.get("fixed", {}))
    with b:
        st.caption(lab["note"])
        for key, label, lo, hi, stp, d in lab["sliders"]:
            if any(isinstance(x, float) for x in (lo, hi, stp, d)):
                lo, hi, stp, d = float(lo), float(hi), float(stp), float(d)
            q[key] = st.toggle(label, d, key=f"sl_{lid}_{key}") if lo is None else st.slider(label, lo, hi, d, stp, key=f"sl_{lid}_{key}")
        r, r0 = lab["calc"](q), lab["calc"](G.defaults(lab))
        md_table([["", "Now", "At the start"]] + [[k, f"**{reading(v)}**", reading(r0[k])] for k, v in r.items()])
    with a:
        st.altair_chart(G.lab_chart(lid, q, MODE), width="stretch", key=f"f_{lid}", alt=f"{lab['title']}: graph. The numbers are in the table.")
        st.caption("Hover over a curve or a point to read exact values.")


def page_labs():
    st.title("📉 Graph labs")
    if S.get("lab") not in G.LABS:
        S.lab = "budget"
    S.lab = S.lab
    lid = st.selectbox("Lab", list(G.LABS), key="lab", format_func=lambda i: f"{G.LABS[i]['icon']} {G.LABS[i]['title']}" + (" ✅" if len(p["labs"].get(i, [])) == len(G.LABS[i]["challenges"]) else ""))
    lab_view(lid)


def page_cards():
    st.title("🃏 Flashcards")
    ts = st.multiselect("Topics (empty = all)", list(TOPIC), format_func=tname, key="ct")
    ids = [i for i, c in enumerate(C["cards"]) if not ts or c["topic"] in ts]
    due = [i for i in ids if P.card_due(p, i, TODAY)]
    new = sum(str(i) not in p["cards"] for i in due)
    known = sum(p["cards"].get(str(i), {}).get("box", 0) >= 3 for i in ids)
    st.caption(f"**{len(due) - new}** to repeat · **{new}** new · **{known}** of {len(ids)} well known. Cards you know come back after 1, 3, 7 and 14 days.")
    if not due:
        st.success("All cards are done for today. Come back tomorrow.")
        return
    if S.get("card") not in due:
        S.card = min(due, key=lambda i: (str(i) not in p["cards"], random.random()))
        S.flip = False
    c = C["cards"][S.card]
    with st.container(border=True):
        st.caption(tname(c["topic"]))
        st.markdown(f"### {c['front']}")
        if S.flip:
            st.markdown(f"#### {c['back']}")
    speak(c["front"] + ". " + (c["back"] if S.flip else ""), "🔊 Read the card")
    if not S.flip:
        if st.button("Say the answer, then flip 🔄", type="primary", width="stretch"):
            S.flip = True
            rerun()
        return
    a, b = st.columns(2)
    for col, lab_, knew in ((a, "😕 Not yet", False), (b, "😎 I knew it", True)):
        if col.button(lab_, width="stretch", type="primary" if knew else "secondary"):
            P.card_result(p, S.card, knew, TODAY)
            rest = [i for i in due if i != S.card]
            S.card, S.flip = (min(rest, key=lambda i: (str(i) not in p["cards"], random.random())) if rest else None), False
            rerun()


def page_lightning():
    st.title("⚡ Lightning round")
    R = S.get("lr")
    if not R or R["i"] >= len(R["items"]):
        if R:
            st.success(f"**{R['right']} of {len(R['items'])}** right · **{R['points']} points** (best: {p['light']})")
            st.caption("Everything you missed is in the repair shop. You can also look at the round under *Attempt review*.")
        st.markdown("Ten quick questions, one click each. A streak multiplies your points, and answers within 20 seconds earn a bonus.")
        ts = st.multiselect("Topics (empty = all)", list(TOPIC), format_func=tname, key="lt")
        if st.button("▶ Start", type="primary"):
            pool = [(f, k) for f, v in FAMS.items() if v["versions"] and (not ts or v["topic"] in ts) for k, x in enumerate(v["versions"]) if x["opts"]]
            fams = list({f for f, _ in pool})
            random.shuffle(fams)
            items = [(f, random.choice([k for g, k in pool if g == f]) + len(FAMS[f]["versions"]) * random.randrange(50)) for f in (fams * 10)[:10]]
            S.lr = dict(items=items, i=0, right=0, streak=0, points=0, t0=time.time(), ans=None, log=[])
            rerun()
        return
    f, s = R["items"][R["i"]]
    q = E.make(FAMS[f], s)
    a, b, c = st.columns(3)
    a.metric("Question", f"{R['i'] + 1} / {len(R['items'])}")
    b.metric("Points", R["points"])
    c.metric("Streak", f"🔥 {R['streak']}  ×{1 + min(R['streak'], 4) * .5:g}")
    st.caption(tname(FAMS[f]["topic"]))
    st.markdown(f"#### {q['q']}" if "|" not in q["q"] else q["q"])
    if R["ans"] is None:
        for k, o in enumerate(q["fields"][0]["opts"]):
            if st.button(o[0], key=f"lr_{R['i']}_{k}", width="stretch"):
                R["ans"] = o[0]
                R["log"].append(finish_item(q, [o[0]], 1))
                if o[1]:
                    R["points"] += int((100 + 50 * (time.time() - R["t0"] < 20)) * (1 + min(R["streak"], 4) * .5))
                    R["streak"] += 1
                    R["right"] += 1
                else:
                    R["streak"] = 0
                rerun()
    else:
        show_solution(q, [R["ans"]])
        if st.button("Next ➡", type="primary"):
            R.update(i=R["i"] + 1, ans=None, t0=time.time())
            if R["i"] >= len(R["items"]):
                p["light"] = max(p["light"], R["points"])
                store_attempt("Lightning round", R["log"])
            rerun()


def page_sort():
    st.title("🧩 Sort it")
    so = {s["id"]: s for s in C["sorts"]}
    i = st.selectbox("Game", list(so), format_func=lambda i: ("✅ " if p["sorts"].get(i) == len(so[i]["items"]) else "") + f"{TOPIC[so[i]['topic']]['icon']} {so[i]['title']}")
    s = so[i]
    n = S.setdefault("sort_n", 0)
    order = random.Random(f"{i}{n}").sample(s["items"], len(s["items"]))
    with st.form(f"so{i}{n}"):
        got = [st.radio(t, s["bins"], index=None, horizontal=True, key=f"so_{i}_{n}_{k}") for k, (_, t, _) in enumerate(order)]
        ok = st.form_submit_button("Check", type="primary")
    if ok:
        right = 0
        for (b, t, why), g in zip(order, got):
            good = g == s["bins"][b]
            right += good
            st.markdown(f"{'✅' if good else '❌'} **{t}** → {s['bins'][b]}. {why}" + ("" if good else f"  \nYou: {g or 'no answer'}"))
        st.metric("Score", f"{right} / {len(order)}")
        P.touch(p, TODAY)
        if right > p["sorts"].get(i, 0):
            p["xp"] += 5 * (right - p["sorts"].get(i, 0))
            p["sorts"][i] = right
        autosave()
        if right == len(order):
            st.balloons()
    if st.button("🔀 Shuffle and play again"):
        S.sort_n += 1
        rerun()


def page_written():
    st.title("✍️ Written answers")
    st.markdown("The example exams also have short written answers. Write first, then mark yourself with the checklist.")
    W = {w["id"]: w for w in C["written"]}
    i = st.selectbox("Task", list(W), format_func=lambda i: ("✅ " if p["written"].get(i, 0) >= .99 else "") + f"{TOPIC[W[i]['topic']]['icon']} {W[i]['q'][:90]}…", key="wt")
    w = W[i]
    with st.container(border=True):
        st.markdown(f"**{w['q']}**")
        st.caption(f"{w['points']} point{'s' * (w['points'] > 1)} · 📚 {w['src']}")
        txt = st.text_area("Your answer", key=f"wa_{i}", height=140, max_chars=2000)
    if st.button("Compare with the model answer", type="primary", disabled=S.get("wopen") == i):
        if len(txt.split()) < 5:
            st.warning("Write at least one sentence first, even if you are not sure.")
        else:
            S.wopen = i
            rerun()
    if S.get("wopen") == i:
        st.success("**Model answer:** " + w["model"])
        st.markdown("**Which points are in *your* text?** Be strict.")
        got = [st.checkbox(c, key=f"wc_{i}_{k}") for k, c in enumerate(w["checks"])]
        if st.button("Save my marks"):
            share = sum(got) / len(got)
            p["xp"] += 10 if i not in p["written"] else 3
            p["written"][i] = share
            P.touch(p, TODAY)
            autosave()
            st.info(f"{share * w['points']:.1f} of {w['points']} points." + ("" if share > .99 else " Read the missing point aloud, then write the answer again tomorrow."))


# ───────────────────────── exam ─────────────────────────
EXAMS = {"Full exam: 52 points in 90 minutes": dict(minutes=90, plan=dict(mc=10, tf=5, micro=(2, 5), macro=(6, 3), written=9)),
         "Short exam: 20 points in 35 minutes": dict(minutes=35, plan=dict(mc=6, tf=2, micro=(1, 4), macro=(2, 3), written=2))}


def build_exam(plan):
    def static(kind, n):
        by = {}
        for f, v in FAMS.items():
            for k, x in enumerate(v["versions"] or []):
                if x[kind]:
                    by.setdefault(f, []).append(k)
        fs = list(by)
        random.shuffle(fs)
        out, used = [], {}
        for f in sorted(fs, key=lambda f: used.get(FAMS[f]["topic"], 0)):         # spread over the topics
            t = FAMS[f]["topic"]
            if used.get(t, 0) and len({FAMS[g]["topic"] for g in fs}) > len(used):
                continue
            used[t] = used.get(t, 0) + 1
            out.append((f, random.choice(by[f]) + len(FAMS[f]["versions"]) * random.randrange(100)))
            if len(out) == n:
                break
        return out

    def number(area, n):
        fs = [f for f, v in FAMS.items() if v["gen"] and TOPIC[v["topic"]]["area"] == area]
        ts = random.sample(sorted({FAMS[f]["topic"] for f in fs}), n)
        return [(random.choice([f for f in fs if FAMS[f]["topic"] == t]), random.randrange(10 ** 6)) for t in ts]

    sec = [("Section 1 · Multiple choice", [(f, s, 1) for f, s in static("opts", plan["mc"])]),
           ("Section 2 · True or false (part marks)", [(f, s, 1) for f, s in static("tf", plan["tf"])]),
           ("Section 3 · Markets and firms", [(f, s, plan["micro"][1]) for f, s in number("Micro", plan["micro"][0])]),
           ("Section 4 · Macroeconomics", [(f, s, plan["macro"][1]) for f, s in number("Macro", plan["macro"][0])])]
    wr, left = [], plan["written"]
    for w in random.sample(C["written"], len(C["written"])):
        if w["points"] <= left and (left - w["points"] != 1 or any(x["points"] == 1 for x in C["written"] if x["id"] != w["id"] and x["id"] not in wr)):
            wr.append(w["id"])
            left -= w["points"]
        if not left:
            break
    if left:                                                                    # could not fill it exactly: try again
        return build_exam(plan)
    return sec, wr


def page_exam():
    st.title("📝 Exam simulator")
    X = S.get("exam")
    W = {w["id"]: w for w in C["written"]}
    if not X:
        st.markdown("The sections and points follow an older example exam: 52 points in 90 minutes. The questions are my own and new every time. "
                    "**Your real exam may look different**, so check the current rules with your professor.")
        kind = st.radio("Length", list(EXAMS))
        st.caption("The answers stay when you open another page, but not when you reload the browser.")
        if st.button("▶ Start the exam", type="primary"):
            sec, wr = build_exam(EXAMS[kind]["plan"])
            S.exam = dict(kind=kind, sec=sec, wr=wr, t0=time.time(), min=EXAMS[kind]["minutes"], stage="write", ans={}, wa={}, n=S.get("exam_n", 0) + 1)
            S.exam_n = S.exam["n"]
            rerun()
        old = [a for a in p["attempts"] if a["kind"].startswith(("Full", "Short"))]
        if old:
            st.subheader("Earlier exams")
            st.dataframe(pd.DataFrame([dict(When=a["when"], Exam=a["kind"].split(":")[0], Points=f"{a['got']:g} / {a['total']}", Percent=round(100 * a["got"] / a["total"]), Minutes=a["minutes"]) for a in old[::-1]]), hide_index=True, width="stretch")
        return
    if X["stage"] == "write":
        end = (X["t0"] + X["min"] * 60) * 1000
        fg = "#efefef" if MODE == "dark" else "#191919"
        st.iframe(f"""<div id="t" style="font:600 20px sans-serif;color:{fg}"></div><script>const e={end};function f(){{const s=Math.max(0,Math.round((e-Date.now())/1000));
document.getElementById("t").textContent=s>0?"⏱ "+Math.floor(s/60)+":"+String(s%60).padStart(2,"0")+" left":"⌛ Time is up. Hand in your exam."}}f();setInterval(f,1000)</script>""", height=34)
        k = 0
        for title, items in X["sec"]:
            st.subheader(title)
            for f, s, pts in items:
                q = E.make(FAMS[f], s)
                with st.container(border=True):
                    st.markdown(f"**Question {k+1}** · {pts} point{'s' * (pts > 1)}")
                    show_question(q, f"X{X['n']}_{k}")
                    X["ans"][k] = fields_input(q, f"X{X['n']}_{k}", X["ans"].get(k))
                k += 1
        st.subheader("Section 5 · Short written answers")
        for i in X["wr"]:
            with st.container(border=True):
                st.markdown(f"**Question {k+1}** · {W[i]['points']} point{'s' * (W[i]['points'] > 1)}\n\n{W[i]['q']}")
                X["wa"][i] = st.text_area("Your answer", value=X["wa"].get(i, ""), key=f"XW{X['n']}_{i}", height=110, max_chars=2000)
            k += 1
        empty = sum(not any(a) for a in X["ans"].values()) + sum(not t.strip() for t in X["wa"].values())
        if empty:
            st.caption(f"{empty} of {k} questions have no answer yet.")
        a, b = st.columns([3, 1])
        if a.button("📨 Hand in", type="primary", width="stretch"):
            X["used"] = round((time.time() - X["t0"]) / 60, 1)
            X["stage"] = "mark"
            rerun()
        with b.popover("Give up", width="stretch"):
            st.write("Delete this exam without a result?")
            if st.button("Yes, delete it"):
                S.pop("exam")
                rerun()
        return
    if X["stage"] == "mark":
        st.subheader("Mark your written answers")
        st.markdown("Tick only what is really in your text.")
        checks = {}
        for i in X["wr"]:
            w = W[i]
            with st.container(border=True):
                st.markdown(f"**{w['q']}** ({w['points']} P)")
                st.markdown("Your answer:")
                st.text(X["wa"][i].strip() or "no answer")
                st.markdown("**Model answer:** " + w["model"])
                checks[i] = [st.checkbox(c, key=f"XC{X['n']}_{i}_{j}", disabled=not X["wa"][i].strip()) for j, c in enumerate(w["checks"])]
        if st.button("Show my result", type="primary"):
            flat = [x for _, it in X["sec"] for x in it]
            items = [finish_item(E.make(FAMS[f], s), X["ans"][k], pts) for k, (f, s, pts) in enumerate(flat)]
            written = [dict(id=i, text=X["wa"][i].strip(), checks=c, pts=W[i]["points"], got=round(W[i]["points"] * sum(c) / len(c), 2)) for i, c in checks.items()]
            store_attempt(X["kind"], items, written, X["used"])
            p["xp"] += 30
            X["stage"], X["idx"] = "done", len(p["attempts"]) - 1
            rerun()
        return
    A = p["attempts"][X["idx"]]
    pct = 100 * A["got"] / A["total"]
    a, b, c = st.columns(3)
    a.metric("Result", f"{A['got']:g} / {A['total']}", f"{pct:.0f}%", delta_color="off")
    b.metric("Time", f"{A['minutes']:g} min", f"limit {X['min']} min", delta_color="off")
    c.metric("To repair", sum(i["score"] < .999 for i in A["items"]))
    if A["minutes"] > X["min"]:
        st.warning("You were over the time limit. In the exam, collect the quick points first.")
    st.markdown("**Points by topic**")
    by = {}
    for i in A["items"]:
        x = by.setdefault(FAMS[i["fam"]]["topic"], [0, 0])
        x[0] += i["score"] * i["pts"]
        x[1] += i["pts"]
    bar_table([(tname(t), 100 * g / n, f"{g:.1f} / {n}") for t, (g, n) in sorted(by.items(), key=lambda kv: kv[1][0] / kv[1][1])], "Share of points (%)", 100)
    a, b = st.columns(2)
    a.button("🔎 Review this exam", type="primary", width="stretch", on_click=go, args=("🔎 Attempt review",), kwargs=dict(att=X["idx"]))
    if b.button("🔁 New exam", width="stretch"):
        S.pop("exam")
        rerun()


def bar_table(rows, title, top=None):
    """Horizontal bars with the value written next to each bar."""
    c = G.PAL[MODE]
    d = pd.DataFrame(rows, columns=["name", "v", "t"])
    top = top or max(1, d.v.max())
    y = alt.Y("name:N", sort=None, title=None, axis=alt.Axis(labelLimit=260, labelColor=c["ink"], domain=False, ticks=False, labelFontSize=13))
    x = alt.X("v:Q", title=title, scale=alt.Scale(domain=[0, top * 1.12]), axis=alt.Axis(grid=False, domain=False, ticks=False, labels=False, titleColor=c["soft"]))
    b = alt.Chart(d).encode(y=y)
    st.altair_chart((b.mark_bar(color=c["blue"], height=16, cornerRadiusEnd=4).encode(x=x, tooltip=[alt.Tooltip("name:N", title=" "), alt.Tooltip("t:N", title=title)])
                     + b.mark_text(align="left", dx=6, color=c["ink"], fontSize=13).encode(x=x, text="t:N")).properties(height=34 * len(d) + 30).configure_view(stroke=None), width="stretch", alt=title)


def page_review():
    st.title("🔎 Attempt review")
    if not p["attempts"]:
        st.info("No attempts yet. Take an exam, a boss battle or a lightning round first.")
        return
    n = len(p["attempts"])
    if S.get("att") not in range(n):
        S.att = n - 1
    S.att = S.att
    i = st.selectbox("Attempt", range(n - 1, -1, -1), key="att", format_func=lambda i: f"{p['attempts'][i]['when']} · {p['attempts'][i]['kind']} · {p['attempts'][i]['got']:g} / {p['attempts'][i]['total']}")
    A = p["attempts"][i]
    kinds = {"All": lambda a, ok: True, "My mistakes": lambda a, ok: a and not ok, "Answered by me": lambda a, ok: a, "Not answered": lambda a, ok: not a}
    rows = [("q", it, any(it["ans"]), it["score"] > .999) for it in A["items"]] + [("w", w, bool(w["text"]), all(w["checks"])) for w in A["written"]]
    cnt = {k: sum(bool(fn(a, ok)) for _, _, a, ok in rows) for k, fn in kinds.items()}
    S.setdefault("rf", "All")
    S.rf = S.rf
    show = st.segmented_control("Show", list(kinds), key="rf", required=True, format_func=lambda k: f"{k} ({cnt[k]})")
    if not cnt[show]:
        st.success("Nothing here.")
    W = {w["id"]: w for w in C["written"]}
    for k, (kind, it, a, ok) in enumerate(rows):
        if not kinds[show](a, ok):
            continue
        with st.container(border=True):
            if kind == "q":
                q = E.make(FAMS[it["fam"]], it["seed"])
                st.markdown(f"**{'✅' if ok else '❌' if a else '⬜'} Question {k+1}** · {it['score'] * it['pts']:g} of {it['pts']} · {tname(FAMS[it['fam']]['topic'])}")
                show_question(q, f"R{i}_{k}")
                show_solution(q, it["ans"])
                if st.button("🔁 Try a new version", key=f"rv_{i}_{k}"):
                    loop_start(it["fam"], "repair")
                    S.jump = "🔧 Repair shop"
                    rerun()
            else:
                w = W[it["id"]]
                st.markdown(f"**{'✅' if ok else '❌' if a else '⬜'} Question {k+1}** · {it['got']:g} of {it['pts']} · {tname(w['topic'])}\n\n{w['q']}")
                st.text("You: " + (it["text"] or "no answer"))
                st.markdown("\n".join(f"- {'✅' if c else '❌'} {t}" for c, t in zip(it["checks"], w["checks"])))
                st.info("**Model answer:** " + w["model"])


def page_mistakes():
    st.title("🩺 My mistakes")
    M = p["mistakes"]
    if not M:
        st.info("No mistakes yet. They appear here as soon as you make some, and that is a good thing: each one shows what to learn next.")
        return
    cnt = {t: sum(m["type"] == t for m in M) for t in E.TYPES}
    top = max(cnt, key=cnt.get)
    st.markdown(f"### {E.TYPE_ICON[top]} Most common: {E.TYPES[top].lower()} ({cnt[top]} of {len(M)})\n{E.TYPE_TIP[top]}")
    bar_table([(E.TYPES[t], n, str(n)) for t, n in sorted(cnt.items(), key=lambda kv: -kv[1])], "Number of mistakes")
    days = sorted({m["day"] for m in M})
    if len(days) > 1:
        st.markdown("**By day**")
        md_table([["Day"] + [E.TYPES[t] for t in E.TYPES]] + [[f"{dt.date.fromisoformat(d):%d %b}"] + [sum(m["day"] == d and m["type"] == t for m in M) for t in E.TYPES] for d in days[-10:]])
    bt = {}
    for m in M:
        bt[FAMS[m["fam"]]["topic"]] = bt.get(FAMS[m["fam"]]["topic"], 0) + 1
    st.markdown("**By topic**")
    bar_table([(tname(t), n, str(n)) for t, n in sorted(bt.items(), key=lambda kv: -kv[1])[:8]], "Number of mistakes")
    st.markdown("**Your mistake diary**")
    ty = st.pills("Show only", list(E.TYPES), format_func=lambda t: E.TYPES[t], key="mt")
    L = [m for m in M[::-1] if not ty or m["type"] == ty]
    for k, m in enumerate(L[:40]):
        f = FAMS[m["fam"]]
        with st.expander(f"{E.TYPE_ICON[m['type']]} {dt.date.fromisoformat(m['day']):%d %b} · {f['title']}" + ("" if m["fam"] in p["repair"] else " · 🏅 cleared")):
            q = E.make(f, m["seed"])
            show_question(q, f"M{k}")
            st.markdown("You answered: " + " · ".join(f"**{g}**" for g in m["given"]))
            st.markdown("Right: " + " · ".join(f"**{E.right_text(x)}**" for x in q["fields"]))
            if m["note"]:
                st.markdown("Your explanation:")
                st.text(m["note"])
            st.info(q["x"])
    if len(L) > 40:
        st.caption(f"The newest 40 of {len(L)} are shown.")


def page_flags():
    st.title("🚩 Conflicts in your material")
    st.markdown("Some sources disagree. This is the order the game trusts them in:\n\n1. **Slides and class notes.** You can contest a mark with these.\n2. **Answer keys** of quizzes and example exams.\n3. **Cheat sheet.** If it differs from the slides, it is probably wrong.")
    for x in C["flags"]:
        with st.container(border=True):
            st.markdown(f"#### {x['title']}")
            flag_text(x)
    st.subheader("Where the content comes from")
    st.markdown("Every lesson and question names the slides behind it. The questions, numbers and explanations are written for this game. They are **not copied** from the exams or the quizzes. "
                "Content marked **extra** comes from an article and not from the lecture slides.")
    with st.expander("All traps on one page"):
        for t in TOPICS:
            st.markdown(f"- {t['icon']} {' '.join(t['traps'])}")


PAGES = {"🏠 Home": page_home, "🗺️ Quest map": page_quest, "✏️ Mixed practice": page_practice, "🔧 Repair shop": page_repair, "📉 Graph labs": page_labs, "🃏 Flashcards": page_cards,
         "⚡ Lightning round": page_lightning, "🧩 Sort it": page_sort, "✍️ Written answers": page_written, "📝 Exam simulator": page_exam, "🔎 Attempt review": page_review, "🩺 My mistakes": page_mistakes,
         "🚩 Conflicts & sources": page_flags}

with st.sidebar:
    st.title("📈 IECO Exam Quest")
    lv = min(p["xp"] // 300, len(LEVELS) - 1)
    st.markdown(f"**Level {lv + 1} · {LEVELS[lv]}**")
    st.progress(min(1.0, (p["xp"] - 300 * lv) / 300), text=f"{p['xp']} XP")
    if "jump" in S:
        S.page = S.pop("jump")
    page = st.radio("Choose a mode", list(PAGES), key="page", format_func=lambda x: x + (f" ({len(p['repair'])})" if x.startswith("🔧") and p["repair"] else ""))
    st.divider()
    d = st.date_input("Exam date", dt.date.fromisoformat(p["exam_date"]) if p["exam_date"] else None, format="DD.MM.YYYY", key=f"ed{S.get('gen', 0)}")
    p["exam_date"] = d.isoformat() if d else None
    if d:
        n = (d - TODAY).days
        st.info(f"⏳ **{n} day{'s' * (n != 1)}** until the exam" if n > 0 else "🍀 **Today is the exam. Good luck!**" if n == 0 else "The exam date has passed 🎉")
    else:
        st.caption("Enter your exam date to see a countdown.")
    st.divider()
    st.caption({"file": "💾 Your progress is saved automatically on this computer.",
                "browser": "💾 Your progress is saved in **this browser** on this device. Nobody else can see it. To use another device, or before you delete browser data, save it as a file:",
                "": "⚠️ Progress is lost when you close this tab. Save it as a file:"}[SAVING])
    st.download_button("Save progress as a file", P.dumps(p), "ieco_progress.json", "application/json", width="stretch")
    if "old_text" in S:
        st.download_button("Download the old, unreadable progress", S.old_text, "ieco_old_progress.json", width="stretch")
    with st.expander("Load progress from a file"):
        up = st.file_uploader("Progress file", type="json", label_visibility="collapsed", key=f"up{S.get('gen', 0)}")
        if up is not None and st.button("Replace my current progress"):
            try:
                S.p = known(P.valid(json.loads(up.getvalue().decode("utf-8"))))
                S.gen = S.get("gen", 0) + 1
                for k in ("loop", "boss", "lr", "exam", "card"):
                    S.pop(k, None)
                rerun()
            except (ValueError, KeyError, TypeError, AttributeError) as e:
                S.p = p
                st.error(f"This file cannot be loaded. {e}")

if S.get("notice"):
    st.warning(S.notice)
if S.get("save_error"):
    st.error(f"Your progress could not be saved: {S.save_error}. Use **Save progress as a file** in the sidebar.")
if S.get("conflict"):
    st.warning("Your progress was changed in another tab or window. Which one do you want to keep?")
    a, b = st.columns(2)
    if a.button("Use the saved one"):
        for k in ("p", "sid", "conflict", "loop", "boss", "lr"):
            S.pop(k, None)
        S.gen = S.get("gen", 0) + 1
        st.rerun()
    if b.button("Keep this tab and overwrite"):
        S.stamp = stamp()
        S.force = True
        S.pop("conflict")
        rerun()

PAGES[page]()
autosave()
if SAVING == "browser":
    with slot:
        _, other = B.sync(S.sid, P.dumps(S.p), S.pop("force", False))
    if other and other["text"] != S.get("seen_conflict"):
        S.seen_conflict, S.conflict = other["text"], True
        st.rerun()
