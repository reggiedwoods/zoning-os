# zoning-os technical specification

| | |
| --- | --- |
| **Branch ID** | a1c4e7 (`claude/code-rag-mvp-a1c4e7`) |
| **Written** | 2026-11-05, during implementation run `impl-a1c4e7-20261104T235443EST` |
| **Plan** | [`docs/agent-action-plan.md`](agent-action-plan.md) |

## Contents

1. [Core objective](#1-core-objective)
2. [Scope](#2-scope)
3. [Product requirements](#3-product-requirements)
4. [Business logic requirements](#4-business-logic-requirements)
5. [Functional requirements](#5-functional-requirements)
6. [Non-functional requirements](#6-non-functional-requirements)
7. [Architecture](#7-architecture)
8. [Interfaces and data](#8-interfaces-and-data)
9. [Technical stack](#9-technical-stack)
10. [Test framework and coverage](#10-test-framework-and-coverage)
11. [Performance standards](#11-performance-standards)
12. [External APIs](#12-external-apis)
13. [Upstream and downstream relationships](#13-upstream-and-downstream-relationships)
14. [Known bugs and technical debt](#14-known-bugs-and-technical-debt)
15. [Documentation gaps](#15-documentation-gaps)
16. [Running the application](#16-running-the-application)
17. [Recommended next steps](#17-recommended-next-steps)
18. [Production readiness checklist](#18-production-readiness-checklist)

## 1. Core objective

Employees ask plain-English questions about the 2021 International Building Code (IBC), the 2021 International Residential Code (IRC), the Massachusetts residential Stretch and Specialized energy code amendments in 225 CMR 22, and Boston zoning. They get a short answer in which every claim cites a section and page, and they can open the cited text to check it. When the codes don't address a question, the app says so instead of guessing.

## 2. Scope

**In scope:** four corpora, ingestion, hybrid retrieval, cited answers with an offline fallback generator, and the Ask, Search, Library, History and admin Ingestion screens. Also simulated login, a mock mode, a development stack, a Cloud Run simulation, and every test tier.

**Out of scope:** real authentication, OCR, the 780 CMR Massachusetts amendments, the base 2021 IECC, streaming answers, multi-turn chat, uploads, answer feedback, CI, Terraform and real GCP deployment. LangGraph, LangChain and in-app web search are future milestones (section 17), not built.

## 3. Product requirements

| Role | Can do |
| --- | --- |
| No identity | `GET /health`, `GET /users` |
| `employee` | Ask, Search, Library, their own History |
| `admin` | Everything an employee can do, plus Ingestion |

| Flow | Steps | Test |
| --- | --- | --- |
| UF-1 Ask and verify | Choose IRC, ask the ceiling-height question, open citation [1], open the full page | `e2e/tests/ask-and-verify.spec.ts` |
| UF-2 Insufficient evidence | An off-topic question shows "The selected codes don't address this" | `e2e/tests/insufficient-evidence.spec.ts` |
| UF-3 Browse the data | Library, Boston zoning, page through it. Then Search lands on an IBC page. | `e2e/tests/browse-library.spec.ts` |
| UF-4 Admin health check | Admins see one ingestion run per document. Employees get no link, and 403 from the API. | `e2e/tests/admin-ingestion.spec.ts` |

## 4. Business logic requirements

| ID | Rule | Home in the code |
| --- | --- | --- |
| BR-1 | Cite only passages retrieved for the request. If no valid citation remains, return `insufficient_evidence`. | `api/app/rag/citations.py` `validate_citations` |
| BR-2 | `corpora` defaults to all and deduplicates. An unknown id returns 422 `unknown_corpus`. | `api/app/schemas/common.py`, `api/app/errors.py` |
| BR-3 | A citation's quote is a substring of its passage, and every citation carries its corpus, section and pages. | `validate_citations`, `api/app/services/presenters.py` |
| BR-4 | Every answered response carries `ANSWER_NOTICE`. | `api/app/services/answers.py` |
| BR-5 | Ingestion is idempotent by sha256, and a replacement is one transaction under an advisory lock. | `api/app/services/ingestion.py` |
| BR-6 | Questions are 3 to 1000 characters after control characters are removed. `limit` is 1 to 20, and request bodies use `extra="forbid"`. | `api/app/schemas/search.py` |
| BR-7 | 10 answers and 60 searches a minute per user, a 16 KB body cap, 100 items per page. | `api/app/rate_limit.py`, `api/app/middleware.py` |
| BR-8 | Passage text reaches the model only in `search_result` blocks. | `api/app/rag/prompt.py` |
| BR-9 | History is scoped to its owner, and another user's question returns 404. | `api/app/repositories/questions.py` |
| BR-10 | Admin routes return 401 without an identity and 403 for employees. | `api/app/deps.py` `AdminDep` |
| Evidence gate | The generator runs only if the top passage has cosine similarity of at least 0.65, or contains at least 60% of the question's keywords. | `api/app/services/retrieval.py` |

The evidence gate replaced the plan's RRF-score threshold. Reciprocal Rank Fusion scores depend only on rank, and the vector list always has a first place, so RRF can't tell an off-topic question from a relevant one. Measured on the real corpus with bge-small, on-topic questions scored 0.74 to 0.84 against their top passage, and off-topic ones ("capital of France", "World Series", "sourdough") scored 0.51 to 0.59. The keyword rule exists because "capital" matched "capitalized" in the Boston code: one shared word isn't evidence.

## 5. Functional requirements

- **Ingestion** (`python -m app.ingest`):
  - Reads `data/sources.toml` and skips files whose sha256 is already stored.
  - Extracts PDFs page by page with pypdfium2, and loads the Municode CSV row by row.
  - Removes repeated running headers and footers, splits at section headings into passages of about 350 tokens with 50 tokens of overlap, embeds them, and stores them.
  - `--force` re-ingests unchanged files after chunker changes.
- **Section headings:** IBC `1004.5` and appendix `G101.1`. IRC `R305.1` plus the `N`, `M`, `P`, `G`, `E` and `A?` appendix prefixes. 225 CMR `R402.1`. Boston rows carry their own section from the CSV title (`6-2`, `EA-1` for the enabling act, `Art. 39`).
- **Retrieval:** one SQL statement over three ranked lists (the vector top 40, a keyword top 40 using OR'd `plainto_tsquery` terms, and an exact section match), fused with RRF (k = 60).
- **Generation:** `claude-sonnet-5-5` via `client.beta.messages.stream` with server-side fallbacks, a cached system prompt and `search_result` blocks split into sentences, so that `cited_text` is an exact passage substring. `FakeGenerator` is deterministic and offline.
- **UI:**
  - Citation markers open a side panel with the quote highlighted, a link to the full page, and a Municode link for Boston citations.
  - Every query has loading, empty and error states, and the error state shows the request id.

## 6. Non-functional requirements

- **Security:** the OWASP Top 10:2025 baseline, mapped to tests in `SECURITY.md`.
- **Privacy:** indexing runs locally. Only the question and up to 8 passages are sent to Anthropic, and only when a key is configured.
- **Portability:** everything runs in Docker. The host needs only Docker and Python 3 (for `make sources`).
- **Accessibility:** controls have labels, landmarks are named, focus is visible, and tests find elements by role.

## 7. Architecture

[Architecture diagram](diagrams/architecture.svg) · [Data flow](diagrams/data-flow.svg)

```text
data/source/ (PDFs, CSV) ──► ingest job ──► pages ──► chunker ──► fastembed ──► Postgres + pgvector
Browser ──► web (Vite or nginx) ──/api──► FastAPI ──► RetrievalService (one SQL, RRF) ──┘
                                              └──► evidence gate ──► Generator ──► validate_citations ──► questions
```

| Layer | Contents |
| --- | --- |
| `api/app/routers/` | HTTP only |
| `api/app/services/` | Rules: retrieval, answers, catalog, questions, ingestion |
| `api/app/repositories/` | Queries, scoped by owner where needed |
| `api/app/rag/` | Chunker, embedder, fusion, prompt, citations |
| `api/app/generation/` | `Generator` protocol, `AnthropicGenerator`, `FakeGenerator` |
| `web/src/features/` | Ask, Search, Library, History, Admin |

**RAG framework decision.** There is no orchestration framework. Postgres does vector search, keyword search and fusion in one round trip, and maps directly to Cloud SQL with pgvector. Exact identifiers such as `R305.1` are found by keyword and exact-section lists that embeddings alone would miss. Keep It Simple prefers three small functions over a framework's dependency tree, and the Anthropic citations API gives grounded quotes that BR-1 can check. LangChain and LlamaIndex were considered and rejected for the MVP. LangGraph is the planned route for multi-agent work (section 17).

## 8. Interfaces and data

**REST API** (`/api/v1`, contract in `api/openapi.json`):

| Method and path | Purpose |
| --- | --- |
| `GET /health`, `GET /users`, `GET /me` | Liveness, the switcher, the current user |
| `GET /corpora`, `GET /documents`, `GET /documents/{id}/pages/{n}`, `GET /passages/{id}` | Library |
| `POST /search`, `POST /answers` | Retrieval, and cited answers |
| `GET /questions`, `GET /questions/{id}` | The caller's history |
| `GET /admin/ingestion-runs` | The latest run for each source |

**Errors:** `{"error": {"code", "message", "request_id", "details?"}}`. The codes are `unauthorized`, `forbidden`, `not_found`, `payload_too_large`, `unsupported_media_type`, `validation_error`, `unknown_corpus`, `rate_limited`, `generation_failed`, `generation_unavailable`, `generation_rate_limited` and `internal_error`.

**Data model** (`api/alembic/versions/0001_initial.py`):

| Table | Holds |
| --- | --- |
| `users` | Seeded users and their role |
| `documents` | One per source file, unique by sha256 and source key |
| `pages` | Extracted text per page, with a label and Municode link for CSV rows |
| `passages` | `vector(384)` with an HNSW index, plus a generated `tsvector` with a GIN index |
| `ingestion_runs` | `empty_pages` and `skipped_nodes`. Runs are kept when a document is replaced (`ON DELETE SET NULL`). |
| `questions` | Each user's questions, with citations as JSONB |

**Configuration:** `.env.example` lists every variable. `GENERATOR` is `fake` or `anthropic`, and with no key it resolves to `fake`. `MIN_VECTOR_SIMILARITY` defaults to 0.65. `SOURCE_STORE` is `local` or `gcs`.

## 9. Technical stack

| Layer | Choice |
| --- | --- |
| Backend | Python 3.14, FastAPI 0.162, Pydantic 2, SQLAlchemy 2.1 (async), Alembic, uv |
| Retrieval | PostgreSQL 17 with pgvector, fastembed 0.9 (`BAAI/bge-small-en-v1.5`) |
| PDF and CSV | pypdfium2 5, and the stdlib `csv` and `tomllib` |
| Generation | anthropic 1.17 (`claude-sonnet-5-5`) |
| Frontend | React 19, TypeScript 6, Vite 8, React Router 7, TanStack Query 5, CSS modules |
| Contracts | FastAPI OpenAPI, openapi-typescript 7 (in `web/tools/openapi`, with TypeScript 5), Schemathesis 4 |
| Tooling | Ruff, mypy strict, ESLint 9 (type-checked), Prettier, Vitest, Playwright, SonarQube, Dependabot |

The project uses Python 3.14 rather than atlas-interview-starter's 3.15, because onnxruntime, which fastembed needs, has no Python 3.15 wheels.

## 10. Test framework and coverage

Results from 2026-11-05:

| Tier | Command | Tests | Coverage | Gate |
| --- | --- | --- | --- | --- |
| Backend unit | `make test-unit` | 69 passed | 77% (lines and branches) | 70% |
| Integration and contract | `make test-api` | 68 passed (56 API, 12 contract operations) | 91% | 70% |
| Frontend | `make test-web` | 35 passed | 98% lines, 86% branches | 70% |
| End to end, dev stack | `make test-e2e` | 4 of 4 flows | Not applicable | 100% of flows |
| End to end, Cloud Run stack | `make test-e2e-cloudrun` | 4 of 4 flows | Not applicable | 100% of flows |

**Mutation check.** In a scratch copy, each guard was removed and the named test was run:

| Guard | Mutation | Result |
| --- | --- | --- |
| BR-1 | `_is_valid` accepts an out-of-range passage index | Killed by `test_answer_drops_citation_outside_retrieved_set` |
| BR-5 | `store` never skips a known sha256 | Killed by `test_reingest_same_sha_is_noop` |
| BR-9 | `get_for_user` drops the owner filter | Killed by `test_other_users_question_returns_404` |
| BR-10 | The admin router uses `CurrentUserDep` | Killed by `test_admin_route_forbidden_for_employee`, while `test_admin_sees_one_run_per_document` still passed |

**What the tests don't cover:**

- The live Anthropic API. `AnthropicGenerator` is tested against a fake client built from the SDK's documented response shapes, and no API key was available during the build.
- Answer quality on the real corpus beyond spot checks.
- OCR, which isn't built.

## 11. Performance standards

Measured on 2026-11-05 on a 10-core Mac running Docker Desktop (8 GB):

| Measure | Target | Result |
| --- | --- | --- |
| `POST /search` p95, 50 sequential requests, real corpus | Under 300 ms | 262 ms (median 104 ms). One outlier of 7.3 s, probably a cold index. |
| `POST /answers` excluding model time (fake generator), 20 requests | Under 400 ms added | p95 138 ms (median about 90 ms) |
| Ingest all four corpora, CPU only | Under 30 minutes (a goal) | **Missed: 40 minutes** (IBC 1,017 s, IRC 1,261 s, Boston 97 s, 225 CMR 9 s). Embedding about 11,500 passages dominates. |
| Re-ingest unchanged files | Not set | 10.7 s for all four (hash check only) |
| Runtime images | Not set | API 504 MB, web 54 MB |

fastembed's data-parallel mode (`parallel=0`) hung inside the container, so embedding stays single-process.

## 12. External APIs

- **Anthropic Messages API:**
  - Model `claude-sonnet-5-5`, effort `medium`, beta `server-side-fallback-2026-07-01` with `fallbacks="default"`.
  - Citations come back as `search_result_location`, with `search_result_index` and `cited_text`. These names were read from the installed SDK 1.17.0.
  - Errors map most-specific first: rate limit 503 with `Retry-After`, connection or timeout 503, other status codes 502, and a refusal maps to `unavailable`.
- **Municode:**
  - Not called. The Boston text comes from the owner's CSV export of 2026-10-08, and each Boston citation links to its Municode node URL.
  - `robots.txt` allows general agents but sets `ai-train=no, use=reference`.
  - CivicPlus Terms of Use §8 restrict automated access and the use of exports for retrieval augmentation without written consent. The owner accepted using the export for now (plan DEC-16).
  - The Municode pages also need JavaScript, so the planned fetcher was dropped.

## 13. Upstream and downstream relationships

- **Upstream:** the ICC PDFs and the 225 CMR 22 PDF from the owner's Downloads folder, the Municode export, and the Anthropic API.
- **Downstream:** none. Nothing consumes this API apart from its own web app.
- **Pattern source:** atlas-interview-starter, whose rules and layout were copied. Nothing in zoning-os depends on it at runtime.

## 14. Known bugs and technical debt

| Item | Effect |
| --- | --- |
| The Boston export covers Articles 1 to 39 only (no 10, 35 or 40 onward), and 6 rows were truncated by the export: SUPPLEMENT HISTORY TABLE, Section 2-1 (definitions), TABLE A, OTHER INSTITUTIONAL USES, ACCESSORY USES and TABLE B | Questions about neighborhood districts, Article 80 or the use tables return `insufficient_evidence`. The admin screen lists the skipped rows. |
| 225 CMR 22 holds the front-end amendments only, and the base 2021 IECC isn't loaded | Energy questions may need the IECC text |
| Some ICC tables extract as flat text | Answers that depend on tables are weaker |
| Chapter-title running headers vary by chapter and are kept | They add a little noise to some passages |
| Ingestion takes 40 minutes on CPU | Plan for it on first setup |
| `npm audit` reports 7 moderate advisories in typescript-eslint's tree (dev only) | None blocks `make audit` |
| No CI | Gates run only through `make` |

## 15. Documentation gaps

- No user guide beyond the README's Usage section.
- No runbook for a real GCP deployment. The `deploy/cloudrun/` manifests are reference only.

## 16. Running the application

See [README.md](../README.md#getting-started). In short:

```bash
make sources         # copies the PDFs and the CSV from ~/Downloads, checking sha256
make up-detached     # http://localhost:3100 (web) and http://localhost:4100 (API)
make ingest          # about 40 minutes the first time
make test            # every gate
```

## 17. Recommended next steps

1. Load the full Boston Zoning Code (Articles 40 onward and the truncated rows) from a source the City or CivicPlus permits for this use.
2. Add the 2021 IECC and 780 CMR, so that Massachusetts amendments can be cited beside the model code.
3. Add OCR for any future scanned sources.
4. Run `make sonar` with a token, and add CI that runs `make test`.
5. Replace simulated login with the organization's identity provider in `get_current_user`.

### Future milestones (not built)

These are recorded at the owner's request. None of them is implemented, and adding LangChain or LangGraph to the MVP is out of scope.

| ID | Milestone | Where it plugs in | What it must keep |
| --- | --- | --- | --- |
| FM-1 | A LangGraph state graph that orchestrates answering: retrieve, check evidence, generate, verify. `RetrievalService.search` and the `Generator` protocol become graph nodes. | `api/app/services/answers.py`, behind the same `AnswerService.answer` signature | BR-1 to BR-10, and the error envelope |
| FM-2 | A router agent that picks the corpora for a question before retrieval | Before `RetrievalService.search` | User-chosen corpora always win (BR-2) |
| FM-3 | A citation-verifier agent that re-reads each cited passage and drops weak citations | After `validate_citations` | It may only remove citations, never add them (BR-1) |
| FM-4 | Multi-turn chat with conversation memory, using LangChain or LangGraph memory | A new `conversations` table and route | History stays owner-scoped (BR-9) |
| FM-5 | Web search inside the app, using the Anthropic server-side web search tool limited by `allowed_domains` to official sources such as `mass.gov` and `boston.gov` | `api/app/rag/prompt.py` (an optional tool) and a separate result list in the UI | Web results are labelled apart from the indexed codes and never count as code citations. Sites whose terms forbid this use, such as Municode, are excluded. |

Each milestone needs its own prompt, plan and tests, including a rerun of the mutation checks in section 10.

## 18. Production readiness checklist

| Item | Status |
| --- | --- |
| Real authentication | Not done. Login is simulated, and the startup guard blocks other environments. |
| Sonar quality gate | Not measured yet (needs a token) |
| CI running `make test` | Not done |
| Secrets in Secret Manager | Simulated with compose `secrets:`, and wired in `deploy/cloudrun/api.service.yaml` |
| Cloud SQL with pgvector | Simulated. The migration enables the extension itself. |
| Images non-root, read-only, pinned by digest | Done, and checked with `docker inspect` on the Cloud Run stack |
| Content licences | ICC excerpts in fixtures approved. Municode export use accepted for now (DEC-16). |
| Backups and monitoring | Not done |
