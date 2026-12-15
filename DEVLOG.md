# Dev log

Short notes on what I tried, what broke, what I changed, and problems fixed with AI or AI errors.
I got this idea initially from AI to help track my progress as I completed the assignment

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

## Problems getting Streamlit to run
- Problem 1: browser said "localhost refused to connect" at localhost:18501
  - Streamlit was actually running fine (terminal said "Uvicorn server started
    on 0.0.0.0:8501")
  - Checked the PORTS tab in VS Code: container port 8501 is forwarded to
    localhost:38501, not 18501
  - Fix: open localhost:38501, or use the "Streamlit Run: Current File" button
    from the template's launch.json
  - Dead end: I also checked my Mac's proxy settings because Chrome suggested
    it. Not the problem, since localhost never leaves my computer.
- Problem 2: dashboard crashed with OSError: [Errno 5] Input/output error
  - The traceback ended inside .venv/, reading a package file, not in my code
  - Cause: I had made a .venv in /workspace (Claude's first setup steps told me
    to). That folder is shared from my Mac into Docker, and reading lots of
    small package files across it failed
  - Fix: deactivate, rm -rf .venv, pip install -r requirements.txt (everything
    was already installed in the container's Python), then switched the VS Code
    interpreter to /usr/local/bin/python
  - AI was wrong here: the venv instructions didn't fit my professor's dev
    container. How I figured that out: ...
- What I learned: ...




## Dec 14 - Readme
- Filled in readme.md: description, how to run, data sources, limitations,
  AI use statement

## Results (from the dashboard)
- r for Rotten Tomatoes vs gross: ...
- r for Metacritic vs gross: ...
- r for IMDb vs gross: ...
- Higher median gross: originals or sequels? ...
- My answer to "do critics predict the box office?": ...

## What I'd improve next (gap analysis)
- Only top 10 per year, so no flops. ...
- looks_like_sequel guesses from the title (misses remakes, flags reboots). ...
- Gross not adjusted for inflation; COVID years 2020-21 are unusual. ...
- Other ideas: ...

## Dec 14 - The real cause of the I/O errors
- After deleting .venv, pytest still failed: test_omdb_runs hit the same
  OSError [Errno 5], this time reading a cached file in cache/omdb/
- So the venv was a symptom, not the cause
- Real cause: the project was in iCloud Drive > Desktop. iCloud can keep
  files only in the cloud, and Docker can't download them, so reads failed
- Fix: moved the project to ~/Projects-Python/final-project (not synced),
  deleted the old container in Docker Desktop, rebuilt the dev container
- Result: all 19 tests pass
- What I learned: ...

---------------------------------------------
## RESULTS -- Streamlit Graphing (rotten tomatoes, metacritics, IMDb)
