"""Record a captioned walkthrough of the running dashboard (webm).

Needs: pip install playwright; python -m playwright install ffmpeg; Microsoft Edge.
Run the dashboard first (streamlit run app/dashboard.py), then:
    python tools/record_demo.py <output_dir>
Convert to MP4 with ffmpeg: ffmpeg -i <file>.webm -c:v libx264 -pix_fmt yuv420p demo.mp4
"""
import sys, time
from playwright.sync_api import sync_playwright

out = sys.argv[1]
W, H = 1600, 900

CAP_JS = """(t) => {
  let d = document.getElementById('demo-cap');
  if (!d) { d = document.createElement('div'); d.id = 'demo-cap'; document.body.appendChild(d);
    Object.assign(d.style, {position:'fixed', left:'50%', bottom:'28px', transform:'translateX(-50%)',
      background:'rgba(11,37,69,0.92)', color:'#fff', padding:'14px 26px', borderRadius:'12px',
      font:'600 22px Segoe UI, sans-serif', zIndex:99999, maxWidth:'1300px', textAlign:'center',
      boxShadow:'0 6px 24px rgba(0,0,0,.3)'}); }
  d.textContent = t; d.style.display = t ? 'block' : 'none';
}"""


def cap(pg, text, secs):
    pg.evaluate(CAP_JS, text)
    time.sleep(secs)


def scroll(pg, dy, steps=6, pause=0.25):
    pg.mouse.move(1000, 450)
    for _ in range(steps):
        pg.mouse.wheel(0, dy / steps)
        time.sleep(pause)


def tab(pg, name):
    scroll(pg, -4000, steps=2, pause=0.1)
    pg.get_by_role("tab", name=name).click()
    time.sleep(2.5)


with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    ctx = b.new_context(viewport={"width": W, "height": H},
                        record_video_dir=out, record_video_size={"width": W, "height": H})
    pg = ctx.new_page()
    pg.goto("http://localhost:8501", wait_until="networkidle")
    pg.wait_for_selector(".hero", timeout=60000)
    time.sleep(3)
    pg.add_style_tag(content="header[data-testid='stHeader']{display:none}")

    cap(pg, "PolicyBench: public payer policies to ranked, cited payment-integrity leads", 5)
    cap(pg, "42 documents | 10 topics (2 payment) | UHC, Aetna, Cigna vs Medicare", 5)
    cap(pg, "86 leads: 27 true conflicts, 57 'not stated' gaps, 2 stale policies", 5)
    scroll(pg, 820)
    cap(pg, "Findings by topic, and which payer each lead involves", 6)
    scroll(pg, 700)
    cap(pg, "Pipeline: ingest > extract > citation check > normalize > score > dashboard", 5)

    tab(pg, "Ranked findings")
    cap(pg, "Every lead is scored by size, payment relevance and confidence, with the breakdown shown", 6)
    pg.get_by_text("Evidence, audit check and sources").first.click()
    time.sleep(1.5)
    scroll(pg, 420)
    cap(pg, "Each side shows its exact quote and page, why it matters for payment, and an audit check", 7)
    cap(pg, "Findings are leads for review, not accusations", 4)

    tab(pg, "Side by side")
    cap(pg, "Side by side: the same service and population across payers and Medicare", 6)
    scroll(pg, 500)
    cap(pg, "'Not stated' is kept separate from 'no'", 4)

    tab(pg, "Source view")
    cap(pg, "Source view: every stated fact links back to its source text", 6)
    scroll(pg, 500)
    cap(pg, "Citation checker: 395 accepted, 1 corrected, 0 rejected", 5)

    tab(pg, "Version diff")
    cap(pg, "Version diff between real dated versions of the same policy", 6)
    scroll(pg, 500)
    cap(pg, "e.g. bariatric 2012 > 2013: facility certification requirement dropped", 4)

    tab(pg, "Accuracy")
    cap(pg, "Confidence is computed (quote match, code checks, two-run agreement), never the model's own", 6)
    scroll(pg, 500)
    cap(pg, "Hand-labeled: tune set 5 of 6 fields; holdout scored once, 3 of 6. Nothing tuned after", 7)

    tab(pg, "Review queue")
    cap(pg, "Review queue: items marked needs_review, with their computed confidence, for a person to check", 5)
    scroll(pg, -4000, steps=2, pause=0.1)
    tab(pg, "Overview")
    cap(pg, "Runs offline from saved results, no API key. github.com/prakathi-gif/catalyst-crew", 6)

    path = pg.video.path()
    ctx.close()
    b.close()
print(path)
