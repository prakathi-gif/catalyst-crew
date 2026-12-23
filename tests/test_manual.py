"""Hand-saved sources (sites that refuse automated clients), on clearly fake files."""
import pytest

from policybench import config as cfg
from policybench.ingest import ManualMissing, read_manual

URL = "https://example.invalid/fake-rule"


def _src(name):
    return cfg.Source(topic="t", payer="Fake", url=URL, role="baseline", manual_file=name)


def test_missing_file_is_reported_not_fetched(tmp_path):
    with pytest.raises(ManualMissing):
        read_manual(_src("nope.html"), tmp_path)


def test_file_must_name_its_official_address(tmp_path):
    (tmp_path / "wrong.html").write_text("<html>some other page</html>", encoding="utf-8")
    with pytest.raises(ValueError):
        read_manual(_src("wrong.html"), tmp_path)


def test_good_file_is_fingerprinted(tmp_path):
    (tmp_path / "ok.html").write_text(f'<html><link rel="canonical" href="{URL}">Fake rule text</html>',
                                      encoding="utf-8")
    r = read_manual(_src("ok.html"), tmp_path)
    assert r.status == 200 and r.url == URL and len(r.sha256) == 64 and r.content_type.startswith("text/html")
