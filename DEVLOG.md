# Dev log

Short notes on what I tried, what broke, what I changed, and when AI was wrong.

## Dec 14 - Setup
- Started from the professor's IST356 template (dev container, code/, tests/, cache/)
- Picked topic: do critics predict box office? Why I picked it: ...
- AI note: Claude's first setup steps told me to make a virtual environment and
  save data in data/raw/, which didn't fit my professor's template (dev container
  + cache/ folder). I had to adjust to fit my template.

## Dec 14 - Stage 1: scrape Wikipedia
- scrape.py downloads "<year> in film" pages 2010-2025, 160 films
- Finds the table by its heading instead of "first table" because ...
- Messy things I noticed in the CSV: ...

## Dec 14 - Stage 2: OMDb API
- First run: 155/160 found
- The 5 misses were all Chinese/Japanese films. Why they failed: ...
- Fix: TITLE_OVERRIDES looks those films up by IMDb ID instead of title
- Second run: 160/160. Only 5 new API calls because of the cache.

## Dec 14 - Stage 3: clean + merge (transform.py)
- Goal: turn text into numbers so I can compare ratings and money
  - "$1,066,969,703[2]" -> 1066969703, "7.8/10" -> 7.8, "88%" -> 88, "141 min" -> 141
- Problem found in my raw data: one year's Wikipedia table had the header
  "Worldwide gross[a]" (footnote in the header), so pandas made it a separate
  column, and that year's gross was blank in the normal column.
  - Fix: clean_column_name() strips the [a], then df.T.groupby(level=0).first().T
    combines the two duplicate columns into one
- Reused clean_title() from omdb.py so titles match exactly when merging
- merge(..., validate="one_to_one") makes sure no film matches twice
- looks_like_sequel() guesses from the title (numbers, II/III, "Part", colon)
  - Known weakness: misses remakes (The Lion King), wrongly flags reboots
    (Spider-Man: Homecoming)
- Added tests/test_transform.py: 8 pytest tests for the cleaning functions
- Results when I ran it: ... films | missing gross: ... | missing OMDb: ...
- Anything flagged under "Check these": ...
- What I learned / what surprised me: ...

## Dec 14 - Stage 4: Streamlit dashboard (app.py)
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
- Why I picked these charts: ...

## Dec 14 - Problems getting Streamlit to run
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

