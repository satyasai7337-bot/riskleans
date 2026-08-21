# AI Risk Manager

An agentic real-time payment risk & investigation system. Instead of a single
fraud-prediction model, every transaction runs through a pipeline of
specialized agents:

```
Transaction
    -> Risk Scoring Agent        (0-100 risk score from deterministic signals)
    -> Investigation Agent       (what happened with this customer before?)
    -> RAG Evidence Agent        (similar past fraud cases + risk policies)
    -> Explanation Agent         (quantified, human-readable reasons)
    -> Decision Agent            (code-enforced: approve / verify / hold)
    -> Human-in-the-loop review  (AI recommends, a human decides on hold/verify)
```

See [`ARCHITECTURE`](#architecture) below, or the full design notes in the
plan this was built from.

## Stack

- **Frontend**: Next.js (App Router) + TypeScript + Tailwind
- **Backend**: Python + FastAPI, async SQLAlchemy
- **AI**: Gemini API (swappable behind a provider interface; runs fully
  offline against a deterministic mock provider until a key is supplied)
- **Database**: PostgreSQL + pgvector (RAG corpus: fraud cases + risk policies)

## Quickstart (local dev, no Docker)

### 1. Postgres

```bash
docker compose up -d postgres
```

(Or point `DATABASE_URL` at any Postgres 14+ instance with the `vector`
extension available -- the seed script creates the extension for you.)

### 2. Backend

```bash
cd backend
python -m venv .venv && .venv\Scripts\activate   # or `source .venv/bin/activate` on macOS/Linux
pip install -r requirements.txt
copy .env.example .env    # or `cp .env.example .env`
python -m app.data.seed   # creates tables + seeds synthetic customers/merchants/transactions + RAG corpus
uvicorn app.main:app --reload
```

Backend runs at `http://localhost:8000`. `LLM_PROVIDER=mock` in `.env` (the
default) runs the full 5-agent pipeline with deterministic, rule-based
stand-ins for Gemini -- no API key needed to see the whole system work.

### 3. Frontend

```bash
cd frontend
npm install
copy .env.local.example .env.local   # or `cp .env.local.example .env.local`
npm run dev
```

Frontend runs at `http://localhost:3000`. Open the dashboard, click
**"Simulate suspicious transaction"**, and watch the full agent trace render
on the transaction detail page.

### 4. Run the tests

```bash
cd backend
pytest
```

Signal-math and decision-threshold tests run with no dependencies. Tests that
touch the database (`test_signals.py`, `test_orchestrator.py`) skip cleanly
if Postgres isn't reachable.

## Switching to a real Gemini key

Set in `backend/.env`:

```
LLM_PROVIDER=gemini
GEMINI_API_KEY=your-key-here
```

Every agent (`app/agents/*.py`) already builds both a real prompt and a
deterministic mock response from the same signals -- flipping the provider
changes nothing else. Re-run a transaction and the same response shape now
comes from live Gemini calls.

## One-command full stack (Docker Compose)

```bash
cp backend/.env.example backend/.env   # edit if needed
docker compose up --build
```

Runs Postgres + backend + frontend together. Seed data separately with:

```bash
docker compose exec backend python -m app.data.seed
```

## Architecture

- **Signals** (`app/agents/signals.py`): deterministic Python, not an LLM --
  amount-vs-average ratio, new device/merchant flags, recent failed attempts,
  velocity, merchant dispute rate, location change. The Risk Agent weighs and
  explains these; it never invents them.
- **Decision Agent** (`app/agents/decision_agent.py`): the one agent that is
  *not* an LLM call. Risk-score-to-action thresholds are hardcoded, matching
  the human-in-the-loop safety requirement -- a hold/verify recommendation
  always needs an explicit human decision (`POST /api/transactions/{id}/review`)
  before it's considered resolved.
- **RAG Evidence Agent** (`app/agents/evidence_agent.py`): pure retrieval —
  embeds the transaction context and does pgvector cosine-similarity search
  over synthetic historical fraud cases and risk-policy documents
  (`app/data/synthetic.py`), returning cited evidence rather than fabricated
  context.
- **LLM/embedding provider abstraction** (`app/llm/`): `LLM_PROVIDER=mock`
  (default) or `gemini`. Mock implementations are deterministic and
  co-located with each agent's real prompt so the two stay in sync.

## API

| Method | Path                              | Purpose                                   |
|--------|-----------------------------------|--------------------------------------------|
| POST   | `/api/transactions`               | Ingest a transaction, run the full pipeline |
| POST   | `/api/transactions/simulate`      | Generate + run a synthetic transaction (`?profile=normal\|suspicious`) |
| GET    | `/api/transactions`               | List transactions with risk/status filters |
| GET    | `/api/transactions/{id}`          | Full transaction + investigation trace     |
| POST   | `/api/transactions/{id}/review`   | Record a human decision (approve/hold/reject) |
| GET    | `/api/dashboard/stats`            | Summary counts for the dashboard           |
