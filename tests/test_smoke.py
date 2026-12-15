"""Smoke tests: does each program in the pipeline run, start to finish, without crashing?

Each test runs one program the same way you would from a terminal, in pipeline
order: scrape -> omdb -> transform -> app. Run from the project root with:  pytest
"""

import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent


def run(script):
    """Run a script from code/ like the terminal would, and return the result."""
    return subprocess.run(
        [sys.executable, f"code/{script}"],
        capture_output=True,
        text=True,
        timeout=120,
    )


def test_scrape_runs():
    result = run("scrape.py")
    assert result.returncode == 0, result.stderr
    assert "FAILED" not in result.stdout          # every year scraped
    assert "Saved 160 rows" in result.stdout


@pytest.mark.skipif(not (ROOT / ".env").exists() and not (ROOT / "cache" / "omdb").exists(),
                    reason="needs an OMDb key in .env, or the saved answers in cache/omdb/")
def test_omdb_runs():
    result = run("omdb.py")                       # uses cache/, so no API calls on reruns
    assert result.returncode == 0, result.stderr
    assert "Found 160 of 160 films" in result.stdout


def test_transform_runs():
    result = run("transform.py")
    assert result.returncode == 0, result.stderr
    assert "missing gross: 0" in result.stdout


def test_clean_data_looks_right():
    films = pd.read_csv(ROOT / "cache" / "films_clean.csv")
    assert len(films) == 160                                   # 16 years x 10 films
    assert films["worldwide_gross"].notna().all()
    assert (films["worldwide_gross"] > 100_000_000).all()      # every top-10 film made $100M+
    assert films["year"].between(2010, 2025).all()
    assert (films["imdb_votes"] >= 1000).all()                 # no promo clips matched by mistake


def test_streamlit_app_runs():
    at = AppTest.from_file(str(ROOT / "code" / "app.py"), default_timeout=30)
    at.run()
    assert not at.exception                                     # no crash on load