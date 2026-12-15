"""
Stage 2 - EXTRACT (web API)

Read the films scraped in Stage 1 and look up each one in the OMDb API
to get ratings (IMDb, Rotten Tomatoes, Metacritic), genre, runtime, etc.

Every API response is saved to cache/omdb/ so running this again
does NOT use up your 1,000-calls-a-day limit.

Run from the project root (after creating .env with your key):
    python code/omdb.py
"""
import json
import os
import re
import time
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

# ---- settings ---------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
RAW_FILE = ROOT / "cache" / "box_office_raw.csv"     # made by scrape.py
CACHE_DIR = ROOT / "cache" / "omdb"                   # one JSON file per lookup
OUT_FILE = ROOT / "cache" / "omdb_raw.json"           # all results together
OMDB_URL = "https://www.omdbapi.com/"

load_dotenv(ROOT / ".env")              # reads OMDB_API_KEY from the .env file
API_KEY = os.getenv("OMDB_API_KEY")

# Films whose Wikipedia title doesn't match OMDb's title, so the title search fails.
# For these I looked the film up by its IMDb ID instead.
# To find an ID: search the film on imdb.com - it's the tt... part of the page URL,
# e.g. imdb.com/title/tt1234567/  ->  "tt1234567"
TITLE_OVERRIDES = {
    "Demon Slayer: Kimetsu no Yaiba – The Movie: Infinity Castle": "tt32820897",
    "The Battle at Lake Changjin II": "tt16194408",
    "Demon Slayer: Kimetsu no Yaiba Mugen Train": "tt11032374",
    "Shock Wave 2": "tt9597838",
    "The Wandering Earth 2": "tt13539646",
    # These titles DID match something, but the wrong thing (a promo clip, a Q&A
    # video, a red-carpet special). Found by checking films with very few IMDb votes.
    "Star Wars: The Force Awakens": "tt2488496",
    "Star Wars: The Last Jedi": "tt2527336",
    "Star Wars: The Rise of Skywalker": "tt2527338",
    "Frozen 2": "tt4520988",
}


def clean_title(title: str) -> str:
    """Remove Wikipedia extras: footnotes like [a] or [12], and symbols like † * ‡ #."""
    title = re.sub(r"\[.*?\]", "", str(title))
    for symbol in ["†", "‡", "*", "#"]:
        title = title.replace(symbol, "")
    return title.strip()


def cache_path(title: str, year: int) -> Path:
    """Turn 'Spider-Man: No Way Home', 2021 into cache/omdb/spider_man_no_way_home_2021.json"""
    safe_name = re.sub(r"[^A-Za-z0-9]+", "_", title).strip("_").lower()
    return CACHE_DIR / f"{safe_name}_{year}.json"


def call_omdb(params: dict, path: Path) -> dict:
    """Ask OMDb one question. Use the cached answer in `path` if we already asked."""
    if path.exists():
        return json.loads(path.read_text())

    # Only need a key for a real API call - cached answers work without one,
    # so someone without a key can still run the pipeline from the cache.
    if not API_KEY:
        raise SystemExit("No OMDB_API_KEY found. Copy .env.example to .env and paste your key.")

    response = requests.get(OMDB_URL, params={"apikey": API_KEY, **params}, timeout=30)
    response.raise_for_status()
    data = response.json()

    # "Movie not found!" is a normal answer. Anything else (bad key, limit reached)
    # is a real problem, so stop instead of caching a broken answer.
    if data.get("Response") == "False" and data.get("Error") != "Movie not found!":
        raise RuntimeError(f"OMDb error: {data.get('Error')}")

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2))
    time.sleep(0.2)          # small pause between real API calls
    return data


def fetch_movie(title: str, year: int) -> dict:
    """Look up a film by title + year."""
    return call_omdb({"t": title, "y": year, "type": "movie"}, cache_path(title, year))


def fetch_by_imdb_id(imdb_id: str) -> dict:
    """Look up a film by its IMDb ID (used for the TITLE_OVERRIDES films)."""
    return call_omdb({"i": imdb_id}, CACHE_DIR / f"{imdb_id}.json")


def lookup_movie(title: str, year: int) -> dict:
    """Use the IMDb ID if this film is in TITLE_OVERRIDES. Otherwise try the
    box-office year first, then the year before (films released in December
    often earn most of their money the next year)."""
    imdb_id = TITLE_OVERRIDES.get(title, "")
    if imdb_id.startswith("tt") and imdb_id[2:].isdigit():
        return fetch_by_imdb_id(imdb_id)

    for try_year in (year, year - 1):
        data = fetch_movie(title, try_year)
        if data.get("Response") == "True":
            return data
    return data              # still not found: keep the "not found" answer


def main():
    films = pd.read_csv(RAW_FILE)
    results = []
    for _, row in films.iterrows():
        title = clean_title(row["Title"])
        year = int(row["year"])
        data = lookup_movie(title, year)

        # remember which Wikipedia row this answer belongs to (needed for merging later)
        data["wiki_title"] = title
        data["wiki_year"] = year
        results.append(data)

        status = "ok" if data.get("Response") == "True" else "NOT FOUND"
        print(f"{year}  {title}: {status}")

    OUT_FILE.write_text(json.dumps(results, indent=2))
    found = sum(1 for r in results if r.get("Response") == "True")
    print(f"\nFound {found} of {len(results)} films. Saved to {OUT_FILE}")


if __name__ == "__main__":
    main()