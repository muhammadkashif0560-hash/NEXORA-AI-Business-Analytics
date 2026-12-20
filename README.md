# NEXORA AI — Autonomous Multi-Agent Business Intelligence & Management Platform

An AI **Orchestrator** (Gemini) reads a business problem, selects specialist agents (Sales, Finance, Inventory, Customer, Marketing),
runs them on **real database data**, combines the results into an evidence-backed report, and proposes actions that need **human approval**
before any data changes.

**Core principle:** the LLM plans and writes; **numbers are computed in code**; **changes need a human click**.

## Architecture
```
Next.js dashboard  ->  FastAPI  ->  Orchestrator --(Gemini plan)--> 5 Agents --> SQL (SQLite local / Supabase PostgreSQL)
                                        |--(Gemini synthesis)--> Report + Approval queue --> human approves --> DB updated + audit trail
```
No Gemini key? The system automatically falls back to rule-based routing/synthesis, so the demo never breaks.

## Run locally (5 minutes)
**Backend** (Python 3.10+)
```bash
cd backend
python -m venv venv && source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # paste GEMINI_API_KEY (optional but recommended)
uvicorn app.main:app --reload --port 8000
```
Demo data (12 products, 140 customers, ~1000 orders, 6 campaigns, 180 days) is created automatically on first start. API docs: http://localhost:8000/docs

**Frontend** (Node 18+)
```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev                                            # http://localhost:3000
```
**Or everything with Docker:** `cp backend/.env.example backend/.env && docker compose up --build`

**Run tests:** `cd backend && python -m unittest discover -s tests -v` (10 tests: data integrity, calculations, routing, approval flow, CSV validation)

## Use Supabase PostgreSQL
Create a Supabase project -> Project Settings -> Database -> copy the connection string -> put it in `DATABASE_URL`. Restart the backend; tables and demo data are created automatically.

## Folder map
| Path | Owner (role) | What |
|---|---|---|
| `backend/app/orchestrator.py`, `llm.py` | Fahad | Gemini, routing, multi-agent workflow, report |
| `backend/app/main.py`, `db.py`, `seed.py`, `approvals.py`, `importer.py` | Abdurehman | API, schema, data, approvals, CSV import, security |
| `backend/app/agents.py` | Kashif | 5 specialist agents + calculations |
| `frontend/` | Huzaira | Next.js SaaS dashboard + AI Command Center |
| `docs/`, `postman/`, `backend/tests/` | Urooj | Test cases, demo script, Postman, docs |

## Security notes
Parameterised SQL only; optional `X-API-Key` (set `API_KEY`); CORS allow-list; input length limits; CSV size/row limits and all-or-nothing validation; no secrets in the repo (`.gitignore` covers `.env`).
If `NEXT_PUBLIC_API_KEY` is used it is visible in the browser — for production add real user auth (Supabase Auth).

## Deploy as a public website
See `docs/DEPLOY_AND_SEO.md`.
