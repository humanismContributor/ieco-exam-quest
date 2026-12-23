"""Keeps the progress of each visitor in their own browser (localStorage).
Used when the game runs on a website. Nothing is stored on the server."""
import streamlit as st

JS = """
const KEY = "ieco_exam_quest";
export default function ({ data, setStateValue }) {
  const w = window;
  try {
    if (w.__iecoSid !== data.sid) {              // a new visit: read first, never write before that
      w.__iecoSid = data.sid;
      w.__iecoLast = localStorage.getItem(KEY) || "";
      setStateValue("loaded", { sid: data.sid, text: w.__iecoLast });
      return;
    }
    if (!data.text || data.text === w.__iecoLast) return;
    const now = localStorage.getItem(KEY) || "";
    if (now !== w.__iecoLast && !data.force) {   // another tab has saved something else
      setStateValue("conflict", { sid: data.sid, text: now });
      return;
    }
    localStorage.setItem(KEY, data.text);
    w.__iecoLast = data.text;
  } catch (e) {
    setStateValue("loaded", { sid: data.sid, text: "", error: String(e) });
  }
}
"""


@st.cache_resource
def _component():
    return st.components.v2.component("ieco_browser_save", js=JS)


def sync(sid, text, force=False):
    """Sends the progress to the browser. Returns (what the browser had at the start, conflict)."""
    r = _component()(key="ieco_store", data=dict(sid=sid, text=text, force=force), height=1, on_loaded_change=lambda: None, on_conflict_change=lambda: None)
    pick = lambda v: v if v and v["sid"] == sid else None       # ignore answers for an older visit
    return pick(r.loaded), pick(r.conflict)
