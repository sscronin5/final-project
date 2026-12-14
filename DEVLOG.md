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