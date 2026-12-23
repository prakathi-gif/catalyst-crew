import zipfile

from policybench import config as cfg, db, ingest, refdata
from policybench.fetch import Fetcher
from conftest import FAKE_HOST, FakeWeb, make_pdf, FAKE_UHC_STYLE_PAGES

URL = f"https://{FAKE_HOST}/fake-policy.pdf"


def _setup(tmp_path, body):
    web = FakeWeb({f"https://{FAKE_HOST}/robots.txt": (404, b"", {}), URL: (200, body, {})})
    fetcher = Fetcher(tmp_path / "cache", delay=0, client=web.client(), allowed_hosts=frozenset({FAKE_HOST}))
    conf = cfg.Config({"fake_topic": "Fake"}, [cfg.Source("fake_topic", "FAKE PAYER", URL)], [])
    return web, fetcher, conf


def test_rerun_processes_only_new_or_changed_files(tmp_path):
    con = db.connect(":memory:")
    web, fetcher, conf = _setup(tmp_path, make_pdf(FAKE_UHC_STYLE_PAGES))
    quiet = lambda *_: None  # noqa: E731

    r1 = ingest.run(con, fetcher, conf, raw_dir=tmp_path / "raw", log=quiet)
    assert r1["new"] == 1
    r2 = ingest.run(con, fetcher, conf, refresh=True, raw_dir=tmp_path / "raw", log=quiet)
    assert r2["new"] == 0 and r2["unchanged"] == 1

    # The payer publishes a changed file: a second version, the first is kept.
    web.routes[URL] = (200, make_pdf(FAKE_UHC_STYLE_PAGES + ["FAKE page added in v2"]), {})
    r3 = ingest.run(con, fetcher, conf, refresh=True, raw_dir=tmp_path / "raw", log=quiet)
    assert r3["new"] == 1
    rows = con.execute("SELECT is_current, n_segments, plan_type, effective_date FROM versions ORDER BY version_id").fetchall()
    assert [tuple(r) for r in rows] == [(0, 2, "commercial", "2099-01-01"), (1, 3, "commercial", "2099-01-01")]


def test_failed_fetch_is_logged_and_run_continues(tmp_path):
    con = db.connect(":memory:")
    web, fetcher, conf = _setup(tmp_path, b"")
    web.routes[URL] = (500, b"server error", {})
    r = ingest.run(con, fetcher, conf, raw_dir=tmp_path / "raw", log=lambda *_: None)
    assert r["failed"] == 1
    assert con.execute("SELECT outcome FROM run_log").fetchone()[0] == "failed"


def test_icd10_loader_and_code_checks(tmp_path):
    z = tmp_path / "fake-icd10.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("x/icd10cm-codes-2099.txt", "Z9990   FAKE code one\nZ9991   FAKE code two\n")
    codes = refdata.load_icd10(z)
    chk = refdata.CodeChecker(codes)
    assert chk.icd10_valid("Z99.90") is True
    assert chk.icd10_valid("Z99.99") is False
    assert refdata.CodeChecker(None).icd10_valid("Z99.90") is None  # list unavailable: unknown, not False
    assert chk.cpt_format_ok("99999") and chk.cpt_format_ok("0000T") and not chk.cpt_format_ok("9999")
    assert chk.hcpcs_format_ok("E0000") and not chk.hcpcs_format_ok("D0000")
    assert chk.present_in("99999", "codes 99999, 88888") and not chk.present_in("9999", "code 99999")


def test_real_config_is_valid():
    conf = cfg.load()
    assert len(conf.topics) == 10
    assert sum(t.startswith("pay_") for t in conf.topics) == 2
    for t in conf.topics:
        payers = {s.payer for s in conf.sources if s.topic == t and s.payer != "Medicare"}
        assert len(payers) >= 2, t
