"""The dashboard renders from the saved results without errors (offline demo)."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not (ROOT / "results" / "findings.json").exists(), reason="no saved results")
def test_dashboard_renders():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app" / "dashboard.py"), default_timeout=120).run()
    assert not at.exception, at.exception
    assert len(at.tabs) == 7  # overview + the 6 required views
