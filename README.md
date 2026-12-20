# ACME Salary Management

A full-stack (FastAPI + React) system for managing pay across a fictional
10,000-employee, multi-country company. Salary history is append-only, with
future-dated changes that only become "current" once their date arrives, and
every record stores its FX rate and USD snapshot so historical figures never
drift with exchange rates. Three roles (admin, HR manager, read-only
executive viewer) gate access, and an 8-view analytics dashboard suppresses
pay averages for groups too small to stay anonymous. A natural-language "ask
a question" box maps plain English onto those same 8 analytics functions via
OpenRouter, guarded by a hardcoded free-tier model allowlist and a fixed
function set, with no SQL and no write path. The database auto-seeds 10,000
correlated employees on first start, and the code is covered by 190+ backend
pytest tests plus a Vitest frontend suite.

See [`docs/requirements.md`](docs/requirements.md) for full scope and
reasoning, and [`docs/design-notes.md`](docs/design-notes.md) for trade-off
decisions made along the way.

## Screenshots

![Analytics dashboard](docs/screenshots/dashboard.png)
![Employee list](docs/screenshots/employees.png)
![Natural-language query](docs/screenshots/nl-query.png)

Demo video: `<link>`

## How this was built

I built this project with AI assistance (Claude Code), directing it phase
by phase rather than generating it in one go:

- [`CLAUDE.md`](CLAUDE.md) holds the standing instructions I gave the AI:
  the locked stack, data-model rules, testing priorities and commit
  discipline.
- [`docs/ai-log.md`](docs/ai-log.md) records, for every phase, what I asked
  for, what was produced, what I accepted as-is and what I corrected and
  why.
- [`docs/design-notes.md`](docs/design-notes.md) captures the trade-offs
  and design decisions as they were made.

## Stack

- **Backend**: Python, FastAPI, SQLite, SQLModel
- **Frontend**: React + Vite + TypeScript, MUI (analytics dashboard)
- **Auth**: JWT-based, custom
- **Containerization**: Docker Compose

## Running with Docker Compose

1. Copy the env file and fill in values as needed (defaults work out of the
   box for local development):

   ```
   cp .env.example .env
   ```

2. Start both services:

   ```
   docker compose up --build
   ```

   `--build` matters here, not just on the first run: `node_modules` and the
   Python venv are baked into each image at build time, not volume-mounted
   (mounting them risks host/container native-binary mismatches), so a
   dependency change (new npm/pip package) needs a rebuild to actually take
   effect — a plain `docker compose up` will silently keep using the old
   image and error on the missing package.

3. Open the app:

   - Frontend: http://localhost:5173
   - Backend health check: http://localhost:8000/health

The frontend landing page calls the backend's `/health` endpoint on load and
displays the result, to confirm the two services are wired together.

**No manual seed step is needed.** On first startup against an empty
database, the backend automatically seeds 10,000 correlated employees,
salary history, and the 3 demo users below — so `docker compose up` alone
gives you a fully populated dashboard. On later restarts it detects the
existing data and skips, so nothing is duplicated or reset. See
[Seed script](#seed-script) below only if you want to force a re-seed.

The SQLite database file is written to a named Docker volume (`db-data`)
mounted at `/data` in the backend container, so it persists across
`docker compose down` / `up` cycles. Use `docker compose down -v` to reset it.

> **Upgrading an existing volume:** schema-index changes (e.g. the analytics
> composite index) are only applied when the tables are created. If you have
> a `db-data` volume from an earlier build, run `docker compose down -v`
> once so it's recreated (the database re-seeds automatically on next start).

## Running locally without Docker

**Backend**

```
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

**Frontend**

```
cd frontend
npm install
npm run dev
```

## Environment variables

See [`.env.example`](.env.example) for the full list. Key ones:

| Variable | Purpose |
|---|---|
| `ENVIRONMENT` | `development` (default). Any other value makes the backend refuse to start unless `JWT_SECRET` is set to a real secret, not empty or a placeholder. |
| `DATABASE_PATH` | Path to the SQLite database file |
| `JWT_SECRET` | Secret used to sign auth tokens. The built-in default is for local development only. |
| `OPENROUTER_API_KEY` | Required only for the stretch NL-query feature (see below). Leave blank and the feature is simply disabled — the rest of the app is unaffected. |
| `CORS_ORIGINS` | Comma-separated list of allowed frontend origins |
| `VITE_API_URL` | Backend URL the frontend calls |

`.env` is gitignored — never commit real secrets.

Under Docker Compose the backend reads these from the repo-root `.env`
(Compose passes them through). Running the backend **locally** from
`backend/`, pydantic-settings looks for `backend/.env` — so for the NL-query
feature outside Docker, either put `OPENROUTER_API_KEY` in `backend/.env` or
`export` it in the shell before starting uvicorn.

## Natural-language analytics query (stretch feature)

`POST /analytics/ask` with `{"question": "average salary by country"}`. An
LLM (via OpenRouter) maps the plain-English question to **one of the 8
predefined analytics functions plus typed parameters** — it never writes
SQL, never touches the database, and has no write path: a request like
"give everyone a raise" comes back as a polite "I can only answer questions
about salary data". The backend then runs the real, already-tested
analytics function and returns its output. Same access rule as the rest of
`/analytics` (any authenticated role).

Guardrails:

- **Model allowlist.** `backend/app/openrouter.py` hardcodes a small
  frozenset of permitted free-tier model IDs. Any model not on the list is
  rejected in code — there is no env var or request field that can widen
  it. (OpenRouter's free tier shares an upstream pool and rate-limits
  intermittently; the caller retries once, then returns HTTP 503.)
- **Fixed function set.** If the model's reply doesn't name one of the 8
  functions, the user gets the fixed refusal above — the model never
  answers freeform.
- **No key → disabled, not broken.** With `OPENROUTER_API_KEY` unset the
  endpoint returns 503 and the dashboard's "Ask a question" box shows an
  unavailable message; nothing else is affected.

## Seed script

The database is seeded **automatically on first startup** (see above), so
you normally never need to run this by hand. It's kept as a standalone
script for forcing a deliberate re-seed during development — it clears and
repopulates Employee/SalaryRecord/User each time (same result every run,
since the random seed is fixed).

```
cd backend
source .venv/bin/activate
python -m app.seed
```

In Docker Compose: `docker compose exec backend python -m app.seed`.

Populates 10,000 correlated employees, realistic salary history for
~15–20% of them, and the 3 demo users below.

## Tests

Backend (pytest — the bulk of the suite; current-salary resolution, currency
math, the 8 aggregations + suppression, RBAC, the NL-query mapping):

```
cd backend
source .venv/bin/activate
pytest
```

Frontend (Vitest — the NL-query box: submit / ok / out-of-scope / error
states and result-table formatting, plus the confirm dialog, bulk-raise and
Users pages):

```
cd frontend
npm test
```

## Demo login credentials

`POST /auth/login` with `{"email": ..., "password": ...}`, all sharing the
same password:

| Role | Email | Password |
|---|---|---|
| admin | `admin@acme-corp.example` | `Password123!@#` |
| hr_manager | `hr.manager@acme-corp.example` | `Password123!@#` |
| executive_viewer | `exec.viewer@acme-corp.example` | `Password123!@#` |

`admin` and `hr_manager` have full read/write on employee & salary data;
`executive_viewer` can only reach the `/analytics/*` endpoints (read-only,
aggregate data — individual employee records are blocked). **`admin`
additionally has the Users page** (`/users`, `/users/*` API) for creating
accounts and setting roles — `hr_manager` gets 403 there.

## License

Released under the [MIT License](LICENSE).
