# DEV LOG

Short notes on what I tried, what broke, what I changed, and problems fixed with AI or AI errors.
I got this idea initially from Claude to help track my progress as I completed the assignment

## Stage 1: scrape Wikipedia
- scrape.py downloads 160 films "<year> in film" (10 per year) from the pages 2010-2025
- Finds the table by its header "highest-grossing films" with top 10 worldwide, this was saved into
my cache/box_office_raw.csv
- Messy things I noticed when opening the CSV:
  1. footnotes attached to the numbers creating messy data (ex. ...[2])
  2. one year's column header was "Worldwide gross[a]" (footnote in the header), so pandas made it a separate column and that year's gross ended up in the wrong column
  3. Wikipedia uses long-dashes (--) in titles and OMDb Api used normal hyphens (-), this created a difference in the titles 
  4. I cleaned all of the data later (Stage 3), so the messy data sat for a little bit

Structure of scrape.py
  - get_page_html(year): downloads the page 
  - extract_top_grossing_table(html): find the right table
  - scrape_year(year): add a "year" column 
  - main(): loop over years, pd.concat them together 

## Stage 2: OMDb API
- omdb.py: the second file that I created reads the 160 films from the cached csv file and pulls info from OMDb API ratings (IMDb, Rotten Tomatoes, Metacritics), genre, and runtime
- It uses my API key (from .env and) and loads with load_dotenv and .gitignore to keep it off of my Github 
- First run: 155/160 of the movies were found
- Second run: 160/160 of movies were corrected
- Issues I encountered
  1. 5 films weren't processed (Chinese/Japanese films), whose titles didn't match corresponding from IMDb and OMDb (ex. The Wandering Earth 2 vs. The Wandering Earth II)
  2. FIX: TITLE_OVERRIDES looked specifically at those films, I needed to find the IMDb.com title ID (tt....) in the url

Structure of omdb.py
  - clean_title(title): removes footnotes and symbols like † from Wikipedia titles
  - cache_path(title, year): turns a title into a safe file name for the cache
  - call_omdb(params, path): uses the cached answer if it exists, otherwise calls the API, stops on real errors (bad key, limit reached), saves the answer
  - fetch_movie(title, year) / fetch_by_imdb_id(imdb_id): look up by title or by ID
  - lookup_movie(title, year): uses the IMDb ID override if there is one, otherwise tries
  the box office year, then the year before (December releases earn most money the next year)
  - main(): loops over all 160 films, prints ok / NOT FOUND, saves omdb_raw.json

## Stage 3: clean + merge (transform.py)
- Goal: turn text into numbers so I can compare ratings and money, and merges both into one table saved as cache/films_clean.csv
- Reused clean_title() from omdb.py so the titles are cleaned the exact same way in both tables
- merge(..., validate="one_to_one") joins Wikipedia and OMDb on title AND year, and crashes if any film matches twice (built-in checker)
  - I noticed the importance of year: "How to Train Your Dragon" is in both 2010 and 2025 (the remake), so matching on title alone would break this
- Problems I ran into:
  1. Fix: clean_column_name() strips the [a] so both headers become "worldwide_gross", then df.T.groupby(level=0).first().T combines the two duplicate columns into one
  2. looks_like_sequel() only guesses from the title (numbers, II/III, "Part", colon),
  it misses remakes (The Lion King) and wrongly flags reboots (Spider-Man: Homecoming)
  3. Some films have no Rotten Tomatoes (7) or Metacritic (8) score in OMDb, mostly Chinese films from 2020-2022. Left them blank with (NaN) 
  4. Added a check that flags films with fewer than 1,000 IMDb votes. It caught the 4 wrong matches (promo clips / Q&A videos) from Stage 2

- Added tests/test_transform.py: 8 pytest tests for the cleaning functions
- Results when I ran it: 160 films | missing gross: 0 | missing OMDb: 0

