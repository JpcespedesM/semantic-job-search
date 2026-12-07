# Semantic Job Search

Searches job postings by meaning and by keywords at once: Gemini embeddings stored in Postgres with pgvector, plus Postgres full-text search, fused with Reciprocal Rank Fusion (RRF). Semantic search finds postings written in English from a query in Spanish; keyword search finds exact terms like "AWS" or "PowerShell" that short queries don't carry enough meaning to reach.

On top of that search sits a small RAG pipeline that matches my CV against the postings: it retrieves the closest ones and asks an LLM, posting by posting, whether I fit and which skills I'm missing.

**Stack:** Python · Gemini embeddings (`gemini-embedding-001`) · Gemini (`gemini-3.8-flash`) with structured output · Pydantic · PostgreSQL + pgvector + full-text search · Docker

## How it works

1. **Indexing** ([index.py](job_search/index.py)): each posting in [data/offers/](data/offers/) is turned into a 768-dimension embedding and stored in Postgres along with its text and source file. Postgres also keeps a `tsvector` of the text in a generated column (`STORED`, with a GIN index), so the keyword index updates itself on every insert.
2. **Search** ([search.py](job_search/search.py)), hybrid by default:
   - **Semantic:** the query is embedded with the same model and the closest postings are returned by cosine distance (pgvector's `<=>` operator). Postings above a distance threshold are filtered out in SQL.
   - **Keywords:** the query is parsed with `websearch_to_tsquery`, so it accepts the syntax of a web search engine (`"machine learning"`, `aws OR azure`, `python -java`), and the matches are ranked with `ts_rank_cd`.
   - **Fusion:** each search returns up to 20 candidates, and RRF combines them by position: every posting scores `1 / (60 + position)` in each list it appears in, and the scores are added. A posting found by both searches rises to the top.
3. **CV matching** ([matcher.py](job_search/matcher.py)):
   - **Retrieval:** the CV is read from a PDF, embedded as a query, and the closest postings (up to 5) are retrieved with their own distance threshold.
   - **Evaluation:** each retrieved posting is sent to the LLM together with the CV and a [versioned prompt](prompts/). The answer follows a Pydantic schema: reasoning, matching skills, missing skills, blocking requirements and a verdict (*fits*, *partial* or *doesnt_fit*). Reasoning comes first in the schema so that the model reasons before it decides.
   - **Output:** the whole run (prompt version, model, date and one result per posting) is a single Pydantic object, saved as JSON to `results/`. If a posting fails (API error or invalid response), its error is recorded and the others are kept.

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

This starts Postgres with pgvector and creates the `job_offers` table from [db/init/](db/init/). The init scripts only run on an empty volume: after a schema change, recreate it with `docker compose down -v` and index again.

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
python -m job_search.search "python backend junior"    # hybrid search, up to 5 postings
python -m job_search.search --mode semantic "..."      # semantic only, within the distance threshold
python -m job_search.search --mode keyword "..."       # keywords only
python -m job_search.matcher                           # evaluate the CV against its closest postings
```

The matcher expects exactly one CV in PDF format in `data/private/`. Both that folder and `results/` are git-ignored, since they contain or describe personal data.

## Observations

Informal tests on the 10 postings:

| Test | Result |
|------|--------|
| Same query in Spanish and in English | Same postings returned: the model is multilingual |
| Query without the posting's exact words ("cloud work on Amazon" for AWS) | Found before the threshold (distance 0.3655); dropped by the 0.36 threshold added later. See [hybrid search](#hybrid-search) |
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
| oferta_2 | Fits | 0.3279 | 0.2490 | Fits |
| oferta_3 | Fits | 0.3598 | 0.2830 | Fits |
| oferta_5 | Partial | 0.3728 | 0.2952 | Partial |
| oferta_9 | Doesn't fit | 0.3798 | 0.2931 | Doesn't fit |
| oferta_4 | Partial | 0.3846 | 0.2992 | Partial |
| oferta_7 | Doesn't fit | 0.3909 | 0.3053 | Doesn't fit |
| oferta_1 | Doesn't fit | 0.3930 | 0.3202 | Doesn't fit |
| oferta_6 | Doesn't fit | 0.4018 | 0.3042 | Doesn't fit |
| oferta_8 | Doesn't fit | 0.4066 | 0.3259 | Doesn't fit |
| oferta_10 | Doesn't fit | 0.4133 | 0.3259 | Doesn't fit |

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

### Hybrid search

Semantic search and keyword search fail in different places, so I ran the same queries in hybrid mode and recorded where each result came from (position in the semantic list / in the keyword list):

| Query | Hybrid result |
|-------|---------------|
| python backend junior | oferta_2 (#1/#1), oferta_3 (#2/–), oferta_4 (#3/–) |
| práctica universitaria en TI | oferta_9 (#1/#1), oferta_6 (#2/–), oferta_5 (#3/–) |
| machine learning engineer | oferta_7 (#1/#1), oferta_1 (–/#2), oferta_4 (#2/–) |
| aws OR azure | oferta_1, oferta_7, oferta_5: keywords only |
| cloud work on Amazon | oferta_1: keywords only |
| chef | oferta_1: keywords only |

To isolate the effect, I also searched for three rare, exact terms, each mentioned in a single posting:

| Term | Semantic (closest, without threshold) | Keywords | Hybrid |
|------|---------------------------------------|----------|--------|
| Workday | oferta_3 at 0.3976: dropped | oferta_3 | oferta_3 (–/#1) |
| Laravel | oferta_10 at 0.3358: kept | oferta_10 | oferta_10 (#1/#1) |
| Lakeflow | oferta_5 at 0.4248: dropped | oferta_5 | oferta_5 (–/#1) |

What the runs show:

- **When both searches agree, the result is clearly first.** A posting first in both lists scores 0.0328; one that is first in only one list scores 0.0164.
- **The distance threshold drops short keyword queries.** Semantic search ranks the right posting first for all three rare terms, but only Laravel passes the 0.36 threshold. The same happens to "aws azure" (0.4021), "aws OR azure" (0.4151) and "cloud work on Amazon" (0.3655). A single term or a few acronyms don't carry enough meaning for the embedding, so semantic search alone returns nothing. Keyword search finds them, and only the right posting.
- **The distance seems to depend on how well known the term is.** Laravel, a widely used framework, sits at 0.3358; Lakeflow, a recent Databricks product, at 0.4248. Three terms are not enough to confirm it, but it is consistent with the acronym queries above.
- **Keyword search has no threshold.** "chef" returns oferta_1, a DevOps posting that mentions Chef, the configuration tool. Semantic search had correctly ruled it out, but any literal match enters the fusion. This is the cost of hybrid search: it trades some precision for recall.
- **Configuration choices:**
  - The text search configuration is `simple` (no stemming, no stop words), since the postings mix Spanish and English and the searches are for keywords. It is extended with `unaccent`, so "practica" finds "práctica".
  - `ts_rank_cd` replaced `ts_rank`, which returned exactly `1e-20` for every posting on queries with a negation, leaving the order to chance.
  - Results are sorted by `id` on ties, so the order is the same on every run.
- **Both lists weigh the same.** Weighting one over the other would need a set of labeled queries to calibrate it.

CV matching is still semantic only: `websearch_to_tsquery` requires every word of the query, so a whole CV as a query matches no posting. Using keywords there would first require extracting them from the CV.

### Evaluating postings with the LLM

To test the evaluation prompt, I ran it on all 10 postings (not only the 5 retrieved) and compared its verdict with the hand labels above. Each prompt change is a new file in [prompts/](prompts/), selected with `PROMPT_VERSION` in [config.py](job_search/config.py):

| Prompt | Agreement with hand labels | What changed |
|--------|----------------------------|--------------|
| [v1](prompts/evaluate_offer_v1.md) | 8/10 | Baseline |
| [v2](prompts/evaluate_offer_v2.md) | 5/6 (run cut short by the API's daily quota) | Only hard requirements are blocking: years of experience, degree or status, a role in another area |
| [v3](prompts/evaluate_offer_v3.md) | 10/10 | Reasoning comes before the verdict; default temperature instead of 0 |

| Posting | Label | v1 | v2 | v3 |
|---------|-------|----|----|----|
| oferta_2 | Fits | Fits | Fits | Fits |
| oferta_3 | Fits | Fits | Partial | Fits |
| oferta_5 | Partial | Doesn't fit | Partial | Partial |
| oferta_4 | Partial | Doesn't fit | Partial | Partial |
| oferta_9 | Doesn't fit | Doesn't fit | Doesn't fit | Doesn't fit |
| oferta_7 | Doesn't fit | Doesn't fit | Doesn't fit | Doesn't fit |
| oferta_1 | Doesn't fit | Doesn't fit | – | Doesn't fit |
| oferta_6 | Doesn't fit | Doesn't fit | – | Doesn't fit |
| oferta_8 | Doesn't fit | Doesn't fit | – | Doesn't fit |
| oferta_10 | Doesn't fit | Doesn't fit | – | Doesn't fit |

What the runs show:

- **The LLM catches what embeddings miss.** oferta_9 is the closest "doesn't fit" posting by distance, but every prompt version rejects it for the right reason: it requires being a current student.
- **v1 was too strict, and the cause was in the prompt.** It treated missing technologies (Databricks, Spark) and exceeding an entry-level experience range as blocking, so both partial postings came out as *doesn't fit*. v2 limits blocking requirements to things that can't be learned in the short term.
- **v2 overcorrected in one place.** oferta_3 dropped to *partial* because the posting lists PowerShell among its requirements, and v2's definition of *partial* is "some required technologies are missing". The prompt did not tell a minor tool apart from a core one.
- **v3 matched all 10 labels.** With the reasoning written before the verdict, the model weighed PowerShell as "a minor gap that can be learned on the job" and kept oferta_3 as *fits*, without any change to the verdict definitions.

Caveats: each version was run once, on 10 postings, and v3 changed two things at once (field order and temperature, since Google recommends the default for Gemini 3), so the improvement can't be attributed to the field order alone. Repeated runs would show how stable the verdicts are.

The raw results are not in the repository because they describe the CV in detail. The tables above summarize them.

## Project structure

| Path | Contents |
|------|----------|
| [job_search/config.py](job_search/config.py) | Settings: models, prompt version, distance thresholds, paths, database |
| [job_search/loader.py](job_search/loader.py) | Reads the postings and the CV (PDF, from the git-ignored `data/private/`) from disk |
| [job_search/embeddings.py](job_search/embeddings.py) | Gemini client (with retries) and embedding calls for documents and queries |
| [job_search/db.py](job_search/db.py) | Postgres connection, insertion, nearest-neighbor search and keyword search |
| [job_search/index.py](job_search/index.py) | Indexing entry point |
| [job_search/search.py](job_search/search.py) | Search entry point: semantic, keyword and hybrid (RRF) search |
| [job_search/matcher.py](job_search/matcher.py) | CV matching: retrieval, LLM evaluation per posting and saving the results |
| [prompts/](prompts/) | Versioned prompts for the LLM evaluation |
| [db/](db/) | Table schema and SQL queries |
| [tests/](tests/) | Unit tests for the RRF fusion (`pytest tests`) |
| [data/offers/](data/offers/) | Job postings used for the index |
| `results/` | Evaluation runs as JSON (git-ignored) |

## Status

The project is complete in its current scope: hybrid search over job postings, and a RAG pipeline that matches my CV against them with an evaluated, versioned prompt.

- [x] Embeddings, pgvector storage and nearest-neighbor search
- [x] Source file stored with each posting
- [x] Distance threshold calibrated on relevant and unrelated queries
- [x] CV retrieval with its own calibrated threshold
- [x] LLM evaluation per posting, with structured output and versioned prompts
- [x] Prompt v3 measured on all 10 postings: 10/10 agreement with the hand labels
- [x] Hybrid search: full-text search fused with semantic search through RRF

## What I learned

- **Documents and queries must be embedded with the same model.** Each embedding model builds its own vector space, so distances only mean something between vectors from the same model and the same output dimensionality. Vectors from two different models aren't comparable, even if they have the same number of dimensions. In practice, changing the embedding model means re-indexing every document, not just the new ones.

- **Task types adapt one model to different uses.** Gemini's embedding model takes a task type that adjusts the vector for its role: `RETRIEVAL_DOCUMENT` for the postings and `RETRIEVAL_QUERY` for searches, so that a short query and a long posting about the same thing end up close together. (Other task types, such as `SEMANTIC_SIMILARITY` or `CLASSIFICATION`, cover other uses.) The choice is measurable: when matching the CV, I tried both retrieval types, and `RETRIEVAL_QUERY` left a wider gap between my CV and CVs from unrelated fields.

- **Semantic search always returns something.** Nearest-neighbor search ranks by distance and returns the k closest results, whether or not any of them is relevant: a query for "chef" still returned 3 tech postings. In a RAG system, those results become the LLM's context, and irrelevant context can lead to a confident but wrong answer. Retrieval has to tell "closest" apart from "relevant" before anything reaches the model.

- **A distance threshold is a decision, not a constant.** I calibrated each threshold with examples I knew the answer to: relevant and unrelated queries for search, and fictional CVs from other fields for CV matching. Then I picked the value by its margin on both sides, not by the first number that separated the groups. The two thresholds also do different jobs. For short queries (0.36), the threshold decides what counts as relevant. For the CV (0.43), it only filters out unrelated fields, and the cap of 5 results does the actual selection, because the distances between tech postings were too close to cut between them. A threshold also only holds for the data it was calibrated on, so it should be recalibrated as postings are added.

- **Semantic and keyword search fail in different places.** Embeddings capture meaning, so they find postings in another language or written with other words, but a single rare term like "Workday" or "Lakeflow" carries too little meaning to pass the distance threshold, even when the right posting is the closest one. Full-text search finds exact terms, but it doesn't know that "Chef" in a DevOps posting is not a cook. RRF combines both lists by position, not by score, so it doesn't need to compare a cosine distance with a text rank, which are on different scales.

- **How a RAG system splits the work.** Retrieval narrows thousands of possible documents down to a few relevant ones; generation reads them and answers. Each step covers what the other can't. Embeddings measure similarity of topic, not requirements: an internship for current students was one of the postings closest to my CV, even though I can't apply. The LLM read the posting and rejected it for the right reason. Retrieval decides what the LLM gets to see, and the LLM decides what it means.

- **Prompts need to be evaluated like code.** Before writing the evaluation prompt, I labeled the 10 postings by hand. Then every prompt change became a new file (v1, v2, v3), and each version was measured against those labels. Agreement went from 8/10 to 10/10, and the process taught me more than the final number:
  - When the model got something wrong, the cause was usually in my prompt, not in the model. v1 applied a rule I wrote ("exceeding an experience range is blocking") exactly as written, and that rule was the problem.
  - Fixing one rule can break another case. v2 fixed the two partial postings but downgraded a fitting one because it was missing a single minor tool. That's why each version should change one thing: v3 changed two at once (field order and temperature), so I can't say which one fixed it.
  - In structured output, field order matters. The model generates fields in the order of the schema, so putting `reasoning` before `verdict` makes it reason first and decide afterwards, instead of justifying a verdict it has already given.

- **Some data shouldn't be in the repository.** The CV lives in a git-ignored folder, but that wasn't enough: the evaluation results describe the CV in detail (years of experience, missing skills, requirements I don't meet), so they're git-ignored too. What's worth sharing is the method, so the README shows summarized tables instead of the raw results. Thinking about who will read a repository is part of designing it.
