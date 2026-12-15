# Do Critics Predict the Box Office?
 
IST356 final project by Sawyer Cronin: a Python data pipeline that scrapes, enriches, cleans and visualizes movie box office and ratings data.
 
## Project description
Every year hundreds of new movies are released and a handful earn over a billion dollars. I set out to find out whether those are the films critics love, or whether big franchises make money no matter what the reviews say. This pipeline collects the **10 highest-grossing films worldwide for every year from 2010 to 2025** (160 films) by scraping Wikipedia, looks up each film's critic and audience ratings with the OMDb API, cleans and merges both sources with pandas, and shows the results in an interactive Streamlit dashboard where you can compare Rotten Tomatoes, Metacritic and IMDb ratings against worldwide box office.

## Audience
This is a helpful project for people who are interested in the film industry or just with what makes movies popular. I am an avid movie enjoyer and love to rate my own movies using apps such as "Letterboxd", so I thought this was the perfect project for myself. With Marvel's newest movie, Avengers: Doomsday, right around the corner I wanted to see how the biggest franchise films of the last 15 years performed, which gives context for how a film like Doomsday might do. 
 
## What I found
| Rating | Who rates | Correlation with worldwide gross (r) | Median: originals | Median: sequels/franchise |
|---|---|---|---|---|
| Rotten Tomatoes | Critics | 0.16 | 77.5% | 77.0% |
| Metacritic | Critics | 0.17 | 65 | 64 |
| IMDb | Audiences | 0.25 | 7.05 | 7.10 |
| **Median worldwide gross** | | | **$0.78B** | **$0.87B** |

What this data shows viewers:
My data showed me that ratings and box office are only loosely related: better-rated films earned a little more, but there were lots of exceptions. Audience ratings (IMDb, r = 0.25) lined up with box office a bit better than critic ratings (Rotten Tomatoes and Metacritic, about 0.16). I also learned that sequels earned about $90 million more at the median, but critics and audiences rated them roughly the same, so the extra money probably comes from how popular the franchise itself is (Avengers: Endgame is the top-earning film in my data at about $2.8 billion).
 
## How the pipeline works
| Stage | File | Course technique | What it does | Output |
|---|---|---|---|---|
| 1. Extract | `code/scrape.py` | Web scraping (requests, BeautifulSoup, `pd.read_html`, `pd.concat`) | Downloads Wikipedia's "&lt;year&gt; in film" page for 2010–2025 and pulls out the *Highest-grossing films* table, found by its heading | `cache/box_office_raw.csv` |
| 2. Extract | `code/omdb.py` | Web API (requests, JSON, API key in `.env`, caching, error handling) | Looks up each film in OMDb for ratings, genre and runtime. Every answer is cached so reruns make no API calls. 9 films whose titles don't match OMDb are looked up by IMDb ID (`TITLE_OVERRIDES`) | `cache/omdb/*.json`, `cache/omdb_raw.json` |
| 3. Transform | `code/transform.py` | pandas (regex cleaning, `apply`, `merge(validate="one_to_one")`) | Turns text like `$1,066,969,703[2]`, `88%`, `7.8/10` into numbers, fixes a footnoted column header, merges both sources on title + year, flags suspicious matches | `cache/films_clean.csv` |
| 4. Visualize | `code/app.py` | Streamlit (`@st.cache_data`) + Plotly | Dashboard: ratings legend, filters, correlation, rating vs. gross scatter, originals vs. sequels, ratings over time, data table | browser |
 
## How to install and run
**Requirements:** VS Code with Docker Desktop (dev container) or a GitHub Codespace. The project uses the course's `mafudge/ist356` image.
 
1. Clone the repo and open it in VS Code, then choose **Reopen in Container**, or open it in a GitHub Codespace.
   _Don't keep the folder in an iCloud/OneDrive-synced location like Desktop or Documents. Docker can't read cloud-only files and you'll get `OSError: [Errno 5]`._
2. Install the extra packages (most are already in the image):
   ```bash
   pip install -r requirements.txt
   ```
