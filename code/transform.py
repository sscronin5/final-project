"""
Stage 3 - TRANSFORM (pandas)

Clean the scraped box office table and the OMDb results, then merge them
into one tidy table with real numbers instead of text.

    "$1,066,969,703[2]"  ->  1066969703.0
    "7.8/10"             ->  7.8
    "88%"                ->  88.0
    "141 min"            ->  141.0

Run from the project root:
    python code/transform.py
"""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from omdb import clean_title      # reuse the same title cleaning as Stage 2 so titles match

ROOT = Path(__file__).resolve().parent.parent
RAW_FILE = ROOT / "cache" / "box_office_raw.csv"
OMDB_FILE = ROOT / "cache" / "omdb_raw.json"
CLEAN_FILE = ROOT / "cache" / "films_clean.csv"


# ---- small cleaning functions (each one is tested in tests/test_transform.py) ----

def clean_column_name(name: str) -> str:
    """'Worldwide gross[a]' -> 'worldwide_gross'"""
    name = re.sub(r"\[.*?\]", "", name)          # drop footnote markers
    return name.strip().lower().replace(" ", "_")


def clean_money(text) -> float:
    """'$1,066,969,703[2]' -> 1066969703.0   '$1.4 billion' -> 1400000000.0"""
    if pd.isna(text):
        return np.nan
    text = re.sub(r"\[.*?\]", "", str(text)).lower()
    number = re.sub(r"[^0-9.]", "", text)        # keep only digits and the decimal point
    if number == "":
        return np.nan
    value = float(number)
    if "billion" in text:
        value *= 1_000_000_000
    elif "million" in text:
        value *= 1_000_000
    return value


def parse_rating(value) -> float:
    """'7.8/10' -> 7.8   '88%' -> 88.0   '80/100' -> 80.0   'N/A' or missing -> NaN"""
    if pd.isna(value) or value == "N/A":
        return np.nan
    value = str(value).replace("%", "")
    return float(value.split("/")[0])


def get_rating(ratings: list, source: str) -> float:
    """Pick one source out of OMDb's Ratings list:
    [{'Source': 'Rotten Tomatoes', 'Value': '88%'}, ...] -> 88.0"""
    if not isinstance(ratings, list):
        return np.nan
    for r in ratings:
        if r.get("Source") == source:
            return parse_rating(r.get("Value"))
    return np.nan


def parse_runtime(text) -> float:
    """'141 min' -> 141.0"""
    if pd.isna(text) or text == "N/A":
        return np.nan
    return float(str(text).split()[0])


def looks_like_sequel(title: str) -> bool:
    """Rough guess from the title alone: a number or roman numeral at the end,
    'Part', or a subtitle after a colon. Not perfect (remakes like The Lion King
    are missed) - see the readme."""
    title = str(title)
    patterns = [
        r"\b\d+$",                    # Toy Story 3, Frozen 2
        r"\b(II|III|IV|V|VI)\b",      # Frozen II
        r"\bPart\b",                  # Deathly Hallows - Part 1
        r":",                         # Avatar: The Way of Water
    ]
    return any(re.search(p, title) for p in patterns)


# ---- the two tables ------------------------------------------------------------

def load_box_office(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    df.columns = [clean_column_name(c) for c in df.columns]

    # Two raw columns can both become 'worldwide_gross' (one year had a footnote
    # in the header). Combine duplicate columns by taking the first non-empty value.
    df = df.T.groupby(level=0).first().T

    df["title"] = df["title"].apply(clean_title)
    df["worldwide_gross"] = df["worldwide_gross"].apply(clean_money)
    df["rank"] = pd.to_numeric(df["rank"].astype(str).str.extract(r"(\d+)")[0])
    df["year"] = df["year"].astype(int)
    return df[["year", "rank", "title", "distributor", "worldwide_gross"]]


def load_omdb(path: Path) -> pd.DataFrame:
    records = json.loads(path.read_text())
    df = pd.DataFrame(records)

    out = pd.DataFrame({
        "title": df["wiki_title"],
        "year": df["wiki_year"].astype(int),
        "omdb_title": df["Title"],
        "omdb_year": pd.to_numeric(df["Year"], errors="coerce"),
        "imdb_id": df["imdbID"],
        "imdb_rating": df["imdbRating"].apply(parse_rating),
        "imdb_votes": df["imdbVotes"].apply(clean_money),
        "metacritic": df["Metascore"].apply(parse_rating),
        "rotten_tomatoes": df["Ratings"].apply(get_rating, source="Rotten Tomatoes"),
        "runtime_min": df["Runtime"].apply(parse_runtime),
        "genre": df["Genre"],
        "rated": df["Rated"],
        "director": df["Director"],
    })
    # OMDb gives "Action, Adventure, Sci-Fi" - keep the first as the main genre
    out["primary_genre"] = out["genre"].str.split(",").str[0].str.strip()
    return out


def main():
    box = load_box_office(RAW_FILE)
    omdb = load_omdb(OMDB_FILE)

    # one Wikipedia row should match exactly one OMDb row - validate checks that
    films = box.merge(omdb, on=["title", "year"], how="left", validate="one_to_one")
    films["looks_like_sequel"] = films["title"].apply(looks_like_sequel)

    # sanity checks
    missing_gross = films["worldwide_gross"].isna().sum()
    missing_omdb = films["imdb_id"].isna().sum()
    far_years = films[(films["omdb_year"] - films["year"]).abs() > 1]
    print(f"{len(films)} films | missing gross: {missing_gross} | missing OMDb: {missing_omdb}")
    if len(far_years):
        print("Check these - OMDb year is far from the box office year (wrong match?):")
        print(far_years[["year", "title", "omdb_title", "omdb_year"]].to_string(index=False))

    # A real top-10 film has thousands of IMDb votes. A promo clip or Q&A video
    # with the same title has a few hundred - so few votes means a wrong match.
    few_votes = films[films["imdb_votes"].isna() | (films["imdb_votes"] < 1000)]
    if len(few_votes):
        print("Check these - very few IMDb votes (OMDb may have matched a clip or promo):")
        print(few_votes[["year", "title", "omdb_title", "imdb_votes"]].to_string(index=False))

    films.to_csv(CLEAN_FILE, index=False)
    print(f"Saved {CLEAN_FILE}")


if __name__ == "__main__":
    main()