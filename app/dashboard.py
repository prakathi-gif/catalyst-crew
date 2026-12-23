"""Policy benchmarking dashboard.  Run:  streamlit run app/dashboard.py

Reads only results/*.json (committed), so it works offline and without an
API key. If the local database exists, the source view also shows the cited
section of the stored document.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import streamlit as st

from policybench.mask import mask

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
DB = ROOT / "data" / "db" / "policybench.sqlite"

st.set_page_config(page_title="Policy benchmarking - payment integrity leads", layout="wide")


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

TOPIC_NAMES = {
    "bariatric_surgery": "Bariatric surgery", "hyperbaric_oxygen": "Hyperbaric oxygen",
    "vagus_nerve_stimulation": "Vagus nerve stimulation", "transcatheter_aortic_valve": "Transcatheter aortic valve",
    "negative_pressure_wound_therapy": "Negative pressure wound therapy", "cochlear_implants": "Cochlear implants",
    "epidural_steroid_injections": "Epidural steroid injections", "breast_reduction": "Breast reduction",
    "pay_rebundling": "Payment: rebundling", "pay_telehealth": "Payment: telehealth",
}
tn = lambda t: TOPIC_NAMES.get(t, t)


def fmt(v):
    if isinstance(v, list):
        return ", ".join(map(str, v[:25])) + (f" … (+{len(v) - 25})" if len(v) > 25 else "")
    return "—" if v is None else str(v)


def side_card(s):
    st.markdown(f"**{s['payer']}** — `{fmt(s.get('value'))}`  \n"
                f"status: {s.get('status')} · citation: {s.get('check')} · confidence: {s.get('confidence')}")
    if s.get("quote"):
        st.caption(f"“{s['quote']}”  — {s.get('location') or ''}")
    if s.get("only_here"):
        st.caption("Only here: " + ", ".join(s["only_here"]))
    st.markdown(f"[Source document]({s['url']})")


st.title("Policy benchmarking across payers")
st.caption("Findings are leads for review, not accusations or proven overpayments. "
           "“Not stated” is not the same as “no”. Commercial plans only; Medicare NCDs as baseline.")
c = st.columns(5)
c[0].metric("Policies processed", summary.get("n_records", 0))
c[1].metric("Conflicts", summary.get("n_conflicts", 0))
c[2].metric("Not-stated gaps", summary.get("n_gaps", 0))
c[3].metric("Past review date", summary.get("n_stale", 0))
ct = summary.get("citation_totals", {})
c[4].metric("Quotes rejected", ct.get("rejected", 0), help="Stated facts whose quote was not found in the source")

tabs = st.tabs(["Ranked findings", "Side by side", "Source view", "Version diff", "Accuracy", "Review queue"])

# ---------------------------------------------------------------- findings
with tabs[0]:
    topics = sorted({f["topic"] for f in findings})
    sel = st.multiselect("Topics", topics, default=topics, format_func=tn)
    for kind, label in (("conflict", "Conflicts — both sides state different rules"),
                        ("gap", "Gaps — one side does not state the rule"),
                        ("stale", "Freshness — policy past its own next-review date")):
        rows = [f for f in findings if f["kind"] == kind and f["topic"] in sel]
        st.subheader(f"{label} ({len(rows)})")
        for f in rows:
            b = f["score_breakdown"]
            with st.expander(f"{f['id']} · score {f['score']} · {tn(f['topic'])} · {f['title']}"):
                st.markdown(f"**Why it matters for payment:** {f['why_it_matters']}")
                st.markdown(f"**Suggested audit check:** {f['audit_check']}")
                st.caption(f"Score = 100 × size {b['size']} × payment relevance {b['payment_relevance']} "
                           f"× confidence {b['confidence']} (lowest confidence among stated sides)")
                cols = st.columns(max(1, len(f["sides"])))
                for col, s in zip(cols, f["sides"]):
                    with col:
                        side_card(s)

# ---------------------------------------------------------------- side by side
with tabs[1]:
    topic = st.selectbox("Topic", sorted({r["topic"] for r in records.values()}), format_func=tn, key="sbs")
    recs = [r for r in records.values() if r["topic"] == topic and r["role"] in ("policy", "baseline", "baseline_fee", "payment")]
    keys = list(dict.fromkeys(k for r in recs for k in r["fields"]))
    table = []
    for k in keys:
        row = {"field": k}
        for r in recs:
            f = r["fields"].get(k)
            row[r["payer"]] = "" if not f else (f"{fmt(f['value'])}  [{f['status']}, {f['confidence']}]"
                                                if f["status"] != "not_stated" else "not stated")
        table.append(row)
    st.dataframe(table, use_container_width=True, hide_index=True)
    inds = [(r["payer"], i) for r in recs for i in r["indications"]]
    if inds:
        st.subheader("Coverage decision per procedure and population")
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
    for r in recs:
        st.markdown(f"- **{r['payer']}**: [{r['url']}]({r['url']}) · extractors: {', '.join(r['extractors'])}")

# ---------------------------------------------------------------- source view
with tabs[2]:
    sid = st.selectbox("Document", sorted(records), key="src")
    r = records[sid]
    st.markdown(f"[Open the official source]({r['url']}) · sha256 `{r['sha256'][:16]}…`")
    con = sqlite3.connect(DB) if DB.exists() else None
    for k, f in list(r["fields"].items()) + [(f"decision: {i['procedure']} ({i['population']})", i["decision"])
                                             for i in r["indications"]]:
        if f["status"] == "not_stated":
            continue
        with st.expander(f"{k} = {fmt(f['value'])}  ·  {f['check']}  ·  {f.get('location')}"):
            st.write("Quote:", f.get("quote"))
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
with tabs[3]:
    if not diffs:
        st.info("No version pairs found.")
    for d in diffs:
        o, n = d["meta"]["old"], d["meta"]["new"]
        st.subheader(f"{o['source_id']}  →  {n['source_id']}")
        st.markdown(f"Old: effective {o['effective_date']} · [link]({o['url']})  \n"
                    f"New: effective {n['effective_date']} · [link]({n['url']})  \n"
                    f"Similarity {d['similarity']} · {d['n_changes']} changed blocks")
        for ch in d["changes"][:150]:
            with st.expander(f"{ch['op']} · {ch['old_location'] or ''} → {ch['new_location'] or ''}"):
                a, b = st.columns(2)
                a.markdown("**Old**"); a.text("\n".join(ch["old"]) or "—")
                b.markdown("**New**"); b.text("\n".join(ch["new"]) or "—")

# ---------------------------------------------------------------- accuracy
with tabs[4]:
    st.subheader("Citation checker (plain code, every run)")
    st.write({"accepted": ct.get("accepted", 0), "corrected (location fixed)": ct.get("corrected", 0),
              "rejected (quote not in source)": ct.get("rejected", 0),
              "no quote, needs review": ct.get("no_quote", 0), "not stated": ct.get("not_stated", 0)})
    st.caption("Confidence is computed, never taken from the model: 0.5 × quote check + 0.3 × agreement "
               "between the two extraction runs + 0.2 × code checks (ICD-10-CM list, CPT/HCPCS format and "
               "presence in the source).")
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
    st.write({"fields where both runs agree": agree, "fields where runs disagree": dis, "fields from one run only": single})
    st.subheader("Human-labeled validation set")
    if validation:
        st.write(validation.get("note", ""))
        st.dataframe(validation.get("per_field", []), use_container_width=True, hide_index=True)
        if validation.get("agreement"):
            st.write("Two-labeler agreement:", validation["agreement"])
    else:
        st.warning("No validation scores yet: the team's hand labels have not been scored. "
                   "No accuracy number is shown until they are.")

# ---------------------------------------------------------------- review queue
with tabs[5]:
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
    st.write(f"{len(q)} items need a human look (lowest confidence first).")
    st.dataframe(q, use_container_width=True, hide_index=True)