3. **OMDb API key (only needed for new lookups).** All 160 lookups are already saved in `cache/omdb/`, so the pipeline runs without a key. To make fresh API calls, get a free key at https://www.omdbapi.com/apikey.aspx, then copy `.env.example` to `.env` and paste your key:
   ```
   OMDB_API_KEY=your_key_here
   ```
4. Run the pipeline from the repository root, in order:
   ```bash
   python code/scrape.py       # ~20 seconds (waits 1 second between Wikipedia pages)
   python code/omdb.py         # instant with the cache
   python code/transform.py    # prints 160 films | missing gross: 0 | missing OMDb: 0
   streamlit run code/app.py
   ```
   Or use **Run and Debug → Streamlit Run: Current File** with `app.py` open.
5. Open the dashboard at **http://localhost:38501**. The dev container forwards Streamlit's port 8501 to 38501. Check the **Ports** tab in VS Code if yours differs.
 
## Tests
```bash
pytest tests
```
19 tests, all passing:
- **Unit tests** (`tests/test_unit.py`, `tests/test_transform.py`): the scraper on a fake Wikipedia page with a decoy table, title cleaning, cache file names, the API's previous-year fallback and IMDb ID overrides (using `monkeypatch`, no internet needed), and every cleaning function.
- **Smoke tests** (`tests/test_smoke.py`): run each program end to end, check the final data makes sense (160 films, every gross over $100M, no matches with fewer than 1,000 IMDb votes), and load the Streamlit app with `AppTest`.
 
## Data sources
- **Wikipedia**, "&lt;year&gt; in film" pages, *Highest-grossing films* section, 2010–2025 (e.g. https://en.wikipedia.org/wiki/2023_in_film). Worldwide gross in US dollars.
- **OMDb API** (The Open Movie Database), https://www.omdbapi.com/: IMDb rating and vote count, Rotten Tomatoes score, Metacritic score, genre, runtime, MPAA rating. Free key, 1,000 requests/day.
 
## Known limitations
- **Only hits:** the data covers each year's top 10, so it includes no flops. That limits what it can say about whether ratings matter, and can make the correlations look weaker than they are.
- **Missing critic scores:** OMDb has no Rotten Tomatoes score for 7 films and no Metacritic score for 8, mostly Chinese films from 2020–2022. Those films are left out of that rating's correlation.
- **Title matching:** OMDb's title search sometimes returns the wrong item (promo clips, Q&A videos). Nine films are fixed with IMDb IDs, and `transform.py` plus a smoke test flag any film with fewer than 1,000 IMDb votes.
- **Sequel label is a guess:** `looks_like_sequel()` uses the title (numbers, II/III, "Part", colons). It misses remakes like *The Lion King* and wrongly flags reboots like *Spider-Man: Homecoming*.
- **No statistical test, no inflation adjustment,** and 2020–2021 box office was hit by COVID theater closures.
- **The smoke tests need the internet,** because `test_scrape_runs` downloads Wikipedia live.
 
## Development history
Each stage was built and committed separately, so I didn't lose any of the information along the way. I also included a file called **`DEVLOG.md`** that kept track of what I tried, what broke, and how I fixed it. 

## AI use statement
I used **Claude** throughout this project to act as a coding assistant. It helped me:
- review code and techniques used when I was having difficulty or getting unknown errors
- provided functions and helped create tests to make sure that my code was running fully before moving onto the next part 
- debug setup problems 
    1. the Streamlit port redirected to localhost:38501 instead of usual 18501 we have been using in class
    2. the `OSError: [Errno 5]` that kept crashing my pipeline when adding it to Streamlit: Claude helped fix it when the error came back in my tests, it traced the real cause to my project being stored in an iCloud-synced folder, which I fixed by moving it to a non-synced folder and rebuilding the dev container
- helped add more functions that I didn't know how to do within the assignment (many related to tests, cleaning data, or adjusting the pipeline to be more accessible and visually friendly to audience using Streamlit)
- helped me write **`DEVLOG.md`** so that I would be able to use some of the information later when writing the readme.md
 
What I did myself: chose the topic and question, scraped the data from Wikipedia, called the OMDb API key, wrote a solid outline and began with the functions. I ran every stage and checked its output, looked up the IMDb IDs for films that failed to match, spotted the outliers on the IMDb chart that led to finding 4 wrong matches, and interpreted the results.