# Semantic Job Search

Searches job postings by meaning instead of keywords, using Gemini embeddings stored in Postgres with pgvector. A query like "cloud work on Amazon" finds postings that mention AWS, and a query in Spanish finds postings written in English.

This is the retrieval layer of a RAG system that will match my CV against job postings: which ones fit, and which skills I'm missing.

**Stack:** Python · Gemini embeddings (`gemini-embedding-001`) · PostgreSQL + pgvector · Docker

## How it works

1. **Indexing** ([index.py](job_search/index.py)): each posting in [data/offers/](data/offers/) is turned into a 768-dimension embedding and stored in Postgres along with its text and source file.
2. **Search** ([search.py](job_search/search.py)): the query is embedded with the same model and the closest postings are returned by cosine distance (pgvector's `<=>` operator).

Postings and queries use different task types (`RETRIEVAL_DOCUMENT` and `RETRIEVAL_QUERY`). The model is trained so that a short query and a long document with the same meaning end up close in the same vector space.

## Getting started

Requires Python 3, Docker and a Gemini API key.

### 1. Configuration

```powershell
Copy-Item .env.example .env   # then fill in the values
```

### 2. Database

```powershell
docker compose up -d
```

This starts Postgres with pgvector and creates the `job_offers` table from [db/init/](db/init/).

### 3. Installation

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 4. Usage

Run from the project root:

```powershell
python -m job_search.index                             # embed data/offers/*.txt into Postgres
python -m job_search.search "python backend junior"    # up to 5 postings within the distance threshold
```

## Observations

Informal tests on the 10 postings:

| Test | Result |
|------|--------|
| Same query in Spanish and in English | Same postings returned: the model is multilingual |
| Query without the posting's exact words ("cloud work on Amazon" for AWS) | Found: search works by meaning |
| Unrelated query ("Italian cuisine chef"), before the threshold | Still returned 3 postings, with distance above 0.4 |

Semantic search always returns the k closest results, even when none of them is relevant. In a RAG system, those results would be passed to the LLM as context and could lead to a confident but wrong answer. A distance threshold is needed to tell "closest" apart from "relevant".

### Calibrating the distance threshold

To pick the threshold, I ran 5 queries that should match a posting and 5 that shouldn't, and recorded the cosine distance of the top result:

| Query | Expected | Top result | Distance |
|-------|----------|------------|----------|
| práctica universitaria en TI | Relevant | oferta_9 | 0.2032 |
| ingeniero de datos ETL pipelines | Relevant | oferta_5 | 0.2397 |
| machine learning engineer | Relevant | oferta_7 | 0.2772 |
| gestión de proyectos de software ágil | Relevant | oferta_6 | 0.2881 |
| python backend junior | Relevant | oferta_2 | 0.2942 |
| enfermera | Unrelated | oferta_6 | 0.4030 |
| electricista | Unrelated | oferta_5 | 0.4034 |
| piloto de avión | Unrelated | oferta_6 | 0.4146 |
| profesor de música | Unrelated | oferta_6 | 0.4223 |
| chef | Unrelated | oferta_6 | 0.4406 |

The two groups are clearly separated: relevant queries stay at or below 0.29, unrelated ones start at 0.40.

**Why 0.36** (`MAX_DISTANCE` in [config.py](job_search/config.py)):

- **0.40 is too tight:** "enfermera" and "electricista" clear it by only 0.003, so a slightly different unrelated query could slip through.
- **0.30 is too strict:** almost every relevant query would keep only its first result, since the 2nd and 3rd results fall between 0.32 and 0.42.
- **0.36** leaves a margin of about 0.04 above the unrelated queries and 0.07 below the relevant ones. It keeps most 2nd and 3rd results and drops the weakest ones.

With 0.36, all 5 relevant queries return 1–3 postings and all 5 unrelated ones print `No relevant offers found.` The sample is small (10 postings, 10 queries), so the threshold should be recalibrated when more postings are added.

### Calibrating the CV threshold

Matching a CV is a different problem from a short query: the "query" is one long text, and all 10 postings are tech jobs. So instead of relevant vs. unrelated queries, I compared:

1. **My CV against every posting**, with each posting labeled by hand: *fits*, *partial* (useful context for the RAG, e.g. to see missing skills) or *doesn't fit*.
2. **Three fictional control CVs** from unrelated fields (chef, nurse, accountant), to see how close a CV from outside tech gets.

The CV was embedded with both task types, `RETRIEVAL_QUERY` (the CV as the search) and `RETRIEVAL_DOCUMENT` (the CV as one more document):

| Posting | Label | QUERY | DOCUMENT |
|---------|-------|-------|----------|
| oferta_2 | Fits | 0.3279 | 0.2490 |
| oferta_3 | Fits | 0.3598 | 0.2830 |
| oferta_5 | Partial | 0.3728 | 0.2952 |
| oferta_9 | Doesn't fit | 0.3798 | 0.2931 |
| oferta_4 | Partial | 0.3846 | 0.2992 |
| oferta_7 | Doesn't fit | 0.3909 | 0.3053 |
| oferta_1 | Doesn't fit | 0.3930 | 0.3202 |
| oferta_6 | Doesn't fit | 0.4018 | 0.3042 |
| oferta_8 | Doesn't fit | 0.4066 | 0.3259 |
| oferta_10 | Doesn't fit | 0.4133 | 0.3259 |

| Control CV | Closest posting (QUERY) | Closest posting (DOCUMENT) |
|------------|-------------------------|----------------------------|
| Accountant | 0.4453 | 0.3469 |
| Chef | 0.4596 | 0.3529 |
| Nurse | 0.4615 | 0.3601 |

What the numbers show:

- **The ranking works, a cutoff between postings doesn't.** With `RETRIEVAL_QUERY`, the 2 fitting postings come first, then the 2 partial ones. But the gap between the last partial (0.3846) and the next posting that doesn't fit (0.3909) is only 0.006. Any threshold there would be luck.
- **oferta_9 is the expected false positive.** It is an IT internship for university students: very close in topic, ruled out only by a requirement ("be a student") that embeddings don't capture. The LLM in the RAG step is the one that should read and apply requirements like that.
- **The threshold does separate tech CVs from other fields.** With `RETRIEVAL_QUERY`, the farthest posting from my CV is at 0.4133 and the closest posting to a control CV at 0.4453.

**Why `RETRIEVAL_QUERY`:** it leaves a wider gap to the control CVs (0.032 vs 0.021), ranks the partial postings above oferta_9, and is consistent with the rest of the project: the CV searches, the postings are the documents.

**Why 0.43** (`CV_MAX_DISTANCE` in [config.py](job_search/config.py)): it sits halfway between 0.4133 and 0.4453, so it works as a safety net that drops postings from unrelated fields. The actual selection is done by the cap (`MAX_RESULTS = 5`): today the 5 closest are the 2 fitting postings, the 2 partial ones and oferta_9. Since usually more postings pass than the cap allows, `match_cv()` doesn't warn about truncated results like `search()` does.

The sample is small (10 postings, 1 real CV, 3 control CVs). Once postings from other fields are added, the threshold will start filtering for real and should be recalibrated.

## Project structure

| Path | Contents |
|------|----------|
| [job_search/config.py](job_search/config.py) | Settings: model, embedding dimension, paths, database |
| [job_search/loader.py](job_search/loader.py) | Reads the postings and the CV (PDF, from the git-ignored `data/private/`) from disk |
| [job_search/embeddings.py](job_search/embeddings.py) | Gemini embedding calls for documents and queries |
| [job_search/db.py](job_search/db.py) | Postgres connection, insertion and nearest-neighbor search |
| [job_search/index.py](job_search/index.py) | Indexing entry point |
| [job_search/search.py](job_search/search.py) | Search entry point |
| [job_search/matcher.py](job_search/matcher.py) | CV matching for the RAG: retrieves the postings closest to the CV |
| [db/](db/) | Table schema and SQL queries |
| [data/offers/](data/offers/) | Job postings used for the index |

## Roadmap

- [x] Embeddings, pgvector storage and nearest-neighbor search
- [x] Source file stored with each posting
- [x] Distance threshold calibrated on relevant and unrelated queries
- [ ] RAG: match my CV against the retrieved postings

## What I learned

<!-- TODO: fill in with your own words. Ideas: why documents and queries must use the same model; task types; why semantic search always returns something and what that means for RAG. -->

- 
