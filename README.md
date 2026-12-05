# semantic-job-search

Semantic search over job offers with Gemini embeddings and Postgres + pgvector.

## Setup

```powershell
Copy-Item .env.example .env   # then fill in the values
docker compose up -d
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Usage

Run from the project root:

```powershell
python -m job_search.index                         # embed data/offers/*.txt into Postgres
python -m job_search.search "python backend junior" # top 3 matching offers
```
