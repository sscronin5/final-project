"""Unit tests: each function on small inputs you can check by hand.

Covers Stage 1 (scrape.py) and Stage 2 (omdb.py).
Stage 3's cleaning functions are tested in test_transform.py.
No internet needed: the Wikipedia page and the OMDb API are faked.
"""

import pytest

import omdb
from omdb import cache_path, clean_title
from scrape import extract_top_grossing_table

# A tiny fake Wikipedia page. It has a decoy table first that also has a
# "Worldwide gross" column, to prove we grab the table under the right heading.
FAKE_PAGE = """
<h2 id="Box_office_records">Box office records</h2>
<table class="wikitable"><tr><th>Record</th><th>Worldwide gross</th></tr>
<tr><td>decoy</td><td>$1</td></tr></table>

<h2 id="Highest-grossing_films">Highest-grossing films</h2>
<table class="wikitable">
<tr><th>Rank</th><th>Title</th><th>Distributor</th><th>Worldwide gross</th></tr>
<tr><td>1</td><td>Barbie</td><td>Warner Bros.</td><td>$1,445,638,421</td></tr>
<tr><td>2</td><td>The Super Mario Bros. Movie †</td><td>Universal</td><td>$1,362,029,918</td></tr>
</table>
"""


# ---- Stage 1: scrape.py --------------------------------------------------------

def test_extract_finds_the_right_table():
    df = extract_top_grossing_table(FAKE_PAGE)
    assert list(df.columns) == ["Rank", "Title", "Distributor", "Worldwide gross"]
    assert len(df) == 2
    assert df["Title"][0] == "Barbie"          # not the decoy table


def test_extract_fails_clearly_without_heading():
    with pytest.raises(ValueError):
        extract_top_grossing_table("<html><p>no table here</p></html>")


# ---- Stage 2: omdb.py ----------------------------------------------------------

def test_clean_title():
    assert clean_title("The Super Mario Bros. Movie †") == "The Super Mario Bros. Movie"
    assert clean_title("Wolf Warrior 2[a]") == "Wolf Warrior 2"
    assert clean_title("  Barbie  ") == "Barbie"


def test_cache_path_is_safe_filename():
    path = cache_path("Spider-Man: No Way Home", 2021)
    assert path.name == "spider_man_no_way_home_2021.json"


def test_lookup_tries_previous_year(monkeypatch):
    """A film listed under 2023 but released Dec 2022 should still be found."""
    asked = []

    def fake_fetch(title, year):              # stands in for the real API call
        asked.append(year)
        if year == 2022:
            return {"Response": "True", "Title": title, "Year": "2022"}
        return {"Response": "False", "Error": "Movie not found!"}

    monkeypatch.setattr(omdb, "fetch_movie", fake_fetch)
    result = omdb.lookup_movie("Avatar: The Way of Water", 2023)
    assert result["Response"] == "True"
    assert asked == [2023, 2022]              # tried the box office year first


def test_lookup_uses_imdb_id_override(monkeypatch):
    """Films in TITLE_OVERRIDES are looked up by IMDb ID, not title."""
    monkeypatch.setitem(omdb.TITLE_OVERRIDES, "Some Film", "tt1234567")
    monkeypatch.setattr(omdb, "fetch_by_imdb_id",
                        lambda imdb_id: {"Response": "True", "imdbID": imdb_id})
    result = omdb.lookup_movie("Some Film", 2023)
    assert result["imdbID"] == "tt1234567"