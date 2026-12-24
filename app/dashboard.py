"""Policy benchmarking dashboard.  Run:  streamlit run app/dashboard.py

Reads only results/*.json (committed), so it works offline and without an
API key. If the local database exists, the source view also shows the cited
section of the stored document.
"""
from __future__ import annotations

import html
import json
import sqlite3
from collections import Counter
from pathlib import Path

import altair as alt
import streamlit as st

from policybench.mask import mask

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
DB = ROOT / "data" / "db" / "policybench.sqlite"

st.set_page_config(page_title="PolicyBench - payment integrity leads", layout="wide",
                   page_icon=":material/policy:", initial_sidebar_state="expanded")

INK, INK2, TEAL, AMBER, RED, LIGHT, GREY = "#0B2E4A", "#134A6E", "#167D7F", "#E09F3E", "#B53A2E", "#EEF3F6", "#5B6770"
PAYER_COLOR = {"UnitedHealthcare": "#1F5A96", "Aetna": "#7B3F8C", "Cigna": "#167D7F", "Medicare": "#5B6770"}

st.markdown(f"""
<style>
  html, body, [class*="css"] {{ font-family: "Segoe UI", system-ui, -apple-system, sans-serif; }}
  .block-container {{ padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1450px; }}
  h1, h2, h3, h4 {{ color: {INK}; letter-spacing: -.01em; }}
  section[data-testid="stSidebar"] {{ background: linear-gradient(180deg, {INK} 0%, {INK2} 100%); }}
  section[data-testid="stSidebar"] * {{ color: #E6EEF3; }}
  section[data-testid="stSidebar"] .stMultiSelect span[data-baseweb="tag"] {{ background: {TEAL}; }}
  section[data-testid="stSidebar"] [data-baseweb="select"] > div {{ background: rgba(255,255,255,.08); border-color: rgba(255,255,255,.2); }}
  .brand {{ font-size: 1.5rem; font-weight: 800; color: #fff; letter-spacing: -.02em; }}
  .brand span {{ color: {AMBER}; }}
  .side-note {{ font-size: .8rem; color: #B9CBD6 !important; line-height: 1.4; }}
  .legend-row {{ display: flex; align-items: center; gap: 8px; font-size: .85rem; margin: 4px 0; }}
  .dot {{ width: 11px; height: 11px; border-radius: 50%; display: inline-block; }}

  .hero {{ position: relative; overflow: hidden; border-radius: 18px; padding: 34px 36px 30px; margin: 6px 0 18px;
          background: radial-gradient(circle at 85% 20%, rgba(22,125,127,.55) 0, rgba(22,125,127,0) 45%),
                      radial-gradient(circle at 70% 120%, rgba(224,159,62,.35) 0, rgba(224,159,62,0) 40%),
                      linear-gradient(135deg, {INK} 0%, {INK2} 100%);
          box-shadow: 0 10px 30px rgba(11,46,74,.25); }}
  .hero .kicker {{ color: {AMBER}; font-weight: 700; letter-spacing: .12em; font-size: .78rem; }}
  .hero h1 {{ color: #fff; margin: 6px 0 10px; font-size: 2.35rem; line-height: 1.15; max-width: 900px; }}
  .hero p {{ color: #CFDDE6; margin: 0; font-size: 1.02rem; max-width: 980px; }}
  .hero .pills {{ margin-top: 16px; }}
  .hero .pill {{ display: inline-block; background: rgba(255,255,255,.12); color: #fff; border: 1px solid rgba(255,255,255,.18);
                border-radius: 999px; padding: 4px 12px; font-size: .8rem; margin: 0 6px 6px 0; }}

  .kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 14px; margin: 0 0 20px; }}
  .kpi {{ background: #fff; border: 1px solid #E1E8ED; border-radius: 14px; padding: 16px 18px;
         box-shadow: 0 2px 10px rgba(11,46,74,.06); position: relative; overflow: hidden; }}
  .kpi .v {{ font-size: 2.2rem; font-weight: 800; line-height: 1.05; }}
  .kpi .l {{ color: {GREY}; font-size: .85rem; margin-top: 2px; }}
  .kpi .glow {{ position: absolute; right: -30px; top: -30px; width: 90px; height: 90px; border-radius: 50%; opacity: .12; }}

  .spot {{ border-radius: 16px; padding: 18px 20px; color: #fff; height: 100%; box-shadow: 0 8px 22px rgba(11,46,74,.18); }}
  .spot .s-top {{ display: flex; justify-content: space-between; align-items: center; }}
  .spot .s-score {{ font-size: 2rem; font-weight: 800; }}
  .spot .s-topic {{ font-size: .75rem; letter-spacing: .1em; text-transform: uppercase; opacity: .85; }}
  .spot .s-title {{ font-weight: 700; font-size: 1.02rem; margin: 8px 0 8px; line-height: 1.3; }}
  .spot .s-why {{ font-size: .86rem; opacity: .9; }}

  .lead {{ display: grid; grid-template-columns: 74px 1fr; gap: 16px; background: #fff; border: 1px solid #E1E8ED;
          border-radius: 14px; padding: 14px 16px; margin: 10px 0 4px; box-shadow: 0 2px 8px rgba(11,46,74,.05); }}
  .lead:hover {{ box-shadow: 0 6px 18px rgba(11,46,74,.12); }}
  .score {{ border-radius: 12px; color: #fff; display: flex; flex-direction: column; align-items: center;
           justify-content: center; font-weight: 800; font-size: 1.35rem; line-height: 1; }}
  .score small {{ font-size: .62rem; font-weight: 600; opacity: .85; margin-top: 4px; letter-spacing: .06em; }}
  .lead-title {{ font-weight: 700; color: {INK}; font-size: 1.02rem; margin: 4px 0; }}
  .lead-why {{ color: #34414B; font-size: .9rem; }}
  .chip {{ display: inline-block; border-radius: 999px; padding: 2px 10px; font-size: .72rem; font-weight: 700;
          margin: 0 5px 3px 0; color: #fff; }}
  .chip.o {{ background: #fff !important; border: 1px solid #CBD6DE; color: {INK}; }}

  .card {{ background: #fff; border: 1px solid #DCE4EA; border-radius: 12px; padding: 14px 16px; height: 100%; }}
  .card .payer {{ font-weight: 800; font-size: 1.02rem; }}
  .card .val {{ font-family: ui-monospace, Consolas, monospace; background: {LIGHT}; border-radius: 6px;
               padding: 4px 8px; display: inline-block; margin: 6px 0; font-size: .88rem; }}
  .card .quote {{ color: #34414B; font-style: italic; font-size: .88rem; border-left: 3px solid {TEAL};
                 padding-left: 10px; margin: 8px 0 4px; }}
  .card .loc {{ color: {GREY}; font-size: .78rem; }}
  .muted {{ color: {GREY}; font-size: .85rem; }}
  .bar {{ background: #E3EAEF; border-radius: 6px; height: 8px; width: 100%; }}
  .bar > div {{ height: 8px; border-radius: 6px; }}
  .barrow {{ display: grid; grid-template-columns: 130px 1fr 44px; gap: 8px; align-items: center;
            font-size: .8rem; color: {GREY}; margin: 3px 0; }}
  .audit {{ background: #E7F3F3; border-radius: 10px; padding: 10px 14px; color: #0E4F50; font-size: .9rem; margin: 6px 0 10px; }}
  .note {{ background: #FBEFDC; border-radius: 10px; padding: 10px 14px; color: #5A3D10; font-size: .9rem; }}
  .section-h {{ display: flex; align-items: center; gap: 10px; margin: 18px 0 2px; }}
  .section-h h3 {{ margin: 0; }}
  div[data-baseweb="tab-list"] {{ gap: 6px; }}
  div[data-baseweb="tab-list"] button {{ background: {LIGHT}; border-radius: 10px 10px 0 0; padding: 6px 16px; }}
  div[data-baseweb="tab-list"] button[aria-selected="true"] {{ background: {INK}; }}
  div[data-baseweb="tab-list"] button[aria-selected="true"] p {{ color: #fff; }}
  div[data-baseweb="tab-list"] button p {{ font-size: .98rem; font-weight: 600; }}
  div[data-baseweb="tab-highlight"], div[data-baseweb="tab-border"] {{ display: none; }}
  div[data-testid="stExpander"] details {{ border-radius: 12px; border-color: #E1E8ED; }}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def _read(path: str, mtime: float):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load(name, default=None):
    p = RES / f"{name}.json"
    # the file time is part of the cache key, so a new pipeline run shows up on reload
    return _read(str(p), p.stat().st_mtime) if p.exists() else default


records = load("records", {})
findings = load("findings", [])
diffs = load("diffs", [])
summary = load("summary", {})
validation = load("validation")
validation_holdout = load("validation_holdout")

TOPIC_NAMES = {
    "bariatric_surgery": "Bariatric surgery", "hyperbaric_oxygen": "Hyperbaric oxygen",
    "vagus_nerve_stimulation": "Vagus nerve stimulation", "transcatheter_aortic_valve": "Transcatheter aortic valve",
    "negative_pressure_wound_therapy": "Negative pressure wound therapy", "cochlear_implants": "Cochlear implants",
    "epidural_steroid_injections": "Epidural steroid injections", "breast_reduction": "Breast reduction",
    "pay_rebundling": "Payment: rebundling", "pay_telehealth": "Payment: telehealth",
}
tn = lambda t: TOPIC_NAMES.get(t, t)
e = lambda v: html.escape(str(v))  # policy text is data: always escape before rendering as HTML

STATUS_COLOR = {"stated": TEAL, "not_stated": GREY, "needs_review": AMBER}
CHECK_COLOR = {"accepted": TEAL, "corrected": AMBER, "rejected": RED, "no_quote": AMBER}
KIND_COLOR = {"conflict": INK, "gap": TEAL, "stale": AMBER}
KIND_LABEL = {"conflict": "Conflict", "gap": "Not-stated gap", "stale": "Past review date"}


def fmt(v):
    if isinstance(v, list):
        return ", ".join(map(str, v[:25])) + (f" … (+{len(v) - 25})" if len(v) > 25 else "")
    return "—" if v is None else str(v)


def chip(text, color=None):
    if color is None:
        return f'<span class="chip o">{e(text)}</span>'
    return f'<span class="chip" style="background:{color}">{e(text)}</span>'


def score_color(s):
    return RED if s >= 75 else (AMBER if s >= 50 else TEAL)


def side_html(s):
    status, check = s.get("status"), s.get("check")
    pc = PAYER_COLOR.get(s["payer"], INK)
    out = [f'<div class="card" style="border-top:4px solid {pc}"><div class="payer" style="color:{pc}">{e(s["payer"])}</div>',
           f'<div class="val">{e(fmt(s.get("value")))}</div><div>',
           chip(status, STATUS_COLOR.get(status, GREY)) if status else "",
           chip(f"citation: {check}", CHECK_COLOR.get(check, GREY)) if check else "",
           f'<span class="muted">confidence {e(s.get("confidence"))}</span></div>']
    if s.get("quote"):
        out.append(f'<div class="quote">“{e(s["quote"])}”</div><div class="loc">{e(s.get("location") or "")}</div>')
    if s.get("only_here"):
        out.append(f'<div class="muted">Only here: {e(", ".join(s["only_here"]))}</div>')
    out.append(f'<div style="margin-top:8px"><a href="{e(s["url"])}" target="_blank">Open source document ↗</a></div></div>')
    return "".join(out)


def side_card(s):
    status, check = s.get("status"), s.get("check")
    pc = PAYER_COLOR.get(s["payer"], INK)
    parts = [f'<div class="card" style="border-top:4px solid {pc}"><div class="payer" style="color:{pc}">{e(s["payer"])}</div>',
             f'<div class="val">{e(fmt(s.get("value")))}</div><div>',
             chip(status, STATUS_COLOR.get(status, GREY)) if status else "",
             chip(f"citation: {check}", CHECK_COLOR.get(check, GREY)) if check else "",
             f'<span class="muted">confidence {e(s.get("confidence"))}</span></div>']
    if s.get("quote"):
        parts.append(f'<div class="quote">“{e(s["quote"])}”</div><div class="loc">{e(s.get("location") or "")}</div>')
    if s.get("only_here"):
        parts.append(f'<div class="muted">Only here: {e(", ".join(s["only_here"]))}</div>')
    parts.append(f'<div style="margin-top:8px"><a href="{e(s["url"])}" target="_blank">Open source document ↗</a></div></div>')
    st.markdown("".join(parts), unsafe_allow_html=True)


def bars(b):
    rows = []
    for label, key, col in (("Size", "size", INK), ("Payment relevance", "payment_relevance", TEAL),
                            ("Confidence", "confidence", AMBER)):
        v = float(b.get(key) or 0)
        rows.append(f'<div class="barrow"><span>{label}</span><div class="bar"><div style="width:{v * 100:.0f}%;'
                    f'background:{col}"></div></div><span>{v:.2f}</span></div>')
    return "".join(rows)


def payers_of(f):
    return list(dict.fromkeys(s["payer"] for s in f["sides"]))


def lead_card(f):
    sc = f["score"]
    meta = chip(KIND_LABEL[f["kind"]], KIND_COLOR[f["kind"]]) + chip(tn(f["topic"])) + "".join(
        chip(p, PAYER_COLOR.get(p, INK)) for p in payers_of(f))
    st.markdown(
        f'<div class="lead"><div class="score" style="background:{score_color(sc)}">{e(sc)}<small>SCORE</small></div>'
        f'<div><div>{meta}<span class="muted">{e(f["id"])}</span></div>'
        f'<div class="lead-title">{e(f["title"])}</div><div class="lead-why">{e(f["why_it_matters"])}</div></div></div>',
        unsafe_allow_html=True)
    with st.expander("Evidence, audit check and sources"):
        n = max(1, len(f["sides"]))
        st.markdown(
            '<div style="display:grid;grid-template-columns:2.2fr 1fr;gap:18px;align-items:start">'
            f'<div class="audit"><b>Suggested audit check.</b> {e(f["audit_check"])}</div>'
            f'<div><div class="muted" style="margin-bottom:4px">Score breakdown</div>{bars(f["score_breakdown"])}'
            '<div class="muted" style="font-size:.75rem;margin-top:4px">Score = 100 × size × payment relevance × '
            'confidence (lowest confidence among stated sides)</div></div></div>'
            f'<div style="display:grid;grid-template-columns:repeat({n},1fr);gap:12px;margin-top:8px">'
            + "".join(side_html(s) for s in f["sides"]) + "</div>", unsafe_allow_html=True)


# ---------------------------------------------------------------- sidebar
ct = summary.get("citation_totals", {})
all_topics = sorted({f["topic"] for f in findings})
with st.sidebar:
    st.markdown('<div class="brand">Policy<span>Bench</span></div>'
                '<div class="side-note">Payer policy benchmarking for payment integrity</div>', unsafe_allow_html=True)
    st.write("")
    sel = st.multiselect("Topics", all_topics, default=all_topics, format_func=tn)
    kinds = st.multiselect("Finding kind", ["conflict", "gap", "stale"], default=["conflict", "gap", "stale"],
                           format_func=lambda k: KIND_LABEL[k])
    min_score = st.slider("Minimum score", 0, 100, 0, step=5)
    st.markdown("---")
    st.markdown("**Payers**")
    st.markdown("".join(f'<div class="legend-row"><span class="dot" style="background:{c}"></span>{e(p)}</div>'
                        for p, c in PAYER_COLOR.items()), unsafe_allow_html=True)
    st.markdown("**Score**")
    st.markdown(f'<div class="legend-row"><span class="dot" style="background:{RED}"></span>75+ high priority</div>'
                f'<div class="legend-row"><span class="dot" style="background:{AMBER}"></span>50-75 medium</div>'
                f'<div class="legend-row"><span class="dot" style="background:{TEAL}"></span>below 50</div>',
                unsafe_allow_html=True)
    st.markdown("---")
    st.markdown(f'<div class="side-note">Run of {e(summary.get("generated", "")[:10])} · commercial plans only · '
                'Medicare NCDs and 42 CFR as baseline · confidence computed in code, never by the model.<br><br>'
                'Findings are leads for review, not accusations or proven overpayments.</div>', unsafe_allow_html=True)

shown = [f for f in findings if f["topic"] in sel and f["kind"] in kinds and f["score"] >= min_score]

# ---------------------------------------------------------------- header
st.markdown("""
<div class="hero">
  <div class="kicker">PAYMENT INTEGRITY · POLICY BENCHMARKING</div>
  <h1>Where payers differ, and why it matters for payment</h1>
  <p>Public coverage and payment policies turned into cited, structured records, compared with each other and
     with Medicare, and ranked as leads for review. Every finding links to its exact source text.</p>
  <div class="pills"><span class="pill">UnitedHealthcare</span><span class="pill">Aetna</span><span class="pill">Cigna</span>
  <span class="pill">Medicare NCDs + 42 CFR</span><span class="pill">10 topics · 2 payment</span>
  <span class="pill">“Not stated” is not “no”</span></div>
</div>""", unsafe_allow_html=True)

kpis = [(summary.get("n_records", 0), "documents processed", INK),
        (summary.get("n_conflicts", 0), "true conflicts", RED),
        (summary.get("n_gaps", 0), "not-stated gaps", TEAL),
        (summary.get("n_stale", 0), "past own review date", AMBER),
        (f'{ct.get("accepted", 0)} / {ct.get("rejected", 0)}', "quotes accepted / rejected", TEAL)]
st.markdown('<div class="kpis">' + "".join(
    f'<div class="kpi"><div class="glow" style="background:{c}"></div><div class="v" style="color:{c}">{e(v)}</div>'
    f'<div class="l">{e(l)}</div></div>' for v, l, c in kpis) + "</div>", unsafe_allow_html=True)

tabs = st.tabs(["Overview", "Ranked findings", "Side by side", "Source view", "Version diff", "Accuracy", "Review queue"])

# ---------------------------------------------------------------- overview
with tabs[0]:
    st.markdown("#### Top leads")
    top, seen = [], set()
    for f in sorted([f for f in shown if f["kind"] == "conflict"], key=lambda x: -x["score"]):
        if f["topic"] not in seen:
            top.append(f)
            seen.add(f["topic"])
        if len(top) == 3:
            break
    grads = [f"linear-gradient(135deg,{INK},{INK2})", f"linear-gradient(135deg,#0F5E60,{TEAL})",
             f"linear-gradient(135deg,#8A5A14,{AMBER})"]
    if top:
        for col, f, g in zip(st.columns(len(top)), top, grads):
            col.markdown(
                f'<div class="spot" style="background:{g}"><div class="s-top"><span class="s-topic">{e(tn(f["topic"]))}</span>'
                f'<span class="s-score">{e(f["score"])}</span></div><div class="s-title">{e(f["title"])}</div>'
                f'<div class="s-why">{e(f["audit_check"][:180])}{"…" if len(f["audit_check"]) > 180 else ""}</div></div>',
                unsafe_allow_html=True)
    else:
        st.caption("No conflicts match the filters.")

    st.write("")
    c1, c2 = st.columns([1.15, 1])
    with c1:
        st.markdown("#### Findings by topic")
        cnt = Counter((tn(f["topic"]), KIND_LABEL[f["kind"]]) for f in shown)
        data = [{"topic": t, "kind": k, "n": n} for (t, k), n in cnt.items()]
        if data:
            chart = alt.Chart(alt.Data(values=data)).mark_bar(cornerRadiusEnd=3).encode(
                y=alt.Y("topic:N", sort="-x", title=None, axis=alt.Axis(labelLimit=220, labelFontSize=12)),
                x=alt.X("sum(n):Q", title="findings", axis=alt.Axis(grid=False)),
                color=alt.Color("kind:N", title=None, legend=alt.Legend(orient="bottom"),
                                scale=alt.Scale(domain=list(KIND_LABEL.values()), range=[INK, TEAL, AMBER])),
                tooltip=["topic:N", "kind:N", "n:Q"]).properties(height=360)
            st.altair_chart(chart, use_container_width=True)
    with c2:
        st.markdown("#### Where the differences sit")
        cnt2 = Counter((tn(f["topic"]), p) for f in shown for p in payers_of(f))
        short = {"UnitedHealthcare": "UHC"}
        data2 = [{"topic": t, "payer": short.get(p, p), "n": n} for (t, p), n in cnt2.items()]
        if data2:
            base = alt.Chart(alt.Data(values=data2)).encode(
                x=alt.X("payer:N", title=None, sort=["UHC", "Aetna", "Cigna", "Medicare"], axis=alt.Axis(labelAngle=0, orient="top", labelOverlap=False,
                                                                         labelFontSize=11, labelFontWeight="bold")),
                y=alt.Y("topic:N", title=None, axis=alt.Axis(labelLimit=220, labelFontSize=12)))
            heat = base.mark_rect(cornerRadius=4).encode(
                color=alt.Color("n:Q", title="findings", scale=alt.Scale(range=["#E3F0F0", INK])),
                tooltip=["topic:N", "payer:N", "n:Q"])
            labels = base.mark_text(fontWeight="bold").encode(
                text="n:Q", color=alt.condition("datum.n > 6", alt.value("white"), alt.value(INK)))
            st.altair_chart((heat + labels).properties(height=360), use_container_width=True)
        st.caption("Count of findings each payer takes part in, per topic.")

    st.markdown("#### How it works")
    steps = [("1", "Fetch", "robots.txt, rate limit, cache"), ("2", "Version", "SHA-256, dates kept apart"),
             ("3", "Extract ×2", "rules run + AI run"), ("4", "Check", "quote must be in source"),
             ("5", "Compare", "same service + population"), ("6", "Rank", "size × payment × confidence")]
    st.markdown('<div style="display:grid;grid-template-columns:repeat(6,1fr);gap:10px">' + "".join(
        f'<div class="kpi" style="padding:12px 14px"><div class="v" style="font-size:1.3rem;color:{TEAL}">{n}</div>'
        f'<div style="font-weight:700;color:{INK}">{t}</div><div class="l">{d}</div></div>' for n, t, d in steps)
        + "</div>", unsafe_allow_html=True)

# ---------------------------------------------------------------- findings
with tabs[1]:
    st.markdown(f'<div class="muted">{len(shown)} of {len(findings)} findings match the sidebar filters. '
                'Conflicts and gaps are ranked separately.</div>', unsafe_allow_html=True)
    for kind, label in (("conflict", "Conflicts: both sides state different rules"),
                        ("gap", "Gaps: one side does not state the rule"),
                        ("stale", "Freshness: policy past its own next-review date")):
        if kind not in kinds:
            continue
        rows = [f for f in shown if f["kind"] == kind]
        st.markdown(f'<div class="section-h"><h3>{e(label)}</h3>{chip(len(rows), KIND_COLOR[kind])}</div>',
                    unsafe_allow_html=True)
        if not rows:
            st.caption("Nothing matches the filters.")
        for f in rows:
            lead_card(f)

# ---------------------------------------------------------------- side by side
with tabs[2]:
    topic = st.selectbox("Topic", sorted({r["topic"] for r in records.values()}), format_func=tn, key="sbs")
    recs = [r for r in records.values() if r["topic"] == topic and r["role"] in ("policy", "baseline", "baseline_fee", "payment")]
    st.markdown(" ".join(
        f'<a href="{e(r["url"])}" target="_blank" style="text-decoration:none">'
        f'{chip(r["payer"] + " ↗", PAYER_COLOR.get(r["payer"], INK))}</a>' for r in recs), unsafe_allow_html=True)
    keys = list(dict.fromkeys(k for r in recs for k in r["fields"]))
    table = []
    for k in keys:
        row = {"field": k}
        for r in recs:
            f = r["fields"].get(k)
            row[r["payer"]] = "" if not f else (f"{fmt(f['value'])}  [{f['status']}, {f['confidence']}]"
                                                if f["status"] != "not_stated" else "not stated")
        table.append(row)
    st.markdown("#### Extracted fields")
    st.dataframe(table, use_container_width=True, hide_index=True)
    inds = [(r["payer"], i) for r in recs for i in r["indications"]]
    if inds:
        st.markdown("#### Coverage decision per procedure and population")
        procs = sorted({(i["procedure"], i["population"]) for _, i in inds})
        payers = [r["payer"] for r in recs]
        grid = []
        for proc, pop in procs:
            row = {"procedure": proc, "population": pop}
            for p in payers:
                d = [i["decision"] for q, i in inds if q == p and i["procedure"] == proc and i["population"] == pop]
                row[p] = (d[0]["value"] + ("" if d[0]["check"] != "rejected" else " (quote rejected)")) if d else "not addressed"
            grid.append(row)
        st.dataframe(grid, use_container_width=True, hide_index=True)
    st.caption("Extractors per document: " + " · ".join(f"{r['payer']}: {', '.join(r['extractors'])}" for r in recs))

# ---------------------------------------------------------------- source view
with tabs[3]:
    sid = st.selectbox("Document", sorted(records), key="src")
    r = records[sid]
    st.markdown(f'<a href="{e(r["url"])}" target="_blank">Open the official source ↗</a> '
                f'<span class="muted">· sha256 <code>{e(r["sha256"][:16])}…</code></span>', unsafe_allow_html=True)
    con = sqlite3.connect(DB) if DB.exists() else None
    for k, f in list(r["fields"].items()) + [(f"decision: {i['procedure']} ({i['population']})", i["decision"])
                                             for i in r["indications"]]:
        if f["status"] == "not_stated":
            continue
        with st.expander(f"{k} = {fmt(f['value'])}  ·  {f['check']}  ·  {f.get('location')}"):
            st.markdown(chip(f["status"], STATUS_COLOR.get(f["status"], GREY)) +
                        chip(f"citation: {f['check']}", CHECK_COLOR.get(f["check"], GREY)) +
                        f'<span class="muted">confidence {e(f.get("confidence"))}</span>', unsafe_allow_html=True)
            if f.get("quote"):
                st.markdown(f'<div class="card"><div class="quote">“{e(f["quote"])}”</div>'
                            f'<div class="loc">{e(f.get("location") or "")}</div></div>', unsafe_allow_html=True)
            st.write("Confidence parts:", f.get("confidence_parts"))
            if con and f.get("location") and f.get("quote") and f["quote"] not in ("code table",):
                row = con.execute("""SELECT s.text FROM segments s JOIN versions v USING(version_id)
                                     WHERE v.source_id=? AND v.is_current=1 AND s.loc=?""",
                                  (sid, f["location"].split(",")[0].strip())).fetchone()
                if row:
                    t = " ".join(row[0].split())
                    q = " ".join(f["quote"].split())
                    i = t.lower().find(q.lower()[:40])
                    snip = t[max(0, i - 200): i + len(q) + 200] if i >= 0 else t[:500]
                    st.caption("Context from the stored copy (local only, not committed):")
                    st.text(mask(snip))
    if not con:
        st.info("Local database not found: showing saved quotes only. Run the pipeline to see full context.")

# ---------------------------------------------------------------- version diff
with tabs[4]:
    if not diffs:
        st.info("No version pairs found.")
    st.markdown('<div class="note">The rule that applies depends on the date of service. '
                'Each pair below is two real official versions of the same policy.</div>', unsafe_allow_html=True)
    for d in diffs:
        o, n = d["meta"]["old"], d["meta"]["new"]
        st.markdown(f"#### {o['source_id']}  →  {n['source_id']}")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Old version effective", o["effective_date"] or "—")
        m2.metric("New version effective", n["effective_date"] or "—")
        m3.metric("Similarity", d["similarity"])
        m4.metric("Changed blocks", d["n_changes"])
        st.markdown(f'<span class="muted"><a href="{e(o["url"])}" target="_blank">old ↗</a> · '
                    f'<a href="{e(n["url"])}" target="_blank">new ↗</a></span>', unsafe_allow_html=True)
        with st.expander(f"Show the {min(150, len(d['changes']))} changed blocks"):
            for ch in d["changes"][:150]:
                st.markdown(f"**{ch['op']}** · {ch['old_location'] or ''} → {ch['new_location'] or ''}")
                a, b = st.columns(2)
                a.text("\n".join(ch["old"]) or "—")
                b.text("\n".join(ch["new"]) or "—")
                st.divider()

# ---------------------------------------------------------------- accuracy
with tabs[5]:
    left, right = st.columns(2)
    with left:
        st.markdown("#### Citation checker (plain code, every run)")
        cdata = [{"outcome": "accepted", "count": ct.get("accepted", 0), "c": TEAL},
                 {"outcome": "corrected (location fixed)", "count": ct.get("corrected", 0), "c": AMBER},
                 {"outcome": "rejected (quote not in source)", "count": ct.get("rejected", 0), "c": RED},
                 {"outcome": "no quote, needs review", "count": ct.get("no_quote", 0), "c": AMBER},
                 {"outcome": "not stated", "count": ct.get("not_stated", 0), "c": GREY}]
        ch_ = alt.Chart(alt.Data(values=cdata)).mark_bar(cornerRadiusEnd=4).encode(
            y=alt.Y("outcome:N", sort=None, title=None, axis=alt.Axis(labelLimit=240)),
            x=alt.X("count:Q", title=None, axis=alt.Axis(grid=False)),
            color=alt.Color("c:N", scale=None), tooltip=["outcome:N", "count:Q"])
        st.altair_chart(ch_ + ch_.mark_text(align="left", dx=4, fontWeight="bold").encode(text="count:Q"),
                        use_container_width=True)
    agree = dis = single = 0
    for r in records.values():
        for f in r["fields"].values():
            a = (f.get("confidence_parts") or {}).get("agreement")
            if a == 1.0 and len(f.get("runs", {})) == 2:
                agree += 1
            elif a == 0.0:
                dis += 1
            elif a == 0.5:
                single += 1
    with right:
        st.markdown("#### Agreement between the two extraction runs")
        a1, a2, a3 = st.columns(3)
        a1.metric("Both runs agree", agree)
        a2.metric("Runs disagree", dis)
        a3.metric("One run only", single)
        st.caption("Confidence is computed, never taken from the model: 0.5 × quote check + 0.3 × agreement "
                   "between the two extraction runs + 0.2 × code checks (ICD-10-CM list, CPT/HCPCS format and "
                   "presence in the source).")
    st.markdown("#### Human-labeled validation set")
    if validation:
        for title, v in (("Tune set", validation), ("Holdout (scored once)", validation_holdout)):
            if not v:
                continue
            st.markdown(f"**{title}: {', '.join(v.get('policies', []))}**")
            st.write(v.get("note", ""))
            st.dataframe(v.get("per_field", []), use_container_width=True, hide_index=True,
                         column_config={"precision": st.column_config.ProgressColumn("precision", min_value=0, max_value=1),
                                        "recall": st.column_config.ProgressColumn("recall", min_value=0, max_value=1)})
        ag = validation.get("agreement") or {}
        if ag.get("single_labeler"):
            st.warning("One labeler only: agreement between two labelers was not measured.")
        elif ag:
            st.write("Two-labeler agreement:", ag)
    else:
        st.warning("No validation scores yet: the team's hand labels have not been scored. "
                   "No accuracy number is shown until they are.")

# ---------------------------------------------------------------- review queue
with tabs[6]:
    q = []
    for sid, r in records.items():
        for k, f in r["fields"].items():
            if f["status"] == "needs_review" or f["check"] in ("rejected", "corrected", "no_quote"):
                q.append({"document": sid, "field": k, "value": fmt(f["value"]), "status": f["status"],
                          "citation": f["check"], "confidence": f["confidence"], "runs": json.dumps(f.get("runs"))[:200]})
        for i in r["indications"]:
            d = i["decision"]
            if d["status"] == "needs_review" or d["check"] in ("rejected", "corrected"):
                q.append({"document": sid, "field": f"decision: {i['procedure']} ({i['population']})",
                          "value": d["value"], "status": d["status"], "citation": d["check"],
                          "confidence": d["confidence"], "runs": i.get("extractor")})
    q.sort(key=lambda x: (x["confidence"] or 0))
    st.markdown(f'<div class="note"><b>{len(q)}</b> items need a human look, lowest confidence first. '
                f'Nothing here is compared until a person settles it.</div>', unsafe_allow_html=True)
    st.write("")
    st.dataframe(q, use_container_width=True, hide_index=True,
                 column_config={"confidence": st.column_config.ProgressColumn("confidence", min_value=0, max_value=1)})