Structure of transform.py
  - clean_column_name(name): "Worldwide gross[a]" -> "worldwide_gross"
  - clean_money(text): money text -> number (also handles "billion" / "million")
  - parse_rating(value): "7.8/10", "88%", "80/100" -> numbers, "N/A" -> blank
  - get_rating(ratings, source): picks one source out of OMDb's Ratings list
  - parse_runtime(text): "141 min" -> 141
  - looks_like_sequel(title): rough guess if a film is a sequel / franchise film
  - load_box_office(path): cleans the Wikipedia table
  - load_omdb(path): cleans the OMDb results
  - main(): merges both, runs the sanity checks, saves films_clean.csv

## Stage 4: Streamlit dashboard (app.py)
- Built the dashboard with Streamlit + Plotly
  - Filters in one row: rating source (Rotten Tomatoes / Metacritic / IMDb),
    year range, genre, original vs sequel
  - Headline numbers: films shown, correlation (r) between rating and gross,
    % sequels
  - Charts: rating vs gross scatter, median gross + median rating for originals
    vs sequels, average rating by year, and a data table
- Data helper functions (add_columns, filter_films, correlation, describe_r)
  are plain pandas with no Streamlit, so they're easy to test and reason about
- Colors: blue = original, orange = sequel (colorblind-safe pair)
- Why I picked these charts:
  - Scatter: best way to see if two numbers move together (rating vs money)
  - Two bar charts instead of one: money and ratings are on different scales
  gets its own chart (one measure per chart)
  - Line chart: shows change over time (are the biggest hits getting better or worse reviewed?)
  - Data table: so anyone can check the actual numbers behind the charts
  - Additionally, legend on the top of the streamlit makes the presentation more viewer friendly (any questions are answered in legend - how ratings vary and work)

Structure of app.py
  - RATINGS / RATING_INFO: dictionaries with the dropdown labels and the legend text
  - add_columns(df): adds gross in billions + an Original / Sequel label
  - filter_films(df, years, genres, types): keeps only the films matching the filters
  - correlation(df, rating_col): r between a rating and gross (skips missing scores)
  - describe_r(r): turns r into words ("a weak positive link")
  - show_rating_legend(films): the ratings legend at the top
  - load_data(): reads the CSV once (cached)
  - main(): builds the page (legend, filters, numbers, charts, table)

