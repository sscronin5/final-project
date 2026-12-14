"""
Stage 4 - VISUALIZE (Streamlit dashboard)

Explore the cleaned data: do higher-rated films earn more at the box office,
and do sequels/franchises win regardless of reviews?

Run from the project root (after scrape.py, omdb.py and transform.py):
    streamlit run code/app.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
CLEAN_FILE = ROOT / "cache" / "films_clean.csv"

# rating choices shown to the user -> column in films_clean.csv
RATINGS = {
    "Rotten Tomatoes (critics, %)": "rotten_tomatoes",
    "Metacritic (critics, 0-100)": "metacritic",
    "IMDb (audiences, 0-10)": "imdb_rating",
}
ORIGINAL, SEQUEL = "Original", "Sequel / franchise"
COLORS = {ORIGINAL: "#257de0", SEQUEL: "#f47230"}    # colorblind-safe blue / orange


# ---- data helpers (plain pandas, no Streamlit - easy to test) ------------------

def add_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["gross_billions"] = df["worldwide_gross"] / 1_000_000_000
    df["type"] = np.where(df["looks_like_sequel"], SEQUEL, ORIGINAL)
    return df


def filter_films(df, years, genres, types) -> pd.DataFrame:
    """Keep rows inside the year range, in the chosen genres and types.
    An empty genre list means 'all genres'."""
    mask = df["year"].between(years[0], years[1]) & df["type"].isin(types)
    if genres:
        mask &= df["primary_genre"].isin(genres)
    return df[mask]


def correlation(df, rating_col) -> float:
    """Pearson correlation between a rating and worldwide gross (NaN if too few films)."""
    both = df[[rating_col, "worldwide_gross"]].dropna()
    if len(both) < 3:
        return np.nan
    return both[rating_col].corr(both["worldwide_gross"])


def describe_r(r: float) -> str:
    if np.isnan(r):
        return "not enough films"
    size = abs(r)
    strength = ("no real" if size < 0.1 else "a weak" if size < 0.3
                else "a moderate" if size < 0.5 else "a strong")
    direction = "positive" if r > 0 else "negative"
    return f"{strength} {direction} link" if size >= 0.1 else "no real link"


@st.cache_data
def load_data() -> pd.DataFrame:
    return add_columns(pd.read_csv(CLEAN_FILE))


# ---- page ------------------------------------------------------------------------

def main():
    st.set_page_config(page_title="Do Critics Predict the Box Office?", layout="wide")
    st.title("Do critics predict the box office?")
    st.caption("The 10 highest-grossing films worldwide each year, 2010-2025. "
               "Sources: Wikipedia (box office) and the OMDb API (ratings).")

    if not CLEAN_FILE.exists():
        st.error("No cleaned data yet. Run scrape.py, omdb.py and transform.py first.")
        st.stop()
    films = load_data()

    # filters in one row above the charts
    c1, c2, c3, c4 = st.columns([2, 2, 3, 2])
    rating_label = c1.selectbox("Rating", list(RATINGS))
    rating_col = RATINGS[rating_label]
    years = c2.slider("Years", int(films["year"].min()), int(films["year"].max()),
                      (int(films["year"].min()), int(films["year"].max())))
    genres = c3.multiselect("Main genre (empty = all)",
                            sorted(films["primary_genre"].dropna().unique()))
    types = c4.multiselect("Type", [ORIGINAL, SEQUEL], default=[ORIGINAL, SEQUEL])

    shown = filter_films(films, years, genres, types)
    if shown.empty:
        st.warning("No films match these filters.")
        st.stop()

    # headline numbers
    r = correlation(shown, rating_col)
    m1, m2, m3 = st.columns(3)
    m1.metric("Films shown", len(shown))
    m2.metric("Rating vs. gross correlation (r)",
              "n/a" if np.isnan(r) else f"{r:.2f}", help="-1 to 1. Near 0 = no link.")
    m3.metric("Sequels / franchise films", f"{(shown['type'] == SEQUEL).mean():.0%}")
    st.write(f"For these films, **{rating_label.split(' (')[0]}** scores show "
             f"**{describe_r(r)}** with worldwide box office.")

    # chart 1: rating vs money
    fig = px.scatter(
        shown, x=rating_col, y="gross_billions", color="type",
        color_discrete_map=COLORS, hover_name="title",
        hover_data={"year": True, "gross_billions": ":.2f", rating_col: True, "type": False},
        labels={rating_col: rating_label, "gross_billions": "Worldwide gross ($ billions)",
                "type": ""},
        title="Higher rating, more money?",
    )
    fig.update_traces(marker=dict(size=10, opacity=0.85, line=dict(width=1, color="white")))
    st.plotly_chart(fig)

    # charts 2 + 3: originals vs sequels, one measure per chart
    summary = (shown.groupby("type")
               .agg(median_gross=("gross_billions", "median"),
                    median_rating=(rating_col, "median"),
                    films=("title", "count"))
               .reset_index())
    left, right = st.columns(2)
    for col, measure, label in [(left, "median_gross", "Median gross ($ billions)"),
                                (right, "median_rating", f"Median {rating_label}")]:
        bar = px.bar(summary, x="type", y=measure, color="type", color_discrete_map=COLORS,
                     text_auto=".2f", hover_data={"films": True, "type": False},
                     labels={measure: label, "type": ""}, title=label)
        bar.update_layout(showlegend=False)
        col.plotly_chart(bar)

    # chart 4: are the biggest hits getting better or worse reviewed?
    by_year = shown.groupby("year")[rating_col].mean().reset_index()
    line = px.line(by_year, x="year", y=rating_col, markers=True,
                   labels={rating_col: f"Average {rating_label}", "year": "Year"},
                   title="Average rating of the year's top films")
    line.update_traces(line=dict(color=COLORS[ORIGINAL], width=2), marker=dict(size=8))
    st.plotly_chart(line)

    # the data behind the charts
    with st.expander("See the data"):
        st.dataframe(
            shown[["year", "rank", "title", "type", "primary_genre", "worldwide_gross",
                   "rotten_tomatoes", "metacritic", "imdb_rating", "runtime_min"]]
            .sort_values(["year", "rank"]),
            hide_index=True,
        )


if __name__ == "__main__":
    main()