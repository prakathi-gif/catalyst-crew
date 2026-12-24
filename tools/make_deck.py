"""Build the team deck from verified facts (docs/PPT_FACTS.md, results/summary.json)."""
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION

OUT = sys.argv[1]

INK = RGBColor(0x0B, 0x2E, 0x4A)      # deep ink navy (dominant)
TEAL = RGBColor(0x16, 0x7D, 0x7F)     # supporting
AMBER = RGBColor(0xE0, 0x9F, 0x3E)    # accent: "leads"
RED = RGBColor(0xB5, 0x3A, 0x2E)
LIGHT = RGBColor(0xEE, 0xF3, 0xF6)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREY = RGBColor(0x5B, 0x67, 0x70)
DARK = RGBColor(0x1C, 0x24, 0x2B)
HEAD = "Cambria"
BODY = "Calibri"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
W = 13.333


def bg(slide, color):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = color


def text(slide, x, y, w, h, runs, size=16, color=DARK, font=BODY, bold=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, italic=False):
    """runs: str, or list of paragraphs; a paragraph is str or (str, opts dict)."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    paras = runs if isinstance(runs, list) else [runs]
    for i, p in enumerate(paras):
        opts = {}
        if isinstance(p, tuple):
            p, opts = p
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = opts.get("align", align)
        para.space_after = Pt(opts.get("after", 6))
        r = para.add_run()
        r.text = p
        r.font.size = Pt(opts.get("size", size))
        r.font.bold = opts.get("bold", bold)
        r.font.italic = opts.get("italic", italic)
        r.font.name = opts.get("font", font)
        r.font.color.rgb = opts.get("color", color)
    return tb


def box(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    s.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.08
        if fill == LIGHT:  # light cards become white cards with a soft shadow on the tinted page
            s.fill.fore_color.rgb = WHITE
            soft_shadow(s)
    return s


def soft_shadow(shape):
    from pptx.oxml.ns import qn as _qn
    from lxml import etree as _et
    spPr = shape._element.spPr
    eff = spPr.find(_qn("a:effectLst"))  # shadow.inherit=False already wrote an empty one
    if eff is None:
        eff = _et.SubElement(spPr, _qn("a:effectLst"))
    sh = _et.SubElement(eff, _qn("a:outerShdw"), blurRad="114300", dist="28575", dir="5400000",
                        algn="t", rotWithShape="0")
    clr = _et.SubElement(sh, _qn("a:srgbClr"), val="0B2E4A")
    _et.SubElement(clr, _qn("a:alpha"), val="16000")


PAGE = RGBColor(0xF3, 0xF6, 0xF9)
KICKERS = [("Policies differ", "THE PROBLEM"), ("re-runnable pipeline", "ARCHITECTURE"), ("Scope", "SCOPE"),
           ("Trust is enforced", "TRACEABILITY AND TRUST"), ("extracted fact", "HALLUCINATION HANDLING"),
           ("ranked leads", "VARIATION ENGINE"), ("Clinical leads", "INSIGHTS"), ("Payment leads", "INSIGHTS"),
           ("Version diff", "VERSIONING"), ("checks caught", "LESSONS"), ("Validation", "EXTRACTION ACCURACY"),
           ("Limitations", "WHAT IS NEXT")]


def circle_num(slide, x, y, n, fill=TEAL, d=0.55, size=18):
    c = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    c.fill.solid()
    c.fill.fore_color.rgb = fill
    c.line.fill.background()
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = str(n)
    r.font.size = Pt(size)
    r.font.bold = True
    r.font.name = BODY
    r.font.color.rgb = WHITE


def content_slide(title, notes=""):
    s = prs.slides.add_slide(BLANK)
    bg(s, PAGE)
    kicker = next((k for key, k in KICKERS if key in title), "")
    text(s, 0.6, 0.28, 8, 0.32, kicker, size=12, color=AMBER, bold=True)
    text(s, 0.6, 0.52, W - 1.2, 0.8, title, size=32, color=INK, font=HEAD, bold=True,
         anchor=MSO_ANCHOR.MIDDLE)
    n = len(prs.slides)
    text(s, 0.6, 7.02, 8, 0.32, "PolicyBench  |  findings are leads for review, not accusations",
         size=10, color=GREY)
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(W - 1.0), Inches(6.98), Inches(0.38), Inches(0.38))
    c.fill.solid()
    c.fill.fore_color.rgb = INK
    c.line.fill.background()
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = str(n)
    r.font.size = Pt(10)
    r.font.bold = True
    r.font.name = BODY
    r.font.color.rgb = WHITE
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


SHOTS = sys.argv[2] if len(sys.argv) > 2 else None


def picture(slide, name, x, y, w, frame=WHITE):
    """Dashboard screenshot (16:9) on a rounded frame."""
    h = w * 9 / 16
    box(slide, x - 0.06, y - 0.06, w + 0.12, h + 0.12, frame)
    slide.shapes.add_picture(f"{SHOTS}\\{name}.png", Inches(x), Inches(y), Inches(w), Inches(h))
    return h


def card(slide, x, y, w, h, head, body, num=None, fill=LIGHT, head_color=INK, body_size=14, band=None):
    if band is not None:
        box(slide, x, y, w, h, fill)
        box(slide, x, y, w, 0.9, band)
        box(slide, x, y + 0.5, w, 0.4, band, shape=MSO_SHAPE.RECTANGLE)
        text(slide, x + 0.3, y + 0.12, w - 0.6, 0.66, head, size=20, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
        text(slide, x + 0.3, y + 1.15, w - 0.6, h - 1.3, body, size=body_size, color=DARK)
        return
    box(slide, x, y, w, h, fill)
    tx = x + 0.25
    if num is not None:
        circle_num(slide, x + 0.25, y + 0.25, num)
        tx = x + 0.95
    text(slide, tx, y + 0.22, x + w - tx - 0.2, 0.6, head, size=18, color=head_color, bold=True,
         anchor=MSO_ANCHOR.MIDDLE)
    text(slide, x + 0.25, y + 0.95, w - 0.5, h - 1.1, body, size=body_size, color=DARK)


from pptx.enum.shapes import MSO_CONNECTOR
from pptx.oxml.ns import qn
from lxml import etree


def node(slide, x, y, w, h, label, fill=LIGHT, color=INK, size=14, bold=True, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
         sub=None, line=None):
    s = box(slide, x, y, w, h, fill, line=line, shape=shape)
    tf = s.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.name = BODY
    r.font.color.rgb = color
    if sub:
        p2 = tf.add_paragraph()
        p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run()
        r2.text = sub
        r2.font.size = Pt(size - 3)
        r2.font.name = BODY
        r2.font.color.rgb = color
    return s


def arrow(slide, x1, y1, x2, y2, color=GREY, width=2.0, label=None, lx=None, ly=None, lcolor=None):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    tail = etree.SubElement(ln, qn("a:tailEnd"))
    tail.set("type", "triangle")
    tail.set("w", "med")
    tail.set("len", "med")
    if label:
        text(slide, lx if lx is not None else (x1 + x2) / 2 + 0.05, ly if ly is not None else (y1 + y2) / 2 - 0.18,
             0.9, 0.35, label, size=12, color=lcolor or color, bold=True)
    return c


def stat(slide, x, y, w, big, label, color=INK, big_size=54):
    text(slide, x, y, w, 1.0, big, size=big_size, color=color, font=HEAD, bold=True)
    text(slide, x, y + 1.0, w, 0.8, label, size=14, color=GREY)


def cardstats(slide, x, conflicts, total, top):
    """Verified counts from results/findings.json, at the bottom of a lead card."""
    for i, (big, lab, col) in enumerate([(str(conflicts), "conflicts", INK), (str(total), "findings", TEAL),
                                         (str(top), "top lead score", AMBER)]):
        text(slide, x + 0.3 + i * 1.85, 5.45, 1.8, 0.7, big, size=30, color=col, font=HEAD, bold=True)
        text(slide, x + 0.3 + i * 1.85, 6.1, 1.8, 0.4, lab, size=13, color=GREY)


# 1 Title ---------------------------------------------------------------
s = prs.slides.add_slide(BLANK)
bg(s, INK)
text(s, 0.7, 1.25, 6.0, 0.5, "EXL PAYMENT INTEGRITY HACKATHON  |  PROBLEM 1", size=13, color=AMBER, bold=True)
text(s, 0.7, 1.8, 6.0, 2.6, "Policy Benchmarking Across Top Payers", size=44, color=WHITE, font=HEAD, bold=True)
text(s, 0.7, 4.3, 5.9, 1.4,
     "Public payer policies turned into cited, structured records, compared with Medicare, "
     "and ranked as payment-integrity leads for review",
     size=18, color=RGBColor(0xCF, 0xDD, 0xE6))
for i, (big, lab) in enumerate([("42", "documents"), ("86", "ranked leads"), ("0", "quotes rejected")]):
    text(s, 0.7 + i * 2.0, 5.75, 1.9, 0.7, big, size=32, color=AMBER, font=HEAD, bold=True)
    text(s, 0.7 + i * 2.0, 6.4, 1.9, 0.4, lab, size=13, color=RGBColor(0xCF, 0xDD, 0xE6))
picture(s, "overview", 7.0, 1.55, 5.75, frame=RGBColor(0x2A, 0x55, 0x78))
text(s, 7.0, 5.0, 5.75, 0.8, "UnitedHealthcare  |  Aetna  |  Cigna  |  Medicare baseline (NCDs, 42 CFR)",
     size=13, color=RGBColor(0xCF, 0xDD, 0xE6), align=PP_ALIGN.CENTER)
box(s, 7.0, 5.75, 5.75, 1.05, RGBColor(0x14, 0x3A, 0x5C))
text(s, 7.25, 5.85, 5.3, 0.4, "TEAM NAME:  CATALYST CREW", size=14, color=AMBER, bold=True)
text(s, 7.25, 6.25, 5.3, 0.45, "TEAM MEMBERS:  Prakathi VM, Preethika SU", size=15, color=WHITE, bold=True)
s.notes_slide.notes_text_frame.text = "Not a chatbot: a re-runnable pipeline. Every finding links to its exact source text."

# 2 Problem -------------------------------------------------------------
s = content_slide("Policies differ, change often, and are compared by hand",
                  "Context from the problem statement.")
cards = [
    ("Coverage differs", "For the same procedure, payers differ on what they cover, eligible diagnoses, "
                         "prior authorization and limits."),
    ("Payment rules differ", "Coding, bundling and modifier rules vary by payer and against Medicare and NCCI."),
    ("Gaps are audit ideas", "A gap between payers, or versus Medicare, can point to a missed overpayment "
                             "rule or a new audit check."),
]
for i, (h, b) in enumerate(cards):
    card(s, 0.6 + i * 4.1, 1.6, 3.8, 2.9, h, b, num=i + 1, body_size=17)
box(s, 0.6, 4.85, 12.1, 1.75, INK)
text(s, 0.95, 5.0, 2.2, 0.4, "OUR GOAL", size=12, color=AMBER, bold=True)
text(s, 0.95, 5.4, 11.4, 1.1,
     "Turn public policies into structured records, compare them, and rank differences by "
     "payment-integrity value, with every finding traceable to its source text.",
     size=20, color=WHITE, font=HEAD, bold=True)

# 3 Pipeline ------------------------------------------------------------
s = content_slide("A re-runnable pipeline, started by one command",
                  "python -m policybench run ; --refresh re-checks every URL, unchanged files (same SHA-256) are skipped.")
SRC = RGBColor(0xDD, 0xE7, 0xEE)
PALE_AMBER = RGBColor(0xFB, 0xEF, 0xDC)
# sources
for i, (lab, sub) in enumerate([("Payer portals", "UHC, Aetna, Cigna: PDF + HTML"),
                                 ("CMS Coverage API", "NCDs, current + previous"),
                                 ("Hand-saved files", "eCFR telehealth, ICD-10-CM")]):
    y = 1.6 + i * 1.25
    node(s, 0.6, y, 2.0, 1.0, lab, fill=SRC, sub=sub, size=14)
    arrow(s, 2.6, y + 0.5, 3.0, 3.65)
node(s, 3.0, 2.9, 1.6, 1.5, "Fetch", sub="robots.txt, 4 s / host, cache", fill=LIGHT, size=15)
arrow(s, 4.6, 3.65, 5.0, 3.65)
node(s, 5.0, 2.9, 1.6, 1.5, "Version", sub="SHA-256, skip unchanged", fill=LIGHT, size=15)
arrow(s, 6.6, 3.65, 7.0, 3.65)
node(s, 7.0, 2.9, 1.6, 1.5, "Parse", sub="PDF page / HTML section", fill=LIGHT, size=15)
arrow(s, 8.6, 3.4, 9.0, 2.7)
arrow(s, 8.6, 3.9, 9.0, 4.6)
node(s, 9.0, 2.2, 1.7, 1.0, "Run A: rules", sub="no AI", fill=TEAL, color=WHITE, size=14)
node(s, 9.0, 4.1, 1.7, 1.0, "Run B: AI", sub="frozen prompt, cached", fill=TEAL, color=WHITE, size=14)
arrow(s, 10.7, 2.7, 11.1, 3.4)
arrow(s, 10.7, 4.6, 11.1, 3.9)
node(s, 11.1, 2.9, 1.7, 1.5, "Citation checker", sub="quotes, codes, confidence", fill=AMBER, color=WHITE, size=15)
arrow(s, 11.95, 4.4, 11.95, 5.4)
node(s, 11.1, 5.4, 1.7, 1.0, "Compare + score", sub="conflicts vs gaps", fill=INK, color=WHITE, size=14)
arrow(s, 11.1, 5.9, 10.6, 5.9)
node(s, 8.4, 5.4, 2.2, 1.0, "Dashboard", sub="7 tabs incl. review queue", fill=INK, color=WHITE, size=14)
text(s, 0.6, 5.45, 7.4, 1.2, [
    ("One command: python -m policybench run. Re-runs process only new or changed files; "
     "every version is kept in SQLite.", {"size": 14, "color": DARK}),
    ("Budget $0: paid LLM providers are refused in code. Demo runs offline from saved results.",
     {"size": 14, "color": GREY}),
])

# 4 Scope ---------------------------------------------------------------
s = content_slide("Scope: 3 commercial payers, 10 topics, 42 documents",
                  "Plan type is read from the document's own Application text, not the URL folder.")
stat(s, 0.6, 1.5, 2.6, "3", "commercial payers:\nUHC, Aetna, Cigna")
stat(s, 3.4, 1.5, 2.6, "10", "topics: 8 clinical\n+ 2 payment")
stat(s, 6.2, 1.5, 2.6, "42", "documents processed,\nwith Medicare baseline")
box(s, 9.2, 1.5, 3.5, 5.2, LIGHT)
text(s, 9.45, 1.65, 3.1, 0.5, "Rejected, and why", size=18, color=INK, bold=True)
text(s, 9.45, 2.2, 3.1, 4.4, [
    ("Anthem: robots.txt disallows its policies", {"size": 14}),
    ("Humana: no current commercial policies found", {"size": 14}),
    ("Sleep studies: only Aetna has its own full criteria", {"size": 14}),
    ("Cigna payment policies: robots-disallowed", {"size": 14}),
    ("LCD details: AMA license, left to the owner", {"size": 14}),
])
text(s, 0.6, 3.7, 8.3, 0.4, "Topics", size=18, color=INK, bold=True)
text(s, 0.6, 4.15, 4.2, 2.6, [
    ("Bariatric surgery", {}), ("Hyperbaric oxygen", {}), ("Transcatheter aortic valve", {}),
    ("Cochlear implants", {}), ("Vagus nerve stimulation", {}),
], size=15)
text(s, 4.6, 4.15, 4.3, 2.6, [
    ("Negative pressure wound therapy", {}), ("Epidural steroid injections", {}),
    ("Breast reduction", {}),
    ("Payment: telehealth modifiers and fees", {"bold": True, "color": TEAL}),
    ("Payment: rebundling and modifier 25", {"bold": True, "color": TEAL}),
], size=15)

# 5 Trust ---------------------------------------------------------------
s = content_slide("Trust is enforced in plain code, not by the model",
                  "Confidence = 0.5 x quote check + 0.3 x agreement of the two runs + 0.2 x code checks. "
                  "The LLM's own confidence is never used.")
stat(s, 0.6, 1.5, 2.4, "395", "quotes accepted\nby the checker", color=TEAL)
stat(s, 3.1, 1.5, 2.4, "1", "corrected\n(location fixed)", color=AMBER)
stat(s, 5.6, 1.5, 2.4, "0", "rejected after\nfixes", color=INK)
stat(s, 8.1, 1.5, 4.6, "143 / 157", "shared fields where the two\nextraction runs agree", color=INK)
items = [
    ("Every stated fact needs a quote", "Found in the cited page or section, else anywhere (corrected), else rejected and never compared."),
    ("\"Not stated\" is not \"no\"", "Silence is ranked as a gap, separately from true conflicts."),
    ("Disagreement goes to review", "If run A and run B differ, the field becomes needs_review (14 fields)."),
    ("Licensed text masked", "CPT descriptions and InterQual / MCG criteria are never stored or shown."),
]
for i, (h, b) in enumerate(items):
    x = 0.6 + (i % 2) * 6.15
    y = 3.75 + (i // 2) * 1.55
    box(s, x, y, 5.95, 1.4, LIGHT)
    text(s, x + 0.25, y + 0.12, 5.5, 0.45, h, size=17, color=INK, bold=True)
    text(s, x + 0.25, y + 0.6, 5.5, 0.8, b, size=14)

# 5b Checker decision flow ----------------------------------------------
s = content_slide("How one extracted fact is checked",
                  "Plain code, no AI. Counts from the saved run: 395 accepted, 1 corrected, 0 rejected, 339 not stated.")
GREEN_T = TEAL
node(s, 0.6, 3.2, 1.8, 1.1, "Extracted value", sub="from run A or run B", fill=SRC, size=14)
arrow(s, 2.4, 3.75, 2.75, 3.75)
node(s, 2.75, 2.95, 1.7, 1.6, "Stated?", fill=WHITE, line=INK, shape=MSO_SHAPE.DIAMOND, size=14)
arrow(s, 3.6, 2.95, 3.6, 2.4, label="No", lx=3.7, ly=2.5)
node(s, 2.5, 1.4, 2.2, 1.0, "Not stated: 339", sub="null value, shown as a gap", fill=LIGHT, size=14)
arrow(s, 4.45, 3.75, 4.85, 3.75, label="Yes", lx=4.4, ly=3.3)
node(s, 4.85, 2.85, 2.1, 1.8, "Quote in the cited page or section?", fill=WHITE, line=INK,
     shape=MSO_SHAPE.DIAMOND, size=12)
arrow(s, 6.95, 3.75, 7.45, 3.75, label="Yes", lx=6.95, ly=3.3)
node(s, 7.45, 3.3, 2.3, 0.9, "Accepted: 395", fill=TEAL, color=WHITE, size=15)
arrow(s, 5.9, 4.65, 5.9, 4.95, label="No", lx=6.0, ly=4.55)
node(s, 4.85, 4.95, 2.1, 1.75, "Quote anywhere in the document?", fill=WHITE, line=INK,
     shape=MSO_SHAPE.DIAMOND, size=12)
arrow(s, 6.95, 5.825, 7.45, 5.825, label="Yes", lx=6.95, ly=5.4)
node(s, 7.45, 5.375, 2.3, 0.9, "Corrected: 1", sub="location fixed", fill=AMBER, color=WHITE, size=15)
arrow(s, 4.85, 5.825, 4.3, 5.825, label="No", lx=4.35, ly=5.4)
node(s, 0.6, 5.375, 3.7, 0.9, "Rejected: 0", sub="never compared, sent to review", fill=RED, color=WHITE, size=15)
arrow(s, 9.75, 3.75, 10.25, 3.75)
arrow(s, 9.75, 5.6, 10.3, 4.6)
node(s, 10.25, 2.9, 2.55, 1.7, "Confidence", sub="0.5 quote + 0.3 two-run agreement + 0.2 code checks",
     fill=INK, color=WHITE, size=16)
arrow(s, 11.9, 4.6, 11.9, 5.375, label="runs differ", lx=11.95, ly=4.8, lcolor=GREY)
node(s, 10.25, 5.375, 2.55, 0.9, "needs_review", sub="review queue", fill=LIGHT, size=15)

# 6 Results chart -------------------------------------------------------
s = content_slide("86 ranked leads: 27 conflicts, 57 gaps, 2 stale",
                  "Score breakdown visible per finding: size, payment relevance, confidence.")
cd = CategoryChartData()
cd.categories = ["Conflicts", "Not-stated gaps", "Past review date"]
cd.add_series("Findings", (27, 57, 2))
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.6), Inches(1.5), Inches(7.2), Inches(5.2), cd)
ch = gf.chart
ch.has_legend = False
ch.has_title = False
pl = ch.plots[0]
pl.gap_width = 60
pl.has_data_labels = True
dl = pl.data_labels
dl.position = XL_LABEL_POSITION.OUTSIDE_END
dl.font.size = Pt(16)
dl.font.bold = True
dl.font.color.rgb = DARK
for idx, col in enumerate([INK, TEAL, AMBER]):
    pt = pl.series[0].points[idx]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = col
ch.category_axis.tick_labels.font.size = Pt(14)
ch.category_axis.tick_labels.font.color.rgb = DARK
ch.category_axis.reverse_order = True
ch.category_axis.format.line.color.rgb = RGBColor(0xC8, 0xD2, 0xD8)
ch.value_axis.visible = False
ch.value_axis.has_major_gridlines = False
flow = [
    ("Normalise", "same service, same population (never adults vs adolescents)", LIGHT, INK),
    ("Compare per indication", "payer vs payer, payer vs Medicare", LIGHT, INK),
    ("Classify", "conflict  |  not-stated gap  |  stale", TEAL, WHITE),
    ("Score", "size + payment relevance + confidence, breakdown shown", TEAL, WHITE),
    ("Lead for review", "difference, why it matters, audit check, source per side", AMBER, WHITE),
]
for i, (h, sub, f, col) in enumerate(flow):
    y = 1.55 + i * 1.02
    node(s, 8.3, y, 4.4, 0.75, h, sub=sub, fill=f, color=col, size=14)
    if i < len(flow) - 1:
        arrow(s, 10.5, y + 0.75, 10.5, y + 1.02)

# 7 Clinical leads ------------------------------------------------------
s = content_slide("Clinical leads: bariatric and hyperbaric oxygen",
                  "Scores 81.2 for the procedure conflicts. Medicare baseline: NCD 100.1 and NCD 20.29.")
card(s, 0.6, 1.5, 6.0, 5.2, "Bariatric surgery", [
    ("SADI-S and endoscopic sleeve gastroplasty: covered at Cigna (SADI-S also at Aetna), unproven at UHC", {}),
    ("Adult BMI thresholds: Cigna 35 alone / 30 with a comorbidity; UHC and Aetna 40 / 35", {}),
    ("Audit idea: check claims for these procedures against each payer's own rule on the date of service", {"italic": True, "color": TEAL}),
], body_size=17, band=INK)
cardstats(s, 0.6, 8, 23, 81.2)
card(s, 6.75, 1.5, 6.0, 5.2, "Hyperbaric oxygen", [
    ("6 conditions covered by all 3 commercial payers, not by Medicare NCD 20.29 (e.g. thermal burns, sudden hearing loss)", {}),
    ("Actinomycosis: covered by Medicare only", {}),
    ("Sudden hearing loss start window: Cigna 4 weeks, Aetna 3 months; Aetna caps diabetic-wound HBOT at 60 sessions", {}),
], body_size=17, band=TEAL)
cardstats(s, 6.75, 9, 13, 81.2)

# 8 TAVR / cochlear ----------------------------------------------------
s = content_slide("Clinical leads: TAVR and cochlear implants",
                  "Medicare baseline: NCD 20.32 (TAVR) and NCD 50.3 (cochlear).")
card(s, 0.6, 1.5, 6.0, 5.2, "Transcatheter aortic valve", [
    ("Commercial payers require symptoms; Medicare NCD 20.32 also addresses asymptomatic severe stenosis", {}),
    ("Aetna and Cigna state a minimum ejection fraction; Medicare requires an in-person operator evaluation", {}),
    ("Only Medicare and UHC state operator / hospital volume rules; only Aetna addresses bicuspid stenosis", {}),
], body_size=17, band=INK)
cardstats(s, 0.6, 1, 12, 73.1)
card(s, 6.75, 1.5, 6.0, 5.2, "Cochlear implants", [
    ("Single-sided / asymmetric hearing loss: covered by all 3 commercial payers, not by Medicare NCD 50.3", {}),
    ("Hearing-aid trial and minimum hearing-loss (dB) rules differ between Aetna and Cigna", {}),
    ("UHC states a pediatric minimum age and defers part of its criteria to InterQual (only the deferral is recorded)", {}),
], body_size=17, band=TEAL)
cardstats(s, 6.75, 3, 11, 81.2)

# 9 Payment leads -------------------------------------------------------
s = content_slide("Payment leads: telehealth rules differ by payer",
                  "Medicare baseline: 42 CFR 410.78 and 414.65, hand-saved by the team because eCFR refuses automated clients.")
rows = [
    ("Rule", "UnitedHealthcare", "Aetna", "Medicare (42 CFR)"),
    ("Audio-only telehealth", "Paid (modifier 93, POS 02/10)", "Not paid", "Only into the home, modifier 93 / FQ"),
    ("Originating-site fee (Q3014, T1014)", "Conditional", "Never paid", "Conditional, not for home"),
    ("Telehealth modifier", "GT / 95 informational", "GT / 95 required", "93 / FQ for audio-only"),
    ("Home mental health: in-person visit in 6 months", "Not stated", "Not stated", "Required"),
]
tbl = s.shapes.add_table(len(rows), 4, Inches(0.6), Inches(1.5), Inches(12.1), Inches(3.6)).table
widths = [3.4, 2.9, 2.6, 3.2]
for j, wv in enumerate(widths):
    tbl.columns[j].width = Inches(wv)
for i, r in enumerate(rows):
    for j, v in enumerate(r):
        c = tbl.cell(i, j)
        c.fill.solid()
        c.fill.fore_color.rgb = INK if i == 0 else (LIGHT if i % 2 else WHITE)
        tf = c.text_frame
        tf.paragraphs[0].text = ""
        run = tf.paragraphs[0].add_run()
        run.text = v
        run.font.size = Pt(14)
        run.font.name = BODY
        run.font.bold = (i == 0 or j == 0)
        run.font.color.rgb = WHITE if i == 0 else (AMBER if v == "Not stated" else DARK)
text(s, 0.6, 5.4, 12.1, 1.4, [
    ("Rebundling: UHC publishes its bypass-modifier list, a modifier 25 rule and quarterly edit updates; "
     "Aetna's public manual has none of these but states a 24-month overpayment notice window.", {"size": 15}),
    ("Audit idea: test audio-only and originating-site-fee claims against each payer's own rule.",
     {"size": 15, "italic": True, "color": TEAL}),
])

# 10 Version diff -------------------------------------------------------
s = content_slide("Version diff: the rule depends on the date",
                  "Payers publish only their current version, so real before/after pairs come from the CMS Coverage API. "
                  "Every refresh stores changed payer files as new versions.")
diffs = [
    ("Cochlear implants", "2005 -> 2022", "Hearing-test threshold 40% -> 60%"),
    ("Vagus nerve stimulation", "2007 -> 2019", "Depression: non-covered -> covered in CMS-approved studies"),
    ("Hyperbaric oxygen", "2006 -> 2017", "Topical oxygen moved to contractor discretion"),
    ("Bariatric surgery", "2012 -> 2013", "Facility certification requirement dropped"),
    ("TAVR", "2019 -> 2026", "Rewritten"),
]
for i, (t, yrs, ch_) in enumerate(diffs):
    y = 1.55 + i * 1.0
    circle_num(s, 0.6, y + 0.08, i + 1, fill=INK)
    text(s, 1.35, y, 3.4, 0.7, t, size=18, color=INK, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 4.8, y, 2.0, 0.7, yrs, size=18, color=TEAL, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 6.9, y, 5.8, 0.7, ch_, size=16, anchor=MSO_ANCHOR.MIDDLE)

# 11 Checks caught mistakes --------------------------------------------
s = content_slide("Our own checks caught our own mistakes",
                  "Good story for traceability: the checker and the two-run comparison found real bugs.")
items = [
    ("Text bug", "Normalisation turned the TM sign into the letters TM, so true quotes were rejected. The checker found it; fixed."),
    ("Wrong BMI", "The rules run read Asian-ancestry BMI thresholds (37.5 / 27.5) as general ones. Two-run disagreement flagged it; fixed."),
    ("Licensed text", "The version diff copied CPT descriptions. A masking step now runs before anything is saved."),
    ("robots.txt", "Python's parser ignored rules without a User-agent line. Found, fixed, and the one cached listing deleted."),
]
for i, (h, b) in enumerate(items):
    x = 0.6 + (i % 2) * 6.15
    y = 1.5 + (i // 2) * 2.65
    card(s, x, y, 5.95, 2.45, h, b, num=i + 1, body_size=15)

# 12 Validation ---------------------------------------------------------
s = content_slide("Validation: measured accuracy",
                  "Tune V1 = UHC bariatric; holdout V2 = Aetna bariatric, scored once. One labeler, "
                  "by hand, without AI. Indicative only.")
rows = [
    ("Field", "Tune V1", "Holdout V2"),
    ("Policy number", "match", "match"),
    ("Effective date", "match", "match"),
    ("Plan type", "match", "miss"),
    ("Procedure codes P / R", "1.0 / 1.0", "0.77 / 1.0"),
    ("Prior authorization", "match", "match"),
    ("Vendor deferral", "miss", "miss"),
    ("Fields correct", "5 of 6", "3 of 6"),
]
tbl = s.shapes.add_table(len(rows), 3, Inches(0.6), Inches(1.5), Inches(6.6), Inches(4.2)).table
for j, wv in enumerate([3.8, 1.4, 1.4]):
    tbl.columns[j].width = Inches(wv)
for i, r in enumerate(rows):
    for j, v in enumerate(r):
        c = tbl.cell(i, j)
        c.fill.solid()
        c.fill.fore_color.rgb = INK if i == 0 else (LIGHT if i % 2 else WHITE)
        tf = c.text_frame
        tf.paragraphs[0].text = ""
        tf.paragraphs[0].alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
        run = tf.paragraphs[0].add_run()
        run.text = v
        run.font.size = Pt(15)
        run.font.name = BODY
        run.font.bold = i == 0
        run.font.color.rgb = WHITE if i == 0 else (RED if v == "miss" else DARK)
box(s, 7.6, 1.5, 5.1, 5.2, LIGHT)
text(s, 7.85, 1.65, 4.6, 0.5, "How the kit works", size=18, color=INK, bold=True)
text(s, 7.85, 2.2, 4.6, 4.4, [
    ("Sample chosen before extraction; tune / holdout split fixed up front", {}),
    ("Guide, workbook and plain-text forms; two labelers work alone", {}),
    ("Codes scored as sets, fixed fields by exact match", {}),
    ("Error analysis on the tune set: the first label missed 17 codes; the labeler re-checked and fixed it", {}),
    ("Holdout run once, nothing tuned after. Misses: plan type and vendor deferral (we said not stated)", {"color": RED}),
], size=14)

# 13 Limitations --------------------------------------------------------
s = content_slide("Limitations and next steps",
                  "Every cut is disclosed in README.md and DATA_SOURCES.md.")
lim = [
    "www.cms.gov blocked on our network: no NCCI PTP / MUE baseline; HCPCS checked by format and presence",
    "Validation set small: 4 policies sampled, 2 scored (1 tune, 1 holdout), single labeler (brief asks 10-15)",
    "AI run covers 6 of 10 topics; 4 clinical topics have the rules run only",
    "Payment topics: UHC vs Aetna (+ Medicare telehealth); Cigna payment policies are robots-disallowed",
    "LCD details need the AMA license; commercial version history builds up with each refresh",
]
nxt = [
    "Load NCCI PTP / MUE from a network that can reach cms.gov",
    "Label 10-15 policies with two labelers; measure agreement",
    "Extend the AI run with a free local model (Ollama)",
    "Fix prior-auth and vendor-deferral extraction",
    "Schedule refresh runs to grow the version history",
]
box(s, 0.6, 1.5, 6.0, 5.2, LIGHT)
text(s, 0.85, 1.65, 5.5, 0.5, "Limitations", size=20, color=INK, bold=True)
text(s, 0.85, 2.25, 5.5, 4.4, [(t, {}) for t in lim], size=17)
box(s, 6.75, 1.5, 6.0, 5.2, RGBColor(0xE3, 0xF1, 0xF1))
text(s, 7.0, 1.65, 5.5, 0.5, "Next steps", size=20, color=TEAL, bold=True)
text(s, 7.0, 2.25, 5.5, 4.4, [(t, {}) for t in nxt], size=17)

# 14 Demo / close -------------------------------------------------------
s = prs.slides.add_slide(BLANK)
bg(s, INK)
text(s, 0.6, 0.35, 12.1, 0.9, "Live demo: every lead traceable to its source", size=34, color=WHITE,
     font=HEAD, bold=True, anchor=MSO_ANCHOR.MIDDLE)
FRAME = RGBColor(0x2A, 0x55, 0x78)
picture(s, "finding", 0.66, 1.5, 5.9, frame=FRAME)
picture(s, "charts", 6.77, 1.5, 5.9, frame=FRAME)
SOFT = RGBColor(0xCF, 0xDD, 0xE6)
text(s, 0.6, 4.95, 6.0, 0.6, "Ranked lead: score breakdown, audit check, quote and source per payer",
     size=14, color=SOFT)
text(s, 6.71, 4.95, 6.0, 0.6, "Overview: findings by topic and the topic x payer heatmap", size=14, color=SOFT)
box(s, 0.6, 5.65, 12.1, 0.75, RGBColor(0x14, 0x3F, 0x60))
text(s, 0.85, 5.7, 11.7, 0.65, "pip install -e \".[dev]\"   ->   python -m streamlit run app/dashboard.py"
     "   (offline)", size=15, color=WHITE, font="Courier New", anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.6, 6.55, 12.1, 0.45, "7 tabs: Overview, Ranked findings, Side by side, Source view, Version diff, "
     "Accuracy, Review queue.  Findings are leads for review, not accusations.",
     size=13, color=AMBER, italic=True)

prs.save(OUT)
print("saved", OUT, len(prs.slides), "slides")