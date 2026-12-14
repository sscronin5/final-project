"""Unit tests for the cleaning functions in code/transform.py.  Run:  pytest"""
import math
import sys
from pathlib import Path

# make code/ importable no matter where pytest is run from
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))

from transform import (clean_column_name, clean_money, parse_rating,
                       get_rating, parse_runtime, looks_like_sequel)


def test_clean_column_name_removes_footnote():
    assert clean_column_name("Worldwide gross[a]") == "worldwide_gross"
    assert clean_column_name("Title") == "title"


def test_clean_money_plain_and_footnote():
    assert clean_money("$1,066,969,703") == 1066969703
    assert clean_money("$1,362,029,918[2]") == 1362029918


def test_clean_money_words():
    assert clean_money("$1.4 billion") == 1_400_000_000
    assert clean_money("$950 million") == 950_000_000


def test_clean_money_missing():
    assert math.isnan(clean_money(None))
    assert math.isnan(clean_money("TBA"))


def test_parse_rating_formats():
    assert parse_rating("7.8/10") == 7.8
    assert parse_rating("88%") == 88
    assert parse_rating("80/100") == 80
    assert math.isnan(parse_rating("N/A"))


def test_get_rating_picks_right_source():
    ratings = [{"Source": "Internet Movie Database", "Value": "6.8/10"},
               {"Source": "Rotten Tomatoes", "Value": "88%"}]
    assert get_rating(ratings, "Rotten Tomatoes") == 88
    assert math.isnan(get_rating(ratings, "Metacritic"))


def test_parse_runtime():
    assert parse_runtime("141 min") == 141
    assert math.isnan(parse_runtime("N/A"))


def test_looks_like_sequel():
    assert looks_like_sequel("Toy Story 3")
    assert looks_like_sequel("Frozen II")
    assert looks_like_sequel("Avatar: The Way of Water")
    assert not looks_like_sequel("Barbie")
    assert not looks_like_sequel("Oppenheimer")