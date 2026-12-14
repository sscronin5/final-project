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