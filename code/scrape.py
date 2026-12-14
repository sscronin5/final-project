"""
Stage 1 - EXTRACT (web scraping)

For each year, download the Wikipedia page "<year> in film" and pull out the
"Highest-grossing films" table (top 10 movies worldwide for that year).
All years are stacked into one DataFrame and saved as a raw CSV in cache/.

Run from the project root:
    python code/scrape.py
"""
import time
from io import StringIO
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

# ---- settings ---------------------------------------------------------------
FIRST_YEAR = 2010
LAST_YEAR = 2025
BASE_URL = "https://en.wikipedia.org/wiki/{year}_in_film"

# Wikipedia blocks requests that don't say who they are, so we send a User-Agent.
HEADERS = {"User-Agent": "IST356-final-project/1.0 (student project; sscronin@syr.edu)"}

ROOT = Path(__file__).resolve().parent.parent      # project folder
RAW_FILE = ROOT / "cache" / "box_office_raw.csv"   # cache/ comes from the course template


def get_page_html(year: int) -> str:
    """Download the '<year> in film' page and return its HTML as text."""
    url = BASE_URL.format(year=year)
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()          # stop with an error on 404, 403, etc.
    return response.text


def extract_top_grossing_table(html: str) -> pd.DataFrame:
    """Find the table that comes right after the 'Highest-grossing films' heading."""
    soup = BeautifulSoup(html, "lxml")

    heading = soup.find(id="Highest-grossing_films")
    if heading is None:
        raise ValueError("Could not find a 'Highest-grossing films' heading on this page")

    table = heading.find_next("table", class_="wikitable")
    if table is None:
        raise ValueError("Found the heading but no table after it")

    # pandas turns the HTML <table> into a DataFrame for us
    df = pd.read_html(StringIO(str(table)))[0]
    return df


def scrape_year(year: int) -> pd.DataFrame:
    """Scrape one year and tag every row with that year."""
    html = get_page_html(year)
    df = extract_top_grossing_table(html)
    df["year"] = year
    return df


def main():
    frames = []
    for year in range(FIRST_YEAR, LAST_YEAR + 1):
        try:
            df = scrape_year(year)
            frames.append(df)
            print(f"{year}: {len(df)} rows")
        except Exception as e:
            # one bad page shouldn't kill the whole run
            print(f"{year}: FAILED - {e}")
        time.sleep(1)    # be polite to Wikipedia: one request per second

    all_years = pd.concat(frames, ignore_index=True)
    RAW_FILE.parent.mkdir(parents=True, exist_ok=True)
    all_years.to_csv(RAW_FILE, index=False)
    print(f"\nSaved {len(all_years)} rows to {RAW_FILE}")


if __name__ == "__main__":
    main()