## Problems getting Streamlit (and the dev container) to run
- Problem 1: browser said "localhost refused to connect" at localhost:18501
  - Streamlit was actually running fine (terminal said "Uvicorn server started
    on 0.0.0.0:8501")
  - Checked the PORTS tab in VS Code: container port 8501 is forwarded to
    localhost:38501, not 18501 (also in .devcontainer/docker-compose.yml)
  - Fix: open localhost:38501, or use the "Streamlit Run: Current File" button
    from the template's launch.json

- Problem 2: dashboard crashed with OSError: [Errno 5] Input/output error
  - The traceback ended inside .venv/, reading a package file, not in my code
  - What I thought the cause was: I had made a .venv in /workspace (Claude's
    first setup steps told me to), and reading package files from it failed
  - Fix at the time: deactivate, rm -rf .venv, pip install -r requirements.txt
    (everything was already installed in the container's Python), then
    switched the VS Code interpreter to /usr/local/bin/python
  - Claude was wrong here: the venv instructions didn't fit my professor's dev
    container, and the first explanation of the error was incomplete

- Problem 3: the SAME OSError came back (the real cause)
  - pytest: 18 passed, 1 failed. test_omdb_runs crashed reading a cached file
    in cache/omdb/, not anything in .venv, so the venv was a symptom, not the cause
  - Real cause: Finder > Get Info said "Where: iCloud Drive > Desktop". iCloud
    can keep files only online, and Docker can't download them, so reads failed
  - Fix: committed + pushed as a backup, moved the project to
    ~/Projects-Python/final-project (not synced), deleted the old container in
    Docker Desktop (it still pointed at the Desktop folder), then "Dev
    Containers: Rebuild and Reopen in Container" + pip install -r requirements.txt
  - Result: all 19 tests pass

- What I learned: This step in particular made me question some of the foundations and techniques that Claude AI used to solve my problems. I delt with the `OSError` and thought that Claude would be able to help me solve it in a quick manner, but it ended up throwing me for a loop that I needed to keep fixing.

## Final code review + wrong matches
- Looked through all the code and data before filming
- Found 4 films where OMDb matched the WRONG thing (very few IMDb votes):
  - Star Wars: The Last Jedi -> "Cast Live Q&A" video (74 votes)
  - Frozen 2 -> a promo clip (31 votes)
  - Star Wars: The Rise of Skywalker -> "Live from the Red Carpet" special
  - Star Wars: The Force Awakens -> a different entry with the same title (347 votes)
- I noticed it because of the outliers on the IMDb chart: films earning over $1B
  with IMDb ratings around 4
- Fix: added their IMDb IDs to TITLE_OVERRIDES, added a check in transform.py that
  flags any film with fewer than 1,000 IMDb votes, and a smoke test for the same
- Other cleanup: API key only needed for new API calls (cache works without one),
  added .env.example, added .DS_Store to .gitignore, removed extra setup lines
  from test_transform.py
- Added a ratings legend to the top of the dashboard (who rates, scale, how each
  score is calculated, r for each rating)

## Results (from the dashboard)
| Rating | r before fix | r after fix | Median: originals | Median: sequels |
|---|---|---|---|---|
| Rotten Tomatoes (critics) | 0.16 | 0.16 | 77.5% | 77.0% |
| Metacritic (critics) | 0.15 | 0.17 | 65 | 64 |
| IMDb (audiences) | 0.15 | 0.25 | 7.05 | 7.10 |
| Median gross | | | $0.78B | $0.87B |
- Higher median gross: sequels, about $90M more, with almost the same ratings
- Fixing the 4 wrong matches is what revealed that audiences (IMDb) line up with
  box office better than critics. Before the fix, all three looked the same
- Medians didn't change after the fix but r did, because correlation is very
  sensitive to a few extreme values and medians aren't

My answer to "do critics predict the box office?": No, I don't think that critics predict the box office, but I do think that there are trends in which movies people liked more than others. There is a lot more information that is needed to be taken into account in this situation. It is hard enough to say that a poorly rated movie did not do well overall. There is a lot more to include in this decision whether it was "a good movie" or not. Franchise movies did prove to be one of the best rated movies and made the most amount of money.

## Results: Streamlit charts (Rotten Tomatoes, Metacritic, IMDb)
- Scatter (rating vs gross): a big cloud, not a line. Films with mediocre ratings
  still made over $1B, and almost every film above $2B is a sequel
- Bar charts (originals vs sequels): sequels earn more ($0.87B vs $0.78B), but
  critics AND audiences rate them the same, so the extra money isn't from quality
- Line chart (average rating by year): no long-term trend, most years between
  about 68% and 80% on Rotten Tomatoes
  - 2011 lowest (~54%): The Smurfs 21%, Twilight Breaking Dawn 1 25%, Pirates 4
    32%, Transformers 3 35%, Hangover II 35%, Cars 2 40%. Still top 10!
  - 2023 highest (~83%): Barbie, Oppenheimer, Spider-Verse, Mission: Impossible
  - Each point is only ~10 films, so one or two movies swing a year by a lot
- Missing scores: OMDb has no Rotten Tomatoes score for 7 films and no
  Metacritic score for 8, mostly Chinese films from 2020-2022 (COVID years)
- Rotten Tomatoes vs Metacritic: RT counts how MANY critics liked a film,
  Metacritic averages how MUCH they liked it, so a crowd-pleaser can score
  high on RT but only average on Metacritic

## What I'd improve next (gap analysis, in order)
1. Only top 10 per year, I didn't include more movies from each year which may have given me more information and insight at the end. This is the biggest weakness because it limits the whole question. Next time I would collect the top 50-100 films per year.
2. Missing critic scores (2020-2022 Chinese films) -> fill gaps from a second source or do more research in the long run. This would provide more than NaN in my data. 
3. looks_like_sequel guesses from the title (misses remakes like The Lion King, and flags reboots like Spider-Man: Homecoming) -> use real franchise/collection data
4. No statistical test, so I can't say the $90M sequel gap isn't chance. Gross $$ was not adjusted for inflation and data in other countries (Chinese/Japanese films) during COVID years 2020-21 were unusual
