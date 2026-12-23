"""Phase 1: fetch each candidate policy once (politely, cached) and record
header facts for the payer x topic table.

Every URL below came from the payer's own index page (UnitedHealthcare) or a
web search restricted to the payer's official domain (Aetna, Cigna). Mirror
hosts (chk./v./d.static.cigna.com, ams-*.uhcprovider.com, qawww.aetna.com)
are never used.

Output: docs/source_check.json (metadata and short header snippets only; no
policy body text, no CPT descriptions).

Run:  python tools/verify_sources.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import polite_fetch as pf  # noqa: E402

UHC = "https://www.uhcprovider.com/content/dam/provider/docs/public/policies/comm-medical-drug/"
AET = "https://www.aetna.com/cpb/medical/data/"
CIG = "https://static.cigna.com/assets/chcp/pdf/coveragePolicies/medical/"
NCD = "https://api.coverage.cms.gov/v1/data/ncd/?ncdid={id}&ncdver={ver}"

# topic -> payer -> url (None = no own policy found / delegated; reason in NOTES)
SOURCES: dict[str, dict[str, str | None]] = {
    "bariatric_surgery": {
        "UnitedHealthcare": UHC + "bariatric-surgery.pdf",
        "Aetna": AET + "100_199/0157.html",
        "Cigna": CIG + "mm_0051_coveragepositioncriteria_bariatric_surgery.pdf",
    },
    "cochlear_implants": {
        "UnitedHealthcare": UHC + "cochlear-implants.pdf",
        "Aetna": AET + "1_99/0013.html",
        "Cigna": CIG + "mm_0190_coveragepositioncriteria_cochlear_and_auditory_brainstem_implants.pdf",
    },
    "hyperbaric_oxygen": {
        "UnitedHealthcare": UHC + "hyperbaric-topical-oxygen-therapy.pdf",
        "Aetna": AET + "100_199/0172.html",
        "Cigna": CIG + "mm_0053_coveragepositioncriteria_hyperbaric_oxygen.pdf",
    },
    "vagus_nerve_stimulation": {
        "UnitedHealthcare": UHC + "vagus-nerve-stimulation.pdf",
        "Aetna": AET + "100_199/0191.html",
        "Cigna": CIG + "mm_0350_coveragepositioncriteria_vagus_nerve_stimulation.pdf",
    },
    "transcatheter_aortic_valve": {
        "UnitedHealthcare": UHC + "transcatheter-heart-valve-procedures.pdf",
        "Aetna": AET + "800_899/0826.html",
        "Cigna": CIG + "mm_0501_coveragepositioncriteria_transcatheter_aortic_pulmonary_valve.pdf",
    },
    "breast_reduction": {
        "UnitedHealthcare": UHC + "breast-reduction-surgery.pdf",
        "Aetna": AET + "1_99/0017.html",
        "Cigna": CIG + "mm_0152_coveragepositioncriteria_reduction_mammoplasty_for_macromastia.pdf",
        "Cigna (future version)": CIG + "mm_Future/mm_0152_coveragepositioncriteria_reduction_mammoplasty_for_macromastia.pdf",
    },
    "negative_pressure_wound_therapy": {
        "UnitedHealthcare": UHC + "negative-pressure-wound-therapy.pdf",
        "Aetna": AET + "300_399/0334.html",
        "Cigna": CIG + "mm_0064_coveragepositioncriteria_negative_pressure_vac.pdf",
    },
    "tumor_sequencing": {
        "UnitedHealthcare": UHC + "molecular-oncology-testing-for-cancer.pdf",
        "Aetna": AET + "300_399/0352.html",
        "Cigna": CIG + "mm_0520_coveragepositioncriteria_tumor_profiling.pdf",
    },
    "cpap_osa_treatment": {
        "UnitedHealthcare": UHC + "obstructive-sleep-apnea-treatment.pdf",
        "Aetna": AET + "1_99/0004.html",
        "Cigna": None,
    },
    "sleep_studies": {
        "UnitedHealthcare": UHC + "sleep-studies.pdf",
        "Aetna": AET + "1_99/0004.html",
        "Cigna": None,
    },
    "epidural_steroid_injections": {
        "UnitedHealthcare": UHC + "epidural-steroid-injections-spinal-pain.pdf",
        "Aetna": AET + "1_99/0016.html",
        "Aetna (transforaminal)": AET + "700_799/0722.html",
        "Cigna": CIG + "eviCore_Guidelines-MSK_Services_Procedures.pdf",
    },
}

UHC_R = "https://www.uhcprovider.com/content/dam/provider/docs/public/policies/comm-reimbursement/"
SOURCES.update({
    # Payment topics (owner decision 2026-12-23, option A)
    "pay_rebundling": {
        "UnitedHealthcare": UHC_R + "COMM-Rebundling-Policy.pdf",
        # section "Claims payment policy - rebundling" of the public manual
        "Aetna": "https://www.aetna.com/content/dam/aetna/pdfs/aetnacom/health-care-professionals/office_manual_hcp.pdf",
    },
    "pay_telehealth": {
        "UnitedHealthcare": UHC_R + "COMM-Telehealth-and-Telemedicine-Policy.pdf",
        "Aetna": "https://www.aetna.com/content/dam/aetna/pdfs/aetnacom/pdf/telemedicine.pdf",
    },
})

NOTES = {
    ("cpap_osa_treatment", "Cigna"): "Brief: Cigna delegates sleep to EviCore. No Cigna-authored policy found on static.cigna.com. UNCONFIRMED by document.",
    ("sleep_studies", "Cigna"): "Brief: Cigna delegates sleep to EviCore. No Cigna-authored policy found on static.cigna.com. UNCONFIRMED by document.",
}

MEDICARE = {
    "bariatric_surgery": ("NCD", 57, 5, "100.1"),
    "cochlear_implants": ("NCD", 245, 3, "50.3"),
    "hyperbaric_oxygen": ("NCD", 12, 4, "20.29"),
    "vagus_nerve_stimulation": ("NCD", 230, 3, "160.18"),
    "transcatheter_aortic_valve": ("NCD", 355, 3, "20.32"),
    "tumor_sequencing": ("NCD", 372, 2, "90.2"),
    "cpap_osa_treatment": ("NCD", 226, 3, "240.4"),
    "sleep_studies": ("NCD", 330, 1, "240.4.1"),
    # LCD-only topics: details need the AMA/ADA/AHA license (owner accepts)
    "breast_reduction": ("LCD", None, None, "L35001 (Wellpoint Federal, Part A/B)"),
    "negative_pressure_wound_therapy": ("LCD", None, None, "L33821 (CGS + Noridian, DME MACs)"),
    "epidural_steroid_injections": ("LCD", None, None, "7 MAC LCDs: L39036, L39240, L39054, L39015, L33906, L36920, L38994"),
}

VENDOR_TERMS = ["InterQual", "MCG", "Milliman", "eviCore", "EviCore", "Carelon", "AIM Specialty"]
DATE = r"(\d{1,2}/\d{1,2}/\d{4}|[A-Z][a-z]+ \d{1,2}, \d{4})"


def _first(pattern: str, text: str, flags=0) -> str | None:
    m = re.search(pattern, text, flags)
    return m.group(1).strip() if m else None


def describe(url: str) -> dict:
    meta, body = pf.get(url)
    out = {"url": url, "http_status": meta["status"], "content_type": meta["content_type"],
           "sha256": meta["sha256"], "fetched_at": meta["fetched_at"]}
    if meta["status"] != 200 or not body:
        out["error"] = meta.get("note", "no body")
        return out
    text = pf.to_text(meta, body)
    flat = re.sub(r"\s+", " ", text)
    out["pages"] = text.count("=== PAGE") or None
    out["policy_number"] = (
        _first(r"Policy Number:?\s*(\d{4}[A-Z]\w+|MP\.\S+)", flat)
        or _first(r"Coverage Policy Number\s*\.*\s*(\w+)", flat)
        or _first(r"/(\d{4})\.html$", url)
    )
    out["effective_date"] = _first(r"Effective Date\s*:?\s*\.*\s*" + DATE, flat) or _first(r"Effective:\s*" + DATE, flat)
    out["last_review"] = _first(r"Last Review\s*:?\s*" + DATE, flat)
    out["next_review"] = _first(r"Next Review(?: Date)?\s*:?\s*\.*\s*" + DATE, flat)
    # Plan type: the "Application" section (UHC) or the first "applies to" sentence
    app = None
    m = list(re.finditer(r"\bApplication\b(?!\s*\.{3})", flat))
    for mm in m:
        seg = flat[mm.end(): mm.end() + 400]
        if "applies" in seg.lower() or "plan" in seg.lower():
            app = seg[:300]
            break
    if not app:
        app = _first(r"((?:This|The) (?:Medical |Coverage )?Polic[yies]+[^.]{0,40}appl(?:y|ies) to[^.]{0,200}\.)", flat)
    out["application_snippet"] = app
    out["vendor_mentions"] = {t: flat.count(t) for t in VENDOR_TERMS if flat.count(t)}
    out["mentions_medicare_advantage"] = flat.count("Medicare Advantage")
    codes = set(re.findall(r"\b(\d{5}|\d{4}[TUFM])\b", flat))
    out["cpt_format_codes_unique"] = len(codes)
    out["title_snippet"] = flat[:160]
    return out


def ncd(id_: int, ver: int) -> dict:
    url = NCD.format(id=id_, ver=ver)
    meta, body = pf.get(url)
    d = json.loads(body)["data"][0]
    return {"url": url, "http_status": meta["status"], "display_id": d["document_display_id"],
            "title": d["title"], "version": d["document_version"],
            "effective_date": d["effective_date"], "implementation_date": d["implementation_date"],
            "sha256": meta["sha256"]}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    result = {"payers": {}, "medicare": {}, "notes": {f"{k[0]}|{k[1]}": v for k, v in NOTES.items()}}
    for topic, payers in SOURCES.items():
        for payer, url in payers.items():
            key = f"{topic}|{payer}"
            if url is None:
                result["payers"][key] = {"url": None}
                print(f"{key:55} -- none: {NOTES.get((topic, payer), '')[:60]}")
                continue
            try:
                info = describe(url)
            except PermissionError as e:
                info = {"url": url, "blocked": str(e)}
            result["payers"][key] = info
            print(f"{key:55} {info.get('http_status')} pol={info.get('policy_number')} eff={info.get('effective_date')} "
                  f"last={info.get('last_review')} next={info.get('next_review')} pages={info.get('pages')} "
                  f"vendor={info.get('vendor_mentions')} MA={info.get('mentions_medicare_advantage')}")
    for topic, (kind, id_, ver, disp) in MEDICARE.items():
        if kind == "NCD":
            result["medicare"][topic] = {"type": "NCD", **ncd(id_, ver)}
            r = result["medicare"][topic]
            print(f"{topic:30} NCD {r['display_id']} v{r['version']} eff={r['effective_date']}")
        else:
            result["medicare"][topic] = {"type": "LCD", "documents": disp, "detail": "needs license acceptance"}
    out = pf.ROOT / "docs" / "source_check.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    main()
