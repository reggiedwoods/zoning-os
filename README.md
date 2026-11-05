# zoning-os

Cited answers from the building codes and Boston zoning. Employees ask a plain-English question about the 2021 IBC, the 2021 IRC, the Massachusetts residential Stretch and Specialized energy code (225 CMR 22) or the Boston Zoning Code. They get a short answer in which every claim cites a section and page they can open. When the codes don't address a question, the app says so instead of guessing.

> [!WARNING]
> **Local development only.** Login is simulated, so anyone can act as any user, and the API refuses to start unless `APP_ENV` is `local` or `cloudrun-local`. Answers are not legal advice. The IBC and IRC are the 2021 model codes, without the Massachusetts amendments in 780 CMR.

## Contents

- [Features](#features)
- [Tech stack](#tech-stack)
- [Getting started](#getting-started)
- [Usage](#usage)
- [Configuration](#configuration)
- [Project structure](#project-structure)
- [Testing and quality checks](#testing-and-quality-checks)
- [Architecture](#architecture)
- [API](#api)
- [Documentation](#documentation)
- [Security](#security)
- [Contributing](#contributing)
- [Project status](#project-status)
- [License](#license)

## Features

- **Ask:** a cited answer from the codes you choose. Each citation marker opens the passage with the quoted text highlighted, plus a link to the full page and, for Boston, to Municode.
- **Search:** ranked passages without generation. It works with no API key.
- **Library:** every indexed document, page by page, so you can see exactly what was ingested.
- **History:** your own past questions and their citations.
- **Ingestion (admins):** the latest run for each source, with any pages that had no text and any export rows that were skipped.
- **Grounded by design:**
  - Citations must point into the retrieved passages, and quotes must be exact.
  - Weak evidence never reaches the model.
- **Runs offline:** without an `ANTHROPIC_API_KEY`, a deterministic generator quotes the top passages, so every flow and test works with no network.
- **Cloud Run simulation:** production images, read-only containers, a mounted secret, one-off jobs and a Cloud Storage emulator, all in Docker.

## Tech stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 19, TypeScript 6, Vite 8, React Router 7, TanStack Query 5, CSS modules |
| Backend | Python 3.14, FastAPI, Pydantic 2, SQLAlchemy 2 (async), Alembic |
| Retrieval | PostgreSQL 17 with pgvector and full-text search, fastembed (`BAAI/bge-small-en-v1.5`) |
| Generation | Anthropic Claude (`claude-sonnet-5-5`) with citations, or the offline fake generator |
| Testing | pytest, Schemathesis, Vitest, React Testing Library, MSW, Playwright |
| Tooling | Docker Compose, Make, Ruff, mypy, ESLint, Prettier, SonarQube, Dependabot |

Exact versions are pinned in `api/uv.lock`, `web/package-lock.json` and `e2e/package-lock.json`.

## Getting started

### Prerequisites

- Docker 24 or later, with Compose 2.24 or later
- Python 3 on the host, only for `make sources`
- The source files in `~/Downloads`, or another folder you set as `SOURCE_PDF_DIR`:
  - `2021_International_Building_Code.pdf`
  - `2021_International_Residential_Code.pdf`
  - `225 CMR 22 MA Residential low-rise Front end amend Clean 12-8-22.pdf`
  - `BostonMARedevelopmentAuthorityEXPORT20261008.csv`

### Install and run

```bash
git clone git@github.com:reggiedwoods/zoning-os.git
cd zoning-os
make sources        # copies the four files into data/source/ and checks each sha256
make up-detached    # builds the images, migrates, seeds users, starts the stack
make ingest         # indexes all four corpora (about 40 minutes the first time)
```

| Service | URL |
| --- | --- |
| Web app | http://localhost:3100 |
| API | http://localhost:4100/api/v1 |
| API docs | http://localhost:4100/docs |
| PostgreSQL | `localhost:5434` |

The ports avoid atlas-interview-starter's 4000 and 3001, so both can run at once. Stop the stack with `make down`.

To use Claude, set `ANTHROPIC_API_KEY` in `.env` and restart with `make up-detached`. Without a key, answers come from the offline generator.

## Usage

Open http://localhost:3100 and choose a user from the switcher in the header. There are no passwords.

| User | Role |
| --- | --- |
| Alex Admin | Admin |
| Dana Employee | Employee |
| Luis Ortiz | Employee |
| Mei Chen | Employee |

Questions to try:

- "What is the minimum ceiling height for habitable rooms in a one-family dwelling?" with IRC selected. It should cite §R305.1.
- "How do I appeal a zoning refusal to the Board of Appeal?" with Boston Zoning Code selected.
- "What is the capital of France?" It should say the codes don't address this.

To run the frontend with no API, using mock data taken from the real corpora (at most 5 short passages per code), run this in `web/`:

```bash
VITE_USE_MOCKS=true npm run dev
```

## Configuration

Settings come from environment variables. `.env.example` lists the local defaults, and `make env` copies it to `.env`, which git ignores.

| Variable | Purpose |
| --- | --- |
| `APP_ENV` | `local` or `cloudrun-local`. Anything else, and the API refuses to start. |
| `WEB_ORIGIN` | The one allowed CORS origin |
| `POSTGRES_*` | Database connection |
| `GENERATOR` | `fake` or `anthropic`. Empty means `anthropic` when a key is set. |
| `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`, `ANTHROPIC_EFFORT` | Claude settings. The key can also come from the file `/run/secrets/anthropic_api_key`. |
| `MIN_VECTOR_SIMILARITY` | The evidence threshold, 0.65 by default |
| `SOURCE_STORE`, `SOURCE_BUCKET` | `local` (`data/source/`) or `gcs` |
| `SOURCE_PDF_DIR` | Where `make sources` copies from, `~/Downloads` by default |
| `API_HOST_PORT`, `WEB_HOST_PORT` | Host ports, 4100 and 3100 by default |

## Project structure

```text
api/
  app/          FastAPI app: routers, services, repositories, schemas, rag, generation, ingest
  alembic/      Database migrations
  tests/        Unit, API, contract tests and the synthetic test corpus
  openapi.json  The committed API contract
web/src/
  api/          Typed client and generated schema.d.ts
  features/     Ask, Search, Library, History, Admin
  components/   Shared UI
  mocks/        MSW handlers and fixtures.json
e2e/            Playwright specs for the four user flows
data/           sources.toml (committed); source/ holds the files (git-ignored)
deploy/cloudrun Reference Cloud Run manifests (not deployed)
docs/           Technical specification, action plan, diagrams
scripts/        Copy sources, export fixtures, make test PDFs, Sonar scan
```

## Testing and quality checks

`make test` starts the stack, runs every check and exits non-zero on any failure.

| Command | What it runs |
| --- | --- |
| `make lint` | Ruff, mypy, `alembic check`, ESLint, Prettier and `tsc` |
| `make audit` | `pip-audit` and `npm audit` |
| `make security-check` | Non-root containers, no sync I/O, live headers, nothing secret or copyrighted tracked |
| `make contract-check` | `openapi.json` and `schema.d.ts` match the app |
| `make fixtures-check` | Mock fixtures respect the excerpt limits and type-check |
| `make test-unit` | Python unit tests, at least 70% coverage |
| `make test-api` | Integration and Schemathesis contract tests, at least 70% coverage |
| `make test-web` | Frontend tests, at least 70% lines and branches |
| `make test-e2e` | Playwright against the dev stack, in its own project and database |
| `make test-e2e-cloudrun` | Playwright against the Cloud Run-style stack |
| `SONAR_TOKEN=<token> make sonar` | Local SonarQube scan at http://localhost:9000 |

There's no CI, so run `make test` and `make sonar` before opening a pull request.

## Architecture

The stack has three services: the React app (Vite in development, nginx in the Cloud Run stack), a FastAPI service and PostgreSQL with pgvector. Ingestion is the API image run as a one-off job.

An answer is built in five steps:

1. **Retrieve:** one SQL query fuses vector, keyword and exact-section results.
2. **Check evidence:** stop unless the top passage is similar enough or holds most of the question's keywords.
3. **Generate:** send the passages to Claude as citable search results.
4. **Validate:** keep only citations that quote a retrieved passage exactly.
5. **Save:** store the question and its citations in the user's history.

[![Architecture diagram](docs/diagrams/architecture.svg)](docs/diagrams/architecture.svg)

See [the data flow](docs/diagrams/data-flow.svg) and [the specification](docs/technical-specification.md#7-architecture) for the reasoning, including why there is no RAG framework.

### Cloud Run simulation

```bash
make cloudrun-up        # http://localhost:8081 (web), http://localhost:8080 (API)
make cloudrun-ingest    # reads the sources from the Cloud Storage emulator
make cloudrun-down
```

These are the runtime images: they listen on `$PORT`, run read-only and non-root with CPU and memory limits, take a mounted secret, and run migrations and ingestion as one-off jobs. `deploy/cloudrun/` maps each one to a Cloud Run service or job.

## API

Interactive docs are at http://localhost:4100/docs, and the contract is `api/openapi.json`. Identity is the `X-User-Id` header. Errors use one shape: `{"error": {"code", "message", "request_id"}}`.

## Documentation

- [Technical specification](docs/technical-specification.md): requirements, architecture, measured performance, and future milestones (LangGraph, LangChain, web search)
- [Agent action plan](docs/agent-action-plan.md): the reviewed design and its decisions
- [Codebase rules](codebase_rules.md): project rules and the shared Python, TypeScript and Sonar rules
- [Security](SECURITY.md): the OWASP mapping and deliberate deviations

## Security

See [SECURITY.md](SECURITY.md). In short:

- Login is simulated.
- Indexing runs locally.
- With a key, each question and up to 8 retrieved passages go to Anthropic.
- Source files are never committed.

## Contributing

Read [codebase_rules.md](codebase_rules.md) first. Work on a branch, keep `make test` passing, and add a test for every new rule or fixed bug.

## Project status

The MVP is complete for local use. Known limits:

- The Boston export covers Articles 1 to 39 only, and 6 rows were truncated by the export.
- 225 CMR 22 is the amendments only, without the base IECC.
- The 780 CMR Massachusetts amendments aren't included.
- First-time ingestion takes about 40 minutes.
- The Sonar gate hasn't been measured yet.

## License

Private. All rights reserved. The code texts belong to their publishers: the ICC, the Commonwealth of Massachusetts and the City of Boston.
