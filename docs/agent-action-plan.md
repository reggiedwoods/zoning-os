# zoning-os: Agent Action Plan for the building code and Boston zoning Q&A (RAG) MVP

| | |
| --- | --- |
| **Status** | Implemented by run `impl-a1c4e7-20261104T235443EST`. The Sonar gate is still to be measured (it needs a token). Departures from the plan are recorded as DEC-19 to DEC-26. |
| **Target repo and commit** | `reggiedwoods/zoning-os`, `main` at `90ef901ffac4b7b898994b51898e81c1d7055636` ("Initial commit", which holds only `.gitignore`). There were no uncommitted changes. |
| **Designated branch** | `claude/code-rag-mvp-a1c4e7`, created from `main` and pushed to `origin` before any plan or code was written. All commits for this work go here, and the pull request into `main` opens only once the code is complete and tested. |
| **Branch ID** | a1c4e7 |
| **Run ID** | aap-a1c4e7-20261104T220831EST |
| **Prepared** | 2026-11-04T22:08:31-05:00 EST |
| **Revised** | 2026-11-04T22:31:47-05:00 EST, applying the user's review: unit gates at 70%, pgvector confirmed, ICC excerpts approved, LangGraph, LangChain and in-app web search as future milestones in the spec, Boston zoning from the Municode CSV export, the Medford PDF excluded, and the IRC text layer checked. Revised again at 2026-11-04T22:37:41-05:00 EST: the user accepted the CSV for now despite the Municode terms (DEC-16). Revised at 2026-11-04T22:42:28-05:00 EST: Postgres 17 confirmed (DEC-17), and the Boston CSV used as it is (DEC-18) |

## Contents

<!-- toc -->
- [1. Intent Clarification](#1-intent-clarification)
- [2. Source Analysis](#2-source-analysis)
  - [Sources](#sources)
  - [Current state](#current-state)
  - [Constraints](#constraints)
- [3. Target Design](#3-target-design)
  - [Target state](#target-state)
  - [Technical approach](#technical-approach)
  - [Interfaces and data](#interfaces-and-data)
- [4. Transformation Mapping](#4-transformation-mapping)
  - [Changes to existing logic](#changes-to-existing-logic)
  - [Net-new business logic](#net-new-business-logic)
  - [How it connects to existing logic](#how-it-connects-to-existing-logic)
  - [Edge cases and error handling](#edge-cases-and-error-handling)
  - [Feature flags](#feature-flags)
  - [Refactor rules](#refactor-rules)
  - [Backward compatibility](#backward-compatibility)
  - [Files to modify](#files-to-modify)
  - [Files to create](#files-to-create)
  - [Files to delete](#files-to-delete)
- [5. Dependency Inventory](#5-dependency-inventory)
- [6. Scope Boundaries](#6-scope-boundaries)
  - [Differences from the prompt](#differences-from-the-prompt)
  - [Preservation requirements](#preservation-requirements)
- [7. Special Instructions](#7-special-instructions)
- [8. Rules Verification](#8-rules-verification)
  - [Custom rules](#custom-rules)
  - [Rules inferred from the codebase](#rules-inferred-from-the-codebase)
  - [General rules that apply](#general-rules-that-apply)
  - [Known gaps that affect this work](#known-gaps-that-affect-this-work)
  - [Ruff](#ruff)
  - [Sonar quality gate](#sonar-quality-gate)
- [9. Security](#9-security)
- [10. Test Coverage](#10-test-coverage)
- [11. Implementation Sequence](#11-implementation-sequence)
- [12. Decisions and Open Questions](#12-decisions-and-open-questions)
  - [Decisions](#decisions)
  - [Open questions](#open-questions)
- [13. Risks](#13-risks)
- [14. Acceptance Criteria](#14-acceptance-criteria)
<!-- /toc -->

## 1. Intent Clarification

- **What and why:** Build a greenfield monorepo (`api/`, `web/`, `e2e/`) for a retrieval-augmented Q&A app. Employees ask plain-English questions about the 2021 IBC, the 2021 IRC, the 225 CMR 22 residential energy amendments and Boston zoning, and get short answers in which every claim cites a section and page they can open. Today the team searches about 2,000 PDF pages by hand. The main risk is a confident answer that isn't supported by the source text, so every citation is validated against the retrieved passages (BR-1), and weak retrieval returns `insufficient_evidence` instead of an answer.
- **Expected outcome:** on a clean clone with only Docker, `make up`, `make sources` and `make ingest` give a working app at http://localhost:3001. A user picks an identity in the header switcher, asks a question, gets a cited answer, and opens the cited page text. `make cloudrun-up` runs the same app as Cloud Run-style containers, and `make test` and `make sonar` both exit 0.
- **Interpretation of the prompt:**
  - "70% higher-level integration, attest, and API contracts" in the user's request is read as one gate of at least 70% lines over the integration (API) and contract tiers combined, as the prompt's testing table sets it.
  - The prompt says to copy the Atlas `codebase_rules.md` general sections "as it is". The plan copies them unchanged and writes zoning-os project rules between the same markers. It doesn't copy Atlas's app-specific project rules, which describe enrollment and waitlists.
  - Boston zoning: the user replaced the prompt's fetcher with the CSV export `BostonMARedevelopmentAuthorityEXPORT20261008.csv` (SI-44). Nothing is fetched over the network. The Municode link the user gave (SI-46) appears only as each row's citation URL.
  - The prompt's 75% unit gates are lowered to 70% at the user's request (SI-40).

## 2. Source Analysis

### Sources

| Input | Location | Version or date | Notes |
| --- | --- | --- | --- |
| Structured prompt | `/Users/reggiewoods/r/zoning-os/.agentic-pdlc/code-rag-mvp-prompt-a1c4e7-20261104T215452EST.md` | Run `prompt-a1c4e7-20261104T215452EST`, 2026-11-04T21:54:52-05:00 EST | `.agentic-pdlc/` is gitignored, so reviewers won't see the prompt in the repo. Section 7 quotes every directive from it. |
| Technical specification | None in zoning-os | Not applicable | The repo has no code yet. Creating `docs/technical-specification.md` is part of this work (SI-30). |
| Source code | `/Users/reggiewoods/r/zoning-os`, branch `main` | `90ef901` | Only `.gitignore` (a standard GitHub Python template, 4,664 bytes). No application code. |
| Remote repo | `git@github.com:reggiedwoods/zoning-os.git` | Default branch `main`, checked with `gh repo view` | `gh pr list` and `gh issue list` returned no open PRs or issues. |
| Knowledge graph | None | Not applicable | There's no code to graph. Pattern evidence comes from the Atlas starter's files, listed below. |
| Rules | `/Users/reggiewoods/r/atlas-interview-starter/codebase_rules.md`, plus its `SECURITY.md`, `api/pyproject.toml`, `web/eslint.config.js`, `web/tsconfig.json`, `web/vite.config.ts`, `sonar-project.properties` and `Makefile` | Atlas commit `19a52ef`; rules generated 2026-11-04 | zoning-os has no `codebase_rules.md`, `CLAUDE.md`, `CONTRIBUTING.md` or `SECURITY.md`. The user asked for Atlas's rules for Python, Sonar and TypeScript. They match the codebase-rules baseline in `~/.claude/skills/codebase-rules/references/rules/` (`core.md` and the stack modules), and this plan uses them as the rule source. |
| Template check | The AAP review documentation page, read in Chrome on 2026-11-04 | Live page | Its eight sections match the bundled template's sections 1 to 8 in name and order, so the bundled template was used unchanged. |
| Source PDFs | `~/Downloads` | Checked 2026-11-04 | Page counts and sha256 values were measured on the host. The text layer was checked with `pypdfium2` 4.30.0 on every page: the IRC has 1,109 pages with 4,143,401 characters and 1 page under 20 characters (the cover), and the IBC has 833 pages with 3,799,063 characters and 1 such page (the cover). IRC §R305.1 "Minimum height" is on PDF page 100. Both 225 CMR 22 (21 pages) and the BOA rules PDF (11 pages) have text on every page. |
| Boston zoning export | `~/Downloads/BostonMARedevelopmentAuthorityEXPORT20261008.csv` | sha256 `0d02f562eb0e6147582b39d6bc91614eb5126c093cd77b2a2b87f7f112c9a47f`, 688,956 bytes | Columns `Url, NodeId, Title, Subtitle, Content`, UTF-8 with BOM, 367 rows, 623,637 content characters. It covers Articles 1 to 39 only, without 10 or 35. Of the rows, 38 are empty and 6 read "Content is too large for cell.": SUPPLEMENT HISTORY TABLE, Section 2-1, TABLE A, OTHER INSTITUTIONAL USES, ACCESSORY USES and TABLE B. A `.xlsx` with the same name is in Downloads and isn't used. |
| Municode terms | `library.municode.com/robots.txt` and the CivicPlus Terms of Use, read in Chrome on 2026-11-04 | TOU last revised 2026-03-20 | robots.txt sets `Content-Signal: search=yes,ai-train=no,use=reference` for all agents. TOU §8 restricts using Authority Data obtained from the site "whether obtained from the Site, any Solution, any API, any export" for retrieval augmentation without written consent. The user accepted using the export for now (DEC-16). |

### Current state

zoning-os has no application behaviour to trace. What exists:

- `.gitignore` at the repo root ignores `downloads/`, `lib/`, `build/`, `dist/` and the usual Python and tooling caches. `lib/` matters, because `web/src/lib/` would be ignored if one were created (C-3).
- The patterns to copy come from Atlas:
  - **Identity seam:** `get_current_user` reads `X-User-Id` and raises `UnauthorizedError` when the user is missing or unknown (`atlas-interview-starter/api/app/deps.py:42-46`). The role dependency factory is `_role_dependency` (`deps.py:65-70`), with the aliases `AdminDep` and `ParentDep` (`deps.py:73-74`).
  - **Settings:** `Settings(BaseSettings)` uses `SecretStr` for the database password and an `is_local` property (`api/app/config.py:8-26`), with `@lru_cache get_settings`.
  - **Tooling:** the Makefile pattern is `COMPOSE := docker compose -f docker-compose.python.yml` and `API := $(COMPOSE) exec -T api` (`Makefile:1-3`), with tier gates in `test-unit` (`--cov-fail-under=80`) and `test-api` (`--cov-fail-under=70`). The Ruff set lives in `api/pyproject.toml` `[tool.ruff.lint]`, and the security plugin and `react/forbid-dom-props` live in `web/eslint.config.js`.
  - **Headers and test setup:** the CSP and security headers are in `web/vite.config.ts:4-25`, mirrored in the API middleware (Atlas TD-5). MSW setup with `onUnhandledFrame: "error"` is in `web/src/test/setup.ts:12-15`. The Sonar setup is `sonar-project.properties`, `docker-compose.sonar.yml` and `scripts/sonar_scan.sh`.

### Constraints

| ID | Constraint | Evidence | Effect on the implementation |
| --- | --- | --- | --- |
| C-1 | The source PDFs are copyrighted or official and must stay out of git | Prompt, DATA SOURCES and CONSTRAINTS | Add `data/source/` to `.gitignore`. A `git ls-files` check goes in `make security-check`. |
| C-2 | The IBC is 833 pages (27.8 MB) and the IRC is 1,109 pages (42.9 MB) | `mdls` on `~/Downloads` | Extract one page at a time. Ingestion must stay under the 2 GB memory limit of the cloudrun API. |
| C-3 | The root `.gitignore` ignores `lib/` | `.gitignore` | Don't create `web/src/lib/`. Put frontend helpers in `web/src/utils/` instead. |
| C-4 | Python 3.15, FastAPI under 1, SQLAlchemy 2.1+, Ruff 0.17.3+, ESLint 9, TypeScript 6, Vite 8, Vitest 5 and MSW 3 | Atlas `api/pyproject.toml`, `web/package.json` | Use the same major versions (SI-14). MSW 3 uses `onUnhandledFrame`. |
| C-5 | Sonnet 5.5 rejects sampling parameters, disabled thinking, prefill and forced `tool_choice` | Prompt, RAG DESIGN, Generation | `AnthropicGenerator` must not send them, which a unit test asserts. |
| C-6 | There's no CI, and Sonar runs locally | Atlas rules: "The repo has no CI"; prompt SCOPE puts CI out of scope | Every gate runs through `make`, so the implementer must run `make test` and `make sonar` before the PR. |
| C-7 | The prompt names the `search_result` citation field names but doesn't pin them | Prompt line "DO NOT guess them" | Step S5 reads the installed `anthropic` SDK types before writing `citations.py`. |
| C-8 | The Boston CSV is a partial export with truncated cells | Sources row "Boston zoning export" | The loader skips empty rows and rows whose content is exactly "Content is too large for cell.", and records each skipped `NodeId` on the ingestion run. Users see the gap on the admin screen, and answers about Section 2-1 definitions or the use tables come back as `insufficient_evidence`. |
| C-9 | CSV text has whitespace from the site's layout and some words joined at line breaks, such as "BOSTONTO" | First rows of the CSV | Collapse runs of whitespace to one space. Joined words are left as they are, because guessing at splits would change the code text. |
| C-10 | Running headers repeat on every ICC page, such as "BUILDING PLANNING 2021 INTERNATIONAL RESIDENTIAL CODE®", along with printed page labels such as "3-28" | Sampled IRC pages 87 and 100 | The header and footer removal in NR-3 is required. Citations use the PDF page number, which is what the page viewer shows. |

## 3. Target Design

### Target state

| Role | Can do |
| --- | --- |
| No identity | `GET /health` and `GET /users` only. Everything else returns 401 `unauthorized`. |
| `employee` | Ask, Search, Library (corpora, documents, pages, passages), and their own History |
| `admin` | Everything an employee can do, plus `GET /admin/ingestion-runs` and the Ingestion screen |

| Flow ID | Flow |
| --- | --- |
| UF-1 | **Ask and verify:** choose Dana Employee, choose IRC, ask the ceiling-height question, open citation [1] to see §R305.1 with the quote highlighted, open the full page, then go back. |
| UF-2 | **Insufficient evidence:** an off-topic question shows the "The selected codes don't address this" state with the nearest passages listed. |
| UF-3 | **Browse the data:** Library, then Boston zoning, then a document, then page through it. From Search, an IBC passage opens its page. |
| UF-4 | **Admin health check:** Alex Admin sees one ingestion run per document. For an employee the link is hidden and the API returns 403. |

New things: the API service, the ingest and migrate jobs, the web app, the Postgres schema with pgvector, the dev and cloudrun compose stacks, the fake GCS bucket, the Sonar setup, and the documentation.

### Technical approach

| Decision | Method, library or pattern, by name | Why this one | Consistent with |
| --- | --- | --- | --- |
| D-1 Layering | `routers/`, then `services/`, then `repositories/`, with `schemas/` for Pydantic and `deps.py` for `Annotated` aliases | Proven layout, and keeps rules out of routers | Atlas `api/app/` and the FastAPI rules |
| D-2 Identity | `get_current_user(session, x_user_id: Annotated[str \| None, Header()])` resolving through `UserRepository`, with `_role_dependency(Role.ADMIN)` giving `AdminDep` | The one seam to replace later | Atlas `deps.py:42-74`, SI-9 |
| D-3 Retrieval | One SQLAlchemy statement with three CTEs (vector top 40, `ts_rank_cd` top 40, exact `section_id` match) fused with Reciprocal Rank Fusion (`RRF_K=60`) | One round trip, and exact identifiers rank first | Prompt RAG DESIGN, SI-21 |
| D-4 Vector column | `pgvector.sqlalchemy.Vector(384)`, with an HNSW index using `vector_cosine_ops` built in the Alembic migration | The supported SQLAlchemy type for pgvector | Prompt stack row "pgvector". Confirmed by the user (DEC-9). |
| D-5 Keyword column | `Computed("to_tsvector('english', ...)", persisted=True)` with a GIN index | Postgres keeps it in sync, with no triggers | Prompt RAG DESIGN |
| D-6 Embeddings | `fastembed.TextEmbedding("BAAI/bge-small-en-v1.5")`, loaded once in `lifespan` and called with `asyncio.to_thread`. The model is downloaded at image build into `/opt/models` (`FASTEMBED_CACHE_PATH`). | CPU-only, no network at runtime, and no blocking calls in async code | Prompt, Python rule "never call blocking I/O" |
| D-7 PDF text | `pypdfium2.PdfDocument`, one page at a time with `get_textpage().get_text_range()`, closing each page after use | Permissive licence, with memory bounded per page (C-2) | Prompt stack row |
| D-8 Boston CSV loader | `app/ingest/csv_export.py`, using stdlib `csv.DictReader` with `encoding="utf-8-sig"` and `csv.field_size_limit(10_000_000)`. Each usable row becomes one `pages` row, with `page_number` the 1-based order of usable rows, `label` the `Title` plus `Subtitle`, and `source_url` the `Url`. The chunker splits it into passages. `section_id` comes from `Title` (`SECTION 1` becomes `1`, `Section 2-1.` becomes `2-1`), and the article comes from the `NodeId` prefix (`ART39...` becomes `Article 39`). | No new dependency, and keeps the Municode node link for each citation | SI-44, Keep It Simple |
| D-9 Source manifest | `data/sources.toml`, read with stdlib `tomllib`. Each entry has `corpus`, `label`, `file`, `sha256`, `edition` and `format` (`pdf` or `municode_csv`). | No YAML dependency | Decision DEC-2 |
| D-10 Generation | `anthropic.AsyncAnthropic().beta.messages.stream(...)`, then `get_final_message()`, with `betas=["server-side-fallback-2026-07-01"]`, `fallbacks="default"`, a cached `system` block, `search_result` blocks with `citations.enabled` and `output_config.effort` | Grounded citations and refusal fallback | Prompt Generation, the `claude-api` skill |
| D-11 Generator seam | `Generator` `Protocol` with `AnthropicGenerator` and `FakeGenerator`, chosen in `lifespan` from `Settings.generator` | Keyless runs and deterministic tests | Prompt, D-1 |
| D-12 Rate limits | `slowapi` `Limiter` keyed by user id, with `10/minute` on `/answers` and `60/minute` on `/search` | Same library and pattern as Atlas | Atlas `api/app/rate_limit.py`, BR-7 |
| D-13 IDs | Stdlib `uuid.uuid7()` (Python 3.14+) for public ids | No dependency | Atlas rule "public ids are UUIDv7" |
| D-14 Body size | ASGI middleware that rejects `Content-Length` over 16 KB, and streamed bodies over that, with 413 | Same approach as Atlas's 64 KB limit, with the prompt's figure | BR-7 |
| D-15 Contracts | `app.openapi()` dumped by `python -m app.openapi > api/openapi.json`, then `npx openapi-typescript api/openapi.json -o web/src/api/schema.d.ts`, plus Schemathesis `from_asgi` in `api/tests/contract/` | One source for the contract | DRY rule "Generate shared contracts" |
| D-16 Frontend data | TanStack Query with keys `["corpora"]`, `["documents", corpus, page]`, `["page", docId, n]`, `["passage", id]`, `["questions", page]` and `["question", id]`. Answers are a `useMutation`, and `retry` skips 4xx. | Server data lives in the query cache | TanStack Query rules |
| D-17 Routing | React Router 7 declarative `<Routes>`: `/ask`, `/search`, `/library`, `/library/:corpus`, `/documents/:id/pages/:n`, `/history`, `/history/:id` and `/admin/ingestion` | Simplest mode alongside TanStack Query | React Router rules |
| D-18 CSP home | `web/security-headers.json`, imported by `vite.config.ts` and rendered into `web/nginx/default.conf.template` by `web/scripts/render-nginx.mjs` at image build. The API keeps its own `CONTENT_SECURITY_POLICY` for JSON responses. | One home for the web headers, which avoids Atlas TD-5 | DRY rule |
| D-19 Middleware order | `CORSMiddleware` outermost, then `RequestContextMiddleware`, then `BodySizeLimitMiddleware`. The generic 500 handler adds the security headers itself. | Resolves Sonar S8414 from the start | Prompt ENGINEERING STANDARDS, Atlas known gap "Decide" |
| D-20 Cloud Run simulation | `docker-compose.cloudrun.yml` with `read_only`, `tmpfs`, `mem_limit`, `cpus`, `secrets`, `fake-gcs-server`, one-off `migrate` and `ingest` services and `PORT=8080` | Behaviour as listed in the prompt's table | Prompt LOCAL AND CLOUD RUN ENVIRONMENT |
| D-21 GCS client | `google.cloud.storage.Client`, honouring `STORAGE_EMULATOR_HOST` with anonymous credentials when that variable is set | Works the same against the emulator and real GCS | Prompt |
| D-22 Logs | A JSON `logging.Formatter` with `request_id`, `user_id` and control characters stripped. Question text is logged at DEBUG only. | Same as Atlas `JsonFormatter` | Atlas `SECURITY.md` A05 and A09 |

### Interfaces and data

**Database** (`api/alembic/versions/0001_initial.py`, with a working `downgrade` that drops everything):

| Table | Columns | Constraints and indexes |
| --- | --- | --- |
| `users` | `id uuid PK`, `name text`, `role text` | `CHECK (role IN ('employee','admin'))` |
| `documents` | `id uuid PK`, `corpus text`, `source_key text`, `title text`, `edition text`, `sha256 text`, `page_count int`, `ingested_at timestamptz` | `UNIQUE (sha256)`, `UNIQUE (source_key)`, `CHECK (page_count > 0)`, `CHECK (corpus IN ('ibc-2021','irc-2021','ma-225cmr22','boston-zoning'))` |
| `pages` | `id bigint identity PK`, `document_id uuid FK ON DELETE CASCADE`, `page_number int`, `label text NULL` (the CSV node title), `source_url text NULL` (the CSV `Url`), `text text` | `UNIQUE (document_id, page_number)`, `CHECK (page_number >= 1)` |
| `passages` | `id uuid PK`, `document_id uuid FK ON DELETE CASCADE`, `ordinal int`, `section_id text NULL`, `heading text`, `page_start int`, `page_end int`, `text text`, `embedding vector(384)`, `tsv tsvector GENERATED STORED` | `UNIQUE (document_id, ordinal)`, `CHECK (page_end >= page_start)`, HNSW on `embedding`, GIN on `tsv`, btree on `(section_id)` |
| `ingestion_runs` | `id uuid PK`, `document_id uuid FK ON DELETE CASCADE NULL`, `source_key text`, `status text`, `empty_pages int[]`, `skipped_nodes text[]` (CSV `NodeId` values skipped as empty or truncated), `passage_count int`, `started_at timestamptz`, `finished_at timestamptz NULL`, `error text NULL` | `CHECK (status IN ('running','succeeded','skipped','failed'))` |
| `questions` | `id uuid PK`, `user_id uuid FK ON DELETE CASCADE`, `question text`, `corpora text[]`, `answer_status text`, `answer_text text NULL`, `citations jsonb`, `created_at timestamptz` | `CHECK (answer_status IN ('answered','insufficient_evidence','unavailable'))`, index on `(user_id, created_at DESC)` |

`db/init/01-init.sql` runs `CREATE EXTENSION IF NOT EXISTS vector` and creates the `zoning_os_test` database with the extension. The migration also runs `CREATE EXTENSION IF NOT EXISTS vector`, because Cloud SQL has no init scripts.

**API:** as in the prompt's INTERFACES table, under `/api/v1`. The error envelope is `{"error": {"code", "message", "request_id"}}`, with the codes listed in the prompt's Error handling section. Pagination uses `?page=` (1-based) with a fixed page size of 20 and a maximum of 100, returning `{items, page, total}`.

**Events:** None. The prompt adds no events or background subscribers. Ingestion is a one-off job.

**User interface:** the header holds the user switcher (from `GET /users`) and nav links (Ingestion for admins only). Screens are Ask, Search, Library, Document page viewer, Passage panel, History, History detail and Admin ingestion. Each has loading, empty and error states (the error state shows the message and request id), and Ask also has `insufficient_evidence` and `unavailable` states, the latter with a "Try Search" link. A persistent banner reads "Local development only: login is simulated."

**Configuration and seed data:** `.env.example` holds the prompt's variables, plus `FASTEMBED_CACHE_PATH=/opt/models`. `GENERATOR` defaults to `fake` when `ANTHROPIC_API_KEY` is empty. `api/app/seed/users.json` holds Alex Admin, Dana Employee, Luis Ortiz and Mei Chen, with fixed UUIDv7 ids. There are no feature flags (DEC-1).

## 4. Transformation Mapping

### Changes to existing logic

| ID | Location | Behaviour today | Behaviour after | Why | Regression risk | Proof |
| --- | --- | --- | --- | --- | --- | --- |
| CH-1 | `.gitignore` | Generic Python ignores | Adds `.env`, `data/source/`, `.sonar-reports/`, `**/node_modules/`, `web/coverage/`, `api/htmlcov/`, `e2e/test-results/`, `e2e/playwright-report/`, `models/` and `.agentic-pdlc/`. Existing lines are kept. | C-1, SI-35 | Low. `lib/` stays ignored (C-3). | `make security-check` runs `test -z "$(git ls-files data/source .env)"` |

No other existing logic exists.

### Net-new business logic

| ID | Rule | Result when broken | Enforced in | Proof |
| --- | --- | --- | --- | --- |
| BR-1 | Cite only retrieved passages. Drop invalid citations. If none remain, return `insufficient_evidence`. | Uncited or fabricated citations reach users | `app/rag/citations.py` `validate_citations()`, called by `AnswerService.answer` | `test_answer_drops_citation_outside_retrieved_set`, `test_answer_becomes_insufficient_when_no_valid_citation` |
| BR-2 | `corpora` defaults to all, and an unknown id returns 422 `unknown_corpus` | Silent empty results | `app/schemas/common.py` `CorpusId` enum, plus an exception handler mapping the enum error to `unknown_corpus` | `test_unknown_corpus_returns_422` |
| BR-3 | Passage and citation metadata. `quote` is a substring of the passage. | Highlights point to the wrong text | `citations.py` drops a citation whose quote isn't a substring | `test_citation_quote_is_substring_of_passage` |
| BR-4 | Fixed `notice` on `answered` responses | No 780 CMR warning | `app/services/answers.py` constant `ANSWER_NOTICE` | `test_notice_present_on_answered` |
| BR-5 | Ingestion is idempotent by sha256, with an atomic swap | Duplicate or half-replaced passages | `app/ingest/__main__.py`, with `IngestionService.ingest_document` in one transaction that takes `SELECT ... FOR UPDATE` on the existing document row | `test_reingest_same_sha_is_noop`, `test_changed_file_replaced_atomically` |
| BR-6 | Question 3 to 1000 characters after trim, control characters removed, limit 1 to 20, `extra="forbid"` | Abuse, oversized prompts | `app/schemas/answers.py`, `app/schemas/search.py` with `StringConstraints` and a validator | `test_question_length_bounds`, `test_extra_field_rejected` |
| BR-7 | 10 answers and 60 searches per minute per user, 16 KB body, 100 items per page | Runaway LLM cost | `app/rate_limit.py`, `app/middleware.py`, `PageParams` | `test_answers_rate_limited_after_10`, `test_body_over_16kb_returns_413` |
| BR-8 | Passage text appears only in `search_result` blocks | Prompt injection through code text | `app/rag/prompt.py` `build_request()` | `test_passage_injection_text_stays_in_search_result_block` |
| BR-9 | History is scoped to its owner, and another user's question returns 404 | Data exposure | `QuestionRepository.get_for_user(user_id, id)` | `test_other_users_question_returns_404` |
| BR-10 | Admin routes return 403 for employees and 401 for no identity | Privilege bypass | `AdminDep` on the `routers/admin.py` router dependencies | `test_admin_route_forbidden_for_employee`, `test_admin_route_401_without_user` |
| NR-1 | Retrieval: hybrid RRF, with an exact section token ranked first | Exact lookups such as `R305.1` missed | `RetrievalService.search`, `app/rag/fusion.py` | `test_exact_section_token_ranks_first`, `test_sql_fusion_matches_python_fusion` |
| NR-2 | Low best score skips the generator (`MIN_RRF_SCORE` 0.016) | Answers from weak evidence | `AnswerService.answer` | `test_low_score_skips_generator` |
| NR-3 | Splitting at section headings, with headers and footers removed | Citations with the wrong section | `app/rag/chunker.py` | `test_chunker_splits_on_section_headings`, `test_running_headers_removed` |
| NR-4 | Anthropic error and refusal mapping | 500s or leaked errors | `app/generation/anthropic_generator.py`, `app/errors.py` | `test_anthropic_errors_map_to_status`, `test_refusal_returns_unavailable` |
| NR-5 | Request shape: no sampling parameters, no prefill, `cache_control` on `system` | 400s from the API | `app/rag/prompt.py` | `test_request_has_no_sampling_params_or_prefill` |
| NR-6 | The Boston CSV loader skips empty and truncated rows and records their `NodeId` values. It takes `section_id` from `Title` and the article from `NodeId`, and every citation carries the row's `Url`. | Truncated text cited as law, or citations with no link | `app/ingest/csv_export.py` | `test_csv_export_skips_truncated_and_empty_rows`, `test_csv_section_ids_from_titles`, `test_csv_citation_carries_source_url` |
| NR-10 | The manifest excludes `ZONING BOA RULES REGS Amended.pdf` (Medford) and `IECC:MA Stretch Code Compliance Report.pdf` | Medford rules cited as Boston rules | `data/sources.toml` | `test_manifest_excludes_medford_rules`, `test_manifest_excludes_compliance_report` |
| NR-7 | The API refuses to start unless `APP_ENV` is `local` or `cloudrun-local`, and `/docs` only appears when `local` | Simulated login exposed | `app/main.py` `create_app()` | `test_api_refuses_to_start_outside_local`, `test_docs_disabled_when_not_local` |
| NR-8 | Security headers on every response, including 404 and 500 | Misconfiguration | `RequestContextMiddleware`, plus the 500 handler | `test_security_headers_on_every_response` |
| NR-9 | `make sources` verifies sha256 against `data/sources.toml` | Wrong file indexed | `scripts/copy_sources.py` | `test_copy_sources_rejects_hash_mismatch` |

### How it connects to existing logic

- **Ingest job:** `python -m app.ingest [--corpus ID]` builds a `SourceStore` from settings. For each manifest entry it hashes the file, then:
  - If `documents.sha256` already matches, it records a `skipped` run and moves on.
  - Otherwise, in one transaction, it locks any existing document for `source_key`, deletes its pages and passages through `ON DELETE CASCADE` by deleting the document row, inserts the new document, pages and passages, and records a `succeeded` run.

  Readers use separate transactions, so under Postgres's default READ COMMITTED they see the old set or the new one, never a mix. Embedding runs before the transaction opens, so the lock is held only for the inserts. A failure rolls back the transaction, records a `failed` run in a separate transaction, and the job exits 1 after the remaining documents are processed.
- **Answer request:** the router runs `CurrentUserDep`, then `AnswerService.answer`, which does `RetrievalService.search`, then the score check (NR-2), then `Generator.generate`, then `validate_citations` (BR-1 and BR-3), then `QuestionRepository.add`, then commit. The order is BR-6 validation (by Pydantic, before the handler), then BR-7 rate limit (decorator), then BR-2, then retrieval. A generator error leaves no `questions` row except for `unavailable` (refusal), which is saved as BR-9 requires. 502 and 503 save nothing.
- **Startup:** `lifespan` creates the engine and session factory, loads the embedder (or the stub embedder when `EMBEDDER=stub`, used only in tests), and builds the generator. On shutdown it closes the Anthropic client and disposes the engine.

### Edge cases and error handling

| Related ID | Case | Expected behaviour | Proof |
| --- | --- | --- | --- |
| BR-6 | Question of 2, 3, 1000 or 1001 characters after trim | 422, 200, 200, 422 | `test_question_length_bounds` |
| BR-6 | Question with `\x00` or `\x1b` | Control characters removed before length check | `test_question_control_chars_stripped` |
| BR-2 | `corpora: []` | Treated as all corpora | `test_empty_corpora_means_all` |
| BR-2 | Duplicate corpora | Deduplicated | `test_duplicate_corpora_deduplicated` |
| NR-1 | No corpus ingested yet | `/search` returns `passages: []`, and `/answers` returns `insufficient_evidence` | `test_search_empty_index` |
| NR-1 | Query is only stop words, so the tsquery is empty | The keyword list is empty and fusion uses the vector and exact lists | `test_stopword_query_still_returns_vector_hits` |
| BR-1 | Model returns text with zero citations | `insufficient_evidence`, and the generated text is discarded | `test_answer_becomes_insufficient_when_no_valid_citation` |
| NR-4 | `stop_reason == "max_tokens"` | Treated like zero valid citations if none are complete. Otherwise answered with the valid citations. | `test_max_tokens_keeps_only_complete_citations` |
| NR-4 | Refusal after fallback | 200, `unavailable`, passages listed, row saved | `test_refusal_returns_unavailable` |
| NR-4 | `RateLimitError`, connection error or timeout, other status | 503 `generation_rate_limited` with `Retry-After`, 503 `generation_unavailable`, 502 `generation_failed`. No row saved. | `test_anthropic_errors_map_to_status` |
| BR-5 | Two ingest jobs on the same file at once | The second blocks on the row lock, then sees the matching sha256 and records `skipped` | `test_concurrent_ingest_same_file` |
| BR-5 | Corrupt PDF | Run `failed` with the error class name only, other documents continue, exit 1 | `test_corrupt_pdf_marks_run_failed` |
| BR-5 | Page with under 20 characters | Recorded in `empty_pages`, and the run still succeeds | `test_empty_pages_recorded` |
| NR-6 | CSV row whose `Content` is empty, `____________` or exactly "Content is too large for cell." | Skipped, `NodeId` recorded in `skipped_nodes`, and the run still succeeds | `test_csv_export_skips_truncated_and_empty_rows` |
| NR-6 | CSV missing a required column, or not UTF-8 | Run `failed` naming the missing column, other documents continue, exit 1 | `test_csv_export_rejects_bad_header` |
| NR-6 | `Content` containing a formula prefix such as `=`, `+` or `@` | Stored and shown as plain text. It is never exported back to a spreadsheet. | `test_csv_content_kept_as_text` |
| BR-9 | Malformed UUID in `/questions/{id}` | 404 `not_found`, not 422, so it doesn't reveal the id format | `test_malformed_question_id_404` |
| D-2 | `X-User-Id` malformed or unknown | 401 `unauthorized` | `test_unknown_user_401` |
| D-14 | `Content-Type: text/plain` on POST | 415 `unsupported_media_type` | `test_non_json_post_415` |
| Pages | `GET /documents/{id}/pages/0` or a page past the end | 404 `not_found` | `test_page_out_of_range_404` |

### Feature flags

None. The user chose no feature flags for this greenfield build (DEC-1). With no existing behaviour to preserve, "off means unchanged" has nothing to protect. `GENERATOR` and `SOURCE_STORE` remain the configuration choices the prompt describes, but they are provider selectors, not feature flags, and have no removal condition.

### Refactor rules

- **In scope:** None, because there's no existing code to refactor.
- **Out of scope:** Atlas's known gaps stay in Atlas. This work only applies the rules to new code (SI-33).
- **Behaviour preservation:** None, with no prior behaviour.
- **Sequence:** Not applicable.

### Backward compatibility

None. The work includes no refactor, and zoning-os has no consumers, APIs, data or configuration today.

### Files to modify

| File | Specific change | Related IDs |
| --- | --- | --- |
| `.gitignore` | Append the ignore lines listed in CH-1, keeping every existing line | CH-1, SI-35 |

### Files to create

**Root and tooling**

| File | Purpose | Related IDs |
| --- | --- | --- |
| `README.md` | Atlas README section structure, with the zoning-os content | SI-29 |
| `codebase_rules.md` | Atlas general sections copied unchanged, plus zoning-os project rules between the markers | SI-27 |
| `SECURITY.md` | OWASP mapping to tests, with the deliberate exceptions | SI-31 |
| `.env.example` | Placeholders for every variable, `ANTHROPIC_API_KEY=` empty | SI-26 |
| `Makefile` | Every target named in the prompt, plus `sonar` and `sonar-down` | SI-24 |
| `docker-compose.yml` | Dev stack: `db`, `migrate`, `api`, `web`, plus `ingest` and `e2e` profiles, with ports on 127.0.0.1 | D-20 |
| `docker-compose.cloudrun.yml` | Cloud Run simulation stack (D-20), with `secrets.anthropic_api_key` from `./.secrets/anthropic_api_key` (gitignored through `.secrets/`) | SI-23 |
| `docker-compose.sonar.yml` | SonarQube and scanner, pinned by digest, copied from Atlas | SI-28 |
| `sonar-project.properties` | Sources `api/app,web/src,e2e/tests,scripts`, tests, coverage report paths, `sonar.python.version=3.15` | SI-28 |
| `.pre-commit-config.yaml` | `ruff --fix` and `ruff-format`, at rev v0.17.3 | Python rules |
| `.github/dependabot.yml` | pip (`/api`), npm (`/web`, `/e2e`), docker, github-actions, with the ESLint 10 and TypeScript 7 majors ignored | SI-34 |
| `.vscode/settings.json`, `.vscode/extensions.json` | Ruff on save, Prettier, as in Atlas | Atlas "Where things live" |
| `data/sources.toml` | Manifest: `ibc-2021`, `irc-2021` and `ma-225cmr22` PDFs, plus `boston-zoning` from `BostonMARedevelopmentAuthorityEXPORT20261008.csv` (`format = "municode_csv"`, sha256 `0d02f562…a47f`). No Medford PDF. | DEC-2, NR-9, NR-10 |
| `db/init/01-init.sql` | Vector extension, plus the test database with the extension | D-4 |
| `scripts/copy_sources.py` | `make sources`: copy the three PDFs and the CSV from `SOURCE_PDF_DIR`, verify sha256 | NR-9 |
| `scripts/export_fixtures.py` | Builds `web/src/mocks/fixtures.json` from the ingested database | SI-25 |
| `scripts/make_test_pdfs.py` | Generates the synthetic test PDFs with `fpdf2` | Prompt SCOPE |
| `scripts/gen_api_types.sh` | Dumps OpenAPI, then runs `openapi-typescript` | D-15 |
| `scripts/sonar_scan.sh` | Coverage export plus scan, adapted from Atlas | SI-28 |
| `deploy/cloudrun/api.service.yaml`, `web.service.yaml`, `ingest.job.yaml`, `migrate.job.yaml` | Knative reference manifests with `${PROJECT_ID}`, `${REGION}` and `${IMAGE_TAG}` | Prompt |
| `docs/technical-specification.md` | 18-section spec, with the RAG decision, licensing, measured performance, the Boston export's coverage gaps, and a "Future milestones" subsection under Recommended next steps covering LangGraph and LangChain multi-agent orchestration and in-app web search (FM-1 to FM-5), none of which is built | SI-30, SI-42, SI-47 |
| `docs/diagrams/architecture.svg`, `docs/diagrams/data-flow.svg`, `docs/diagrams/README.md` | Diagrams | Prompt DOCUMENTATION |

**API (`api/`)**

| File | Purpose | Related IDs |
| --- | --- | --- |
| `api/pyproject.toml` | Dependencies (section 5), the full Ruff set copied from Atlas `codebase_rules.md`, mypy strict, pytest markers `unit`, `api` and `contract`, coverage settings | SI-14, SI-15 |
| `api/uv.lock` | Lock file | Docker rules |
| `api/Dockerfile` | Stages `base`, `dev` (with dev dependencies and reload) and `runtime` (no dev dependencies, model baked in, `USER app`, `CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT}`) | D-20 |
| `api/entrypoint.dev.sh` | Dev command with `--reload` | D-20 |
| `api/alembic.ini`, `api/alembic/env.py`, `api/alembic/versions/0001_initial.py` | Async Alembic, plus the schema from section 3 | Interfaces |
| `api/app/__init__.py`, `api/app/main.py` | `create_app()`, `lifespan`, the APP_ENV guard, routers, middleware order (D-19), exception handlers | NR-7, D-19 |
| `api/app/config.py` | `Settings` with `secrets_dir="/run/secrets"`, `SecretStr` for the API key and password, and `generator`, `anthropic_model`, `anthropic_effort`, `min_rrf_score`, `source_store` and `source_bucket` | D-11 |
| `api/app/deps.py` | Session, `get_current_user`, `AdminDep`, service and generator aliases | D-2 |
| `api/app/errors.py` | `AppError` subclasses and handlers for the error envelope | Error codes |
| `api/app/middleware.py` | `RequestContextMiddleware` (request id, security headers, `CONTENT_SECURITY_POLICY`), `BodySizeLimitMiddleware`, the JSON-only check | NR-8, D-14 |
| `api/app/logging_config.py` | JSON formatter, control-character stripping, context variables | D-22 |
| `api/app/rate_limit.py` | `slowapi` limiter and the 429 handler with `Retry-After` | BR-7 |
| `api/app/models.py` | SQLAlchemy models with the naming convention | Interfaces |
| `api/app/openapi.py` | `python -m app.openapi` prints the spec | D-15 |
| `api/app/routers/{health,users,corpora,documents,passages,search,answers,questions,admin}.py` | HTTP layer | Interfaces |
| `api/app/schemas/{common,users,corpora,documents,passages,search,answers,questions,admin,errors}.py` | Pydantic request and response models, with `extra="forbid"` on requests | BR-6 |
| `api/app/services/{retrieval,answers,corpora,questions,ingestion}.py` | Rules | BR-1 to BR-5, NR-1, NR-2 |
| `api/app/repositories/{base,documents,pages,passages,questions,users,ingestion_runs}.py` | Queries, scoped by user where needed | BR-9 |
| `api/app/rag/{embedder,chunker,fusion,prompt,citations}.py` | RAG core | NR-1, NR-3, NR-5, BR-1, BR-8 |
| `api/app/generation/{base,anthropic_generator,fake_generator}.py` | Generator protocol and its implementations | D-10, D-11, NR-4 |
| `api/app/ingest/{__init__,__main__,sources,pdf,csv_export,manifest}.py` | Ingestion job, the `SourceStore` implementations, the Boston CSV loader, `tomllib` manifest reading | BR-5, NR-6, NR-10, D-7, D-8, D-21 |
| `api/app/seed/users.json`, `api/app/seed/__main__.py` | Seed users, idempotent upsert | Prompt |
| `api/openapi.json` | Committed contract | D-15 |
| `api/tests/conftest.py`, `api/tests/factories.py`, `api/tests/stub_embedder.py` | Fixtures, session-scoped ingestion of the test PDFs, rollback per test, deterministic embedder | Testing |
| `api/tests/unit/test_*.py` | Unit tier (section 10) | Section 10 |
| `api/tests/api/test_*.py` | Integration tier | Section 10 |
| `api/tests/contract/test_schemathesis.py` | Provider contract | D-15 |
| `api/tests/fixtures/pdfs/*.pdf` | Synthetic PDFs, one per corpus style plus one corrupt file | Prompt SCOPE |
| `api/tests/fixtures/boston/zoning_sample.csv` | Synthetic 12-row CSV with the export's header, including empty, truncated and formula-prefixed rows. It is written for the tests, not copied from the export. | NR-6 |

**Web (`web/`)**

| File | Purpose | Related IDs |
| --- | --- | --- |
| `web/package.json`, `web/package-lock.json` | Atlas majors, plus `openapi-typescript` (dev) | C-4 |
| `web/tsconfig.json` | Atlas options, plus `noUncheckedIndexedAccess`, `noImplicitOverride` and `noFallthroughCasesInSwitch` | SI-16 |
| `web/eslint.config.js` | Atlas config moved to `recommendedTypeChecked` and `stylisticTypeChecked` with `projectService: true` | SI-16 |
| `web/vite.config.ts` | Dev and preview headers from `security-headers.json`, proxy, Vitest coverage thresholds of 70 for lines and branches, `restoreMocks: true` | D-18, SI-18 |
| `web/security-headers.json`, `web/scripts/render-nginx.mjs`, `web/nginx/default.conf.template` | Single CSP home, and the nginx config for the runtime image | D-18 |
| `web/Dockerfile` | Stages `dev` (Vite), `build` (`npm ci`, `npm run build`, render nginx) and `runtime` (`nginxinc/nginx-unprivileged`, listening on `${PORT}`) | D-20 |
| `web/index.html`, `web/src/main.tsx`, `web/src/App.tsx`, `web/src/AppProviders.tsx`, `web/src/index.css`, `web/src/App.module.css` | App shell, routes, error boundary | D-17 |
| `web/src/api/client.ts`, `web/src/api/schema.d.ts` | Typed fetch client sending `X-User-Id`, using only generated types | SI-12 |
| `web/src/session/SessionContext.tsx` | Selected user in `localStorage` | D-2 |
| `web/src/components/{Header,UserSwitcher,ErrorBoundary,ErrorState,EmptyState,Loading,CorpusChips,CitationChip,PassagePanel,Highlight,Pager,LocalOnlyBanner}.tsx` and their `.module.css` | Shared UI | UI |
| `web/src/features/ask/AskPage.tsx`, `web/src/features/search/SearchPage.tsx`, `web/src/features/library/{LibraryPage,CorpusPage,PageViewer}.tsx`, `web/src/features/history/{HistoryPage,HistoryDetailPage}.tsx`, `web/src/features/admin/IngestionPage.tsx` | Screens | UF-1 to UF-4 |
| `web/src/utils/highlight.ts` | Builds highlight segments from text slices, never HTML | SI-17 |
| `web/src/mocks/{browser,server,handlers}.ts`, `web/src/mocks/fixtures.json` | MSW with the exported real excerpts | SI-25 |
| `web/src/test/setup.ts` | MSW with `onUnhandledFrame: "error"`, plus cleanup | Testing |
| `web/src/**/*.test.tsx` | Component tests (section 10) | Section 10 |

**E2E (`e2e/`)**

| File | Purpose | Related IDs |
| --- | --- | --- |
| `e2e/package.json`, `e2e/package-lock.json`, `e2e/tsconfig.json`, `e2e/Dockerfile`, `e2e/playwright.config.ts` | Playwright with `BASE_URL` from the environment | Testing |
| `e2e/tests/{ask-and-verify,insufficient-evidence,browse-library,admin-ingestion}.spec.ts` | UF-1 to UF-4 | Section 10 |
| `e2e/fixtures/pdfs/` | Synthetic corpus for E2E runs, written by `scripts/make_test_pdfs.py` and ingested by the `e2e` profile's `ingest` step | Section 10 |

### Files to delete

None. Nothing in the repo becomes unnecessary.

## 5. Dependency Inventory

Versions follow Atlas's `api/pyproject.toml` and `web/package.json` where Atlas has the library. Others get a lower and upper bound on the current major.

| Dependency | Type | Version constraint | New or existing | Why it's needed | In the prompt? |
| --- | --- | --- | --- | --- | --- |
| `fastapi` | External library | `>=0.162,<1` | New to the repo (Atlas pin) | API | Yes |
| `pydantic`, `pydantic-settings` | External library | `>=2.14,<3`, `>=2.16,<3` | New (Atlas pin) | Schemas, settings, `secrets_dir` | Yes |
| `sqlalchemy[asyncio]`, `asyncpg`, `alembic` | External library | `>=2.1,<3`, `>=0.32,<1`, `>=1.20,<2` | New (Atlas pin) | Database | Yes |
| `uvicorn` | External library | `>=0.54,<1` | New (Atlas pin) | Server | Implied by FastAPI and Atlas |
| `slowapi` | External library | `>=0.1.10,<1` | New (Atlas pin) | BR-7 rate limits | Implied ("copy the shape" of Atlas). See DEC-4. |
| `pgvector` (Python) | External library | `>=0.4,<1` | New | `Vector` SQLAlchemy type | Confirmed by the user (SI-41, DEC-9) |
| `fastembed` | External library | `>=0.7,<1` | New | Embeddings | Yes |
| `pypdfium2` | External library | `>=4.30,<6` | New | PDF text | Yes |
| `anthropic` | External library | `>=1,<2`. Confirm the installed version has `search_result` citations and `fallbacks` before pinning. | New | Generation | Yes |
| `google-cloud-storage` | External library | `>=3,<4` | New | `GcsSourceStore` | Yes |
| `httpx` | External library (dev) | `>=0.28,<1` | New (Atlas pin) | `AsyncClient` for API tests | Yes |
| `pytest`, `pytest-cov`, `pytest-asyncio`, `pytest-mock`, `factory-boy`, `mypy`, `ruff`, `pip-audit` | External library (dev) | Atlas pins | New (Atlas pin) | Tooling | Yes |
| `schemathesis`, `fpdf2` | External library (dev) | `>=4,<5`, `>=2.8,<3` | New | Provider contract, test PDFs | Yes. `respx` is dropped along with the fetcher. |
| `react`, `react-dom`, `react-router-dom`, `@tanstack/react-query` | External library | Atlas `web/package.json` pins | New (Atlas pin) | UI | Yes |
| `vite`, `vitest`, `@vitest/coverage-v8`, `msw`, Testing Library, ESLint 9, `typescript-eslint`, `eslint-plugin-react`, `eslint-plugin-react-hooks`, `eslint-plugin-security`, `prettier`, `typescript` 6, `jsdom` | External library (dev) | Atlas pins | New (Atlas pin) | Tooling | Yes |
| `openapi-typescript` | External library (dev) | `>=7,<8` | New | Generated types | Yes |
| `@playwright/test` | External library (dev) | Atlas `e2e/package.json` pin | New | E2E | Yes |
| `pgvector/pgvector:pg17` | Image | Pinned by digest | New | Database | Yes |
| `python:3.15-slim`, `node:24-slim`, `nginxinc/nginx-unprivileged`, `fsouza/fake-gcs-server`, `sonarqube:community`, `sonarsource/sonar-scanner-cli`, `mcr.microsoft.com/playwright` | Image | Pinned by digest | New | Runtime, emulator, Sonar, E2E | Yes |
| Anthropic Messages API | External API | Model `claude-sonnet-5-5`, beta `server-side-fallback-2026-07-01` | New | Generation | Yes |
| Municode CSV export | Data file | sha256 `0d02f562eb0e6147582b39d6bc91614eb5126c093cd77b2a2b87f7f112c9a47f` | New | Boston zoning text, read from disk | Yes (SI-44) |
| `BAAI/bge-small-en-v1.5` | Model weights | Fixed model name, downloaded at image build | New | Embeddings | Yes |

No YAML, HTML or CSV parsing library is added (DEC-2, D-8). No LangGraph or LangChain package is added (SI-20, SI-42).

## 6. Scope Boundaries

| In scope | Out of scope |
| --- | --- |
| Monorepo `api/`, `web/`, `e2e/`, plus compose stacks, Makefile and docs | Real authentication or SSO (SI-9) |
| Four corpora, ingestion, the Boston CSV loader | OCR of image-only pages, and fetching anything from Municode or other sites (DEC-12) |
| Hybrid retrieval, cited generation, the fake generator | The 780 CMR amendments and the full Stretch Code text |
| Ask, Search, Library, History, Admin ingestion screens | Streaming answers to the browser, multi-turn chat |
| Simulated login with the user switcher | Uploading documents from the UI, feedback and ratings, evaluation harnesses |
| Mock mode with exported fixtures | CI workflows, Terraform, deploying to real GCP |
| Cloud Run simulation, with reference Knative manifests | Changes to `~/r/atlas-interview-starter` |
| Sonar, Ruff, mypy, ESLint, Prettier, audits, all test tiers | Feature flags (DEC-1) |
| "Future milestones" in the spec for LangGraph and LangChain multi-agent work and in-app web search (SI-42, SI-47) | Building any LangGraph or LangChain code or web search (SI-20, SI-42, SI-47) |
| Not applicable | Boston Zoning Code articles missing from the export (Articles 10, 35 and 40 onward) and its 6 truncated rows (DEC-18) |

### Differences from the prompt

| Item | Added or dropped | Reason | Decision |
| --- | --- | --- | --- |
| `data/sources.yaml` becomes `data/sources.toml` | Changed | Avoids a YAML dependency, and stdlib `tomllib` reads it | DEC-2 |
| Feature flags | Dropped (the planning standard requires them, the prompt doesn't) | Greenfield build | DEC-1 |
| `pgvector` Python package | Added | Needed for the `Vector` column type | DEC-9 (user confirmed) |
| Boston fetcher (`fetch_boston_zoning.py`, `make fetch-boston-zoning`, `data/sources.lock.json`, `respx` fixtures) | Dropped | The user chose the CSV export, and the Municode terms restrict automated access | DEC-12 |
| Boston zoning from the Municode CSV export, with a CSV loader | Added | User direction (SI-44) | DEC-12 |
| `ZONING BOA RULES REGS Amended.pdf` | Dropped | It is Medford's ZBA rules, not Boston's | DEC-13 |
| Unit coverage gates (backend and frontend) at 70% instead of 75% | Changed | User direction (SI-40) | DEC-11 |
| `ma-225cmr22` label | Changed | The PDF's own title is "Massachusetts Residential Stretch Energy Code and Municipal Opt-in Specialized Code 2023" | DEC-14 |
| "Future milestones" in the spec for LangGraph, LangChain and in-app web search | Added | User direction (SI-42, SI-47) | DEC-15 |
| `GET /passages/{id}` router file `routers/passages.py` | Added as a separate file | The prompt's source layout lists routers without `passages`, but its INTERFACES table has the route | DEC-5 |
| `.secrets/anthropic_api_key` file source for compose secrets, gitignored | Added | Compose `secrets:` needs a file | DEC-6 |
| `web/src/utils/` instead of `web/src/lib/` | Changed | The root `.gitignore` ignores `lib/` (C-3) | DEC-7 |
| Postgres 17 instead of Atlas's held-back 16 | Kept as the prompt says | The prompt chooses 17 and Atlas's hold reason doesn't apply | DEC-17 |

### Preservation requirements

| File, module or behaviour | Why it must not change | How that's checked |
| --- | --- | --- |
| Existing `.gitignore` lines | The prompt: "The existing `.gitignore` in zoning-os stays" | `git diff main -- .gitignore` shows additions only |
| `~/r/atlas-interview-starter` | SI-13 | `git -C ~/r/atlas-interview-starter status --short` is unchanged, and `grep -r atlas-interview-starter docker-compose*.yml api web` finds no mounts or imports |
| `main` branch | Commits go only to the designated branch | `git log origin/main` is unchanged until the PR merges |

## 7. Special Instructions

Directives from the user's original request (U) and the structured prompt (P), quoted word for word.

| ID | Directive | Source | Where the plan honours it | Proof |
| --- | --- | --- | --- | --- |
| SI-1 | "uses the IBC, IRC, and the Massachusetts Stretch Energy Code in the downloads folder to enable employees to query those documents" | U | `data/sources.toml`, ingestion. The energy corpus is 225 CMR 22 only (P, SI-5). | `GET /corpora` lists all four after ingest |
| SI-2 | "Mock: See data using those PDFs" | U | Library screens, plus mock mode `fixtures.json` exported from the real PDFs | UF-3 E2E, `make fixtures-check` |
| SI-3 | "Mock: User login" / "Do not implement authentication." | U | D-2 user switcher, `X-User-Id` | `test_unknown_user_401`, SI-9 |
| SI-4 | "The source PDFs are copyrighted (ICC) or official (Commonwealth of Massachusetts, City of Boston) and MUST NOT be committed." | P | CH-1, `security-check` | `git ls-files data/source` is empty |
| SI-5 | "DO NOT ingest `IECC:MA Stretch Code Compliance Report.pdf`. It is a compliance report for one project, not code text. The corpus label MUST say "225 CMR 22 amendments" rather than "Stretch Code", because the file holds only the front-end amendments (see the reviewer notes)." | P | The report is left out. The label is "MA Residential Stretch and Specialized Energy Code, 225 CMR 22 amendments (2023)". That keeps the required words, but it does include "Stretch", because the PDF's own title shows it is the Stretch Code. This is a conflict, recorded in DEC-14. | `test_manifest_excludes_compliance_report`, `test_corpus_labels` |
| SI-6 | Superseded by SI-44 (DEC-12). Kept word for word: "The executing agent MUST check that each URL is reachable and returns article content (PDF or server-rendered HTML) before it relies on that URL. Where a page needs JavaScript to render, leave it out and record why in `docs/technical-specification.md`." | P | Superseded: there is no fetcher and there are no URLs to check. The spec's "External APIs" section records the Municode terms finding instead. | Spec section present |
| SI-7 | Superseded by SI-44 (DEC-12). Kept word for word: "The fetcher is the only code that touches the network during ingestion. Tests use recorded responses in `api/tests/fixtures/boston/` through `respx`, never the live sites." | P | Met more strictly: ingestion touches no network at all. | `test_network_blocked_in_tests` while ingesting the fixtures |
| SI-8 | "DO NOT send `temperature`, `top_p`, `top_k`, `thinking: {"type": "disabled"}`, a prefill, or a forced `tool_choice`." | P | `app/rag/prompt.py` | `test_request_has_no_sampling_params_or_prefill` |
| SI-9 | "MUST NOT implement authentication. `get_current_user` in `api/app/deps.py` is the only identity seam." | P | D-2 | `grep -rn "X-User-Id\|x_user_id" api/app` matches only `deps.py` |
| SI-10 | "Read the exact `search_result` and citation field names from the Anthropic Python SDK types, using the `claude-api` skill or the SDK repository. DO NOT guess them." | P | Step S5 reads the installed SDK's `types` before writing `citations.py` | mypy strict passes against the SDK types, and `test_citation_mapping_uses_sdk_types` builds responses from SDK model classes |
| SI-11 | "Citation `quote` text MUST be a substring of the passage text." | P | BR-3 | `test_citation_quote_is_substring_of_passage` |
| SI-12 | "The web client (`web/src/api/client.ts`) and the MSW handlers MUST use only the generated types." | P | D-15, `client.ts`, `handlers.ts` import from `schema.d.ts` | `make contract-check`, `tsc` |
| SI-13 | "MUST NOT edit or depend at runtime on `~/r/atlas-interview-starter`. It is a pattern source only, and nothing in zoning-os may import from it or mount it." | P | Patterns copied, nothing referenced at runtime | Preservation check in section 6 |
| SI-14 | "Use the same major versions as `~/r/atlas-interview-starter` (`api/pyproject.toml`, `web/package.json`), and pin base images by digest" | P | Section 5 | Review of `pyproject.toml`, `package.json`, Dockerfiles |
| SI-15 | "use the full Ruff `select` and `ignore` lists, `mccabe max-complexity = 10`, `pylint max-args = 5` and per-file ignores exactly as given in the Python section of Atlas's `codebase_rules.md`, not the narrower set in Atlas's `api/pyproject.toml`." | P | `api/pyproject.toml` | `make lint` |
| SI-16 | TypeScript: "`strict`, `noUncheckedIndexedAccess`, `noImplicitOverride`, `noFallthroughCasesInSwitch`, `noUnusedLocals`, `noUnusedParameters`. typescript-eslint `recommendedTypeChecked` and `stylisticTypeChecked` with `projectService: true`" | P | `web/tsconfig.json`, `web/eslint.config.js` | `make lint` |
| SI-17 | "no `dangerouslySetInnerHTML`, quote highlighting built from text slices and never from HTML" | P | `utils/highlight.ts`, `Highlight.tsx` | ESLint `react/no-danger`, `highlight.test.ts` |
| SI-18 | "Don't retry 4xx responses." | P | `AppProviders.tsx` `retry` function | `AppProviders.test.tsx` "does not retry 404" |
| SI-19 | "MUST NOT commit any source PDF, fetched zoning article, `.env`, API key or embedding model weights." | P | CH-1 (`data/source/` also holds the Boston CSV), models baked only into images | `make security-check` |
| SI-20 | "MUST NOT add LangChain, LlamaIndex or a separate vector database." | P | Section 5 | `grep -iE "langchain\|llama" api/pyproject.toml` is empty |
| SI-21 | "Keep fusion in SQL." | P | D-3 | `test_sql_fusion_matches_python_fusion` |
| SI-22 | "MUST NOT call the Anthropic API or the Boston zoning sites from any test." | P | `FakeGenerator`, no fetcher, and a `conftest.py` autouse fixture that blocks non-compose sockets with `pytest-socket` style monkeypatching (no new dependency) | `test_network_blocked_in_tests` |
| SI-23 | "I want to be able to build in my local environment using Docker containers and simulate a GCP-like environment for Cloud Run." | U | D-20, `docker-compose.cloudrun.yml` | `make test-e2e-cloudrun` |
| SI-24 | "Make targets: `make up`, `make up-detached`, `make down`, `make clean`, `make logs`, `make sources`, `make fetch-boston-zoning`, `make ingest`, `make seed`, `make openapi`, `make cloudrun-up`, `make cloudrun-ingest`, `make cloudrun-down`, `make test-e2e-cloudrun`" | P | `Makefile`, without `make fetch-boston-zoning`, which is dropped with the fetcher (DEC-12) | `make -n <target>` for each remaining target |
| SI-25 | "3 to 5 real passages per corpus, each at most 400 characters" in `fixtures.json` | P | `scripts/export_fixtures.py` | `test_export_fixtures_limits` |
| SI-26 | "DO NOT put any secret in a `VITE_` variable." | P | `.env.example`, `vite.config.ts` | `grep -n "VITE_" web/src .env.example` shows only `VITE_USE_MOCKS` |
| SI-27 | "Please follow all codebase rules that I have in the Atlas interview starter project in the above directory for Python, Sonar linting, and TypeScript." | U | `codebase_rules.md`, section 8 | `make lint`, `make sonar` |
| SI-28 | "`make sonar` result is 0 issues." | P | Sonar files | `SONAR_TOKEN=${SONAR_TOKEN} make sonar` |
| SI-29 | "`README.md` follows the sections of `~/r/atlas-interview-starter/README.md`" | P | `README.md` | Heading review against Atlas |
| SI-30 | "`docs/technical-specification.md` uses the 18 sections of the default README structure" and "MUST include the RAG framework decision, the source licensing note, and the measured ingestion time and retrieval latency." | P | Step S12 | Heading review, and measured numbers present |
| SI-31 | "`SECURITY.md` maps each OWASP row to its test" | P | `SECURITY.md` | Each row names an existing test |
| SI-32 | "75% unit test framework for the full stack, the frontend and the backend" / "70% higher-level integration, attest, and API contracts" | U | The 75% figure is superseded by SI-40. `test-api` stays at 70. | `make test-api` |
| SI-33 | "This will be a monorepo." / "This is a greenfield build." | U | Section 4 layout | Repo tree |
| SI-34 | "Choose the most efficient RAG framework" | U | D-3 with no framework, as the prompt decides | Recorded in the spec |
| SI-35 | "The existing `.gitignore` in zoning-os stays, with the new entries added to it." | P | CH-1 | Section 6 preservation check |
| SI-36 | "Commit only to `claude/code-rag-mvp-a1c4e7`, and open a pull request into `main` only once `make test` and `make sonar` pass." | P | Sections 11 and 14 | PR opened after AC-1 and AC-2 |
| SI-37 | "In addition, I want to add Boston municipal zoning information so I can query that for answers." | U | `boston-zoning` corpus, NR-6 | `GET /corpora` lists `boston-zoning` |
| SI-38 | "No network in tests: the only allowed hosts are the compose services." | P | Same as SI-22 | `test_network_blocked_in_tests` |
| SI-39 | "Every rule has its own test that asserts the exact status code and error code." | P | Section 10 | Named tests per BR |
| SI-40 | "lower test coverage gate to 70% for unit and API test." | U2 | `make test-unit` `--cov-fail-under=70` with `--cov-branch`, Vitest `coverage.thresholds` `{ lines: 70, branches: 70 }`, `make test-api` `--cov-fail-under=70` | `make test-unit`, `make test-web`, `make test-api` |
| SI-41 | "confirm adding pgvector." | U2 | Section 5, D-4 | `api/pyproject.toml` |
| SI-42 | "In the future, I want to use multi-agent frameworks like langgraph or langchain. Do not implement but place in tech-spec as future milesontes." | U2 | `docs/technical-specification.md` "Future milestones" (FM-1 to FM-5). No package or code is added. | Spec section present, and the SI-20 grep is empty |
| SI-43 | "ICC is fine." | U2 | ICC excerpts allowed in `web/src/mocks/fixtures.json` within SI-25's limits | DEC-10 |
| SI-44 | "use the CSV in the downloads folder BostonMARedevelopmentAuthorityEXPORT20261008" | U2 | D-8, NR-6, `data/sources.toml` | `GET /corpora` reports `boston-zoning` with more than 0 passages |
| SI-45 | "Exclude it" (the Medford ZBA rules PDF) | U2 | NR-10 | `test_manifest_excludes_medford_rules` |
| SI-46 | "Use this link for zoning docs https://library.municode.com/ma/boston/codes/redevelopment_authority?nodeId=15398" | U2 | The export's `Url` column holds this code's node links, and each Boston citation links to its node. No automated access to the site (DEC-12). | `test_csv_citation_carries_source_url` |
| SI-47 | "another future milestone is to enable websearch within the app" | U2 | `docs/technical-specification.md` Future milestones, FM-5. No web search tool is sent in MVP requests. | Spec section present, and `test_request_has_no_sampling_params_or_prefill` also asserts that `tools` is absent |

Source U2 is the user's review messages of 2026-11-04, given after the first version of this plan.

SI-22 notes that `pytest-socket` itself is not added. The guard is a small autouse fixture patching `socket.socket.connect` to allow only `db`, `localhost` and the resolved compose hosts.

## 8. Rules Verification

Rules source: `~/r/atlas-interview-starter/codebase_rules.md`, at the user's request (SI-27). It is equivalent to the codebase-rules baseline (`~/.claude/skills/codebase-rules/references/rules/core.md`, `python.md`, `fastapi.md`, `pydantic.md`, `sqlalchemy.md`, `alembic.md`, `pytest.md`, `typescript.md`, `react.md`, `react-router.md`, `tanstack-query.md`, `vite.md`, `vitest.md`, `playwright.md`, `postgres.md`, `docker.md`, `security.md` and `sonar.md`). zoning-os has no rules file today. This work creates `codebase_rules.md` as the prompt requires, which is a prompt deliverable, not a rule change made by planning.

Commands that must pass: `make lint` (Ruff check and format, mypy strict, `alembic check`, ESLint, Prettier, `tsc`), `make audit`, `make security-check`, `make contract-check`, `make fixtures-check`, `make test-unit`, `make test-web`, `make test-api`, `make test-e2e`, `make test-e2e-cloudrun` and `make sonar`.

### Custom rules

The custom rules are Atlas's project rules (the user named Atlas as the rule source) and Atlas's `SECURITY.md` deviations. zoning-os itself has no `CLAUDE.md`, `CONTRIBUTING.md` or `SECURITY.md`.

| ID | Rule and source | Intent as applied here | Status | How it's met, or why it isn't applied |
| --- | --- | --- | --- | --- |
| CR-1 | Tools run through `make` in containers (Atlas project rules, "Commands") | Every check is reproducible with only Docker | Applied | Makefile with `$(COMPOSE) exec -T`, SI-24 |
| CR-2 | "Where things live" table (Atlas) | Each config has one known home | Applied | The same homes: `api/pyproject.toml`, `web/eslint.config.js`, the Makefile for gates, Sonar files |
| CR-3 | Simulated login: identity is `X-User-Id`, the API refuses to start unless `APP_ENV=local`, `/docs` only in local, `get_current_user` is the seam (Atlas) | Simulated login can't leak into a real deployment | Applied, adapted | `APP_ENV` allows `local` or `cloudrun-local` for the Cloud Run simulation, as the prompt says. `/docs` is local only. NR-7. |
| CR-4 | Enrollment rules (Atlas) | Atlas domain | Doesn't affect this work | Different domain |
| CR-5 | Waitlist rules (Atlas) | Atlas domain | Doesn't affect this work | Different domain |
| CR-6 | Limits: 30 writes per minute, 64 KB body, 100 per page, Idempotency-Key (Atlas) | Abuse controls on writes | Applied with the prompt's figures | BR-7: 10 answers and 60 searches per minute, 16 KB, 100 per page. No Idempotency-Key, because `/answers` creates only a history row and a duplicate is harmless (DEC-3). |
| CR-7 | Database constraints back the rules (Atlas) | Data integrity in the database | Applied | Section 3 constraints |
| CR-8 | IDs and access: UUIDv7, scoped repositories, 404 for another's resource (Atlas) | Ownership enforced in the data layer | Applied | D-13, BR-9 |
| CR-9 | Events and audit: outbox, idempotent handlers (Atlas) | Reliable events | Doesn't affect this work | No events in the prompt. `ingestion_runs` and `questions` are the records. |
| CR-10 | Headers on every response (Atlas) | Misconfiguration defence | Applied | NR-8 |
| CR-11 | CSP has one value mirrored in Vite, changed together, includes `frame-ancestors 'none'` (Atlas, TD-5) | One home for the CSP | Applied, improved | D-18 removes the mirror for web headers. The API's JSON CSP is separate by design. |
| CR-12 | CORS only `WEB_ORIGIN`, explicit methods and headers, no credentials (Atlas) | Restrict origins | Applied | `main.py` |
| CR-13 | Styling: CSS modules only, `style` banned (Atlas) | No inline styles under the CSP | Applied | `react/forbid-dom-props` |
| CR-14 | Free text is length-limited and stored as plain text (Atlas) | Abuse and XSS | Applied | BR-6, React escaping |
| CR-15 | Client IP logged only on 401 and 429 (Atlas, `SECURITY.md` deviation) | Minimal personal data | Applied | `logging_config.py`, `test_ip_logged_only_on_401_429` |
| CR-16 | Held back: ESLint 9, TypeScript 6, Postgres 16 (Atlas) | Avoid breaking upgrades | Applied for ESLint and TypeScript. Not applied for Postgres 16. | It conflicts with a prompt directive (Postgres 17), and the hold's reason (existing data) doesn't exist here. DEC-17. |
| CR-17 | Out of scope for now: cloud deployment and CI (Atlas) | Keep it local | Applied | Cloud Run is simulated locally only, and there's no CI |
| CR-18 | Known-gaps list (Atlas) | New code meets the rules | Applied | See "Known gaps that affect this work" |

### Rules inferred from the codebase

| Convention | Evidence | How this work follows it |
| --- | --- | --- |
| Compose services named `db`, `api`, `web`, `e2e`, with an `e2e` profile | Atlas `docker-compose.python.yml` | Same names and profiles |
| Seed and mock fixtures must match, checked by `cmp` | Atlas `Makefile` `fixtures-check` | Adapted: `fixtures-check` type-checks the fixtures against `schema.d.ts` and re-runs the export in a dry-run diff mode |
| Comments state the reason for a decision, as in `deps.py`'s "The one auth seam" docstring | Atlas `api/app/deps.py:44` | Same style |

### General rules that apply

| Rule | Source | How this work complies |
| --- | --- | --- |
| Complexity at most 10 (C901), cognitive at most 15 (S3776), at most 5 arguments | Principles | `AnswerService.answer` is split into `_retrieve`, `_generate` and `_persist`. Settings objects are passed rather than many arguments. |
| One home per business rule and limit | Principles | `RRF_K`, `CANDIDATES`, `MIN_RRF_SCORE`, `ANSWER_NOTICE` and the rate limits each live in one module |
| Generate shared contracts from one source | Principles | D-15 |
| `async` throughout, no blocking I/O | Python, FastAPI | `asyncio.to_thread` for fastembed and pypdfium2. The `security-check` grep is extended to `time.sleep\|requests`. |
| `lifespan`, `Annotated` dependencies, response models, global handlers | FastAPI | `main.py`, `deps.py` |
| `extra="forbid"`, `Field` limits, `SecretStr` | Pydantic | `schemas/`, `config.py` |
| `expire_on_commit=False`, bound parameters, naming convention | SQLAlchemy | `main.py` session factory, `models.py` |
| Reviewed migrations, `downgrade`, `alembic check` | Alembic | `0001_initial.py`, `make lint` |
| PT style, parametrize, `--strict-markers`, real database for constraints | pytest | `api/tests/` |
| No `any`, handle promises, `--max-warnings=0` | TypeScript | ESLint config |
| Pure components, stable keys, error boundary, no `dangerouslySetInnerHTML` | React | Components |
| Keys include variables, no 4xx retry, invalidate on success | TanStack Query | D-16. A successful `/answers` invalidates `["questions"]`. |
| No secrets in `VITE_`, build served in production | Vite | SI-26, the nginx runtime |
| Role queries, MSW on unhandled errors, `restoreMocks` | Vitest | `setup.ts`, `vite.config.ts` |
| `getByRole`, auto-retrying `expect`, no `waitForTimeout` | Playwright | `e2e/tests/` |
| `timestamptz`, `text`, identity keys | PostgreSQL | Section 3 |
| Non-root, multi-stage, pinned digests, 127.0.0.1, health checks | Docker | Dockerfiles, compose |
| OWASP Top 10:2025 table | Security | Section 9 |

### Known gaps that affect this work

These are Atlas gaps that new code must not repeat. None blocks this work.

| Gap | Effect on this work | Handling |
| --- | --- | --- |
| Narrower Ruff set in Atlas's `pyproject.toml` | Must not be copied | New code meets the rule (SI-15) |
| Missing TypeScript flags and type-checked lint | Must not be copied | New code meets the rule (SI-16) |
| S8414 middleware order | Must not be repeated | D-19 |
| Ports on all interfaces | Must not be repeated | Ports on 127.0.0.1 |
| Dev-only images with `--reload` | Must not be repeated | Multi-stage `runtime` targets |
| No `alembic check` | Must not be repeated | In `make lint` |
| No `restoreMocks` | Must not be repeated | In `vite.config.ts` |
| `String(n)` columns | Must not be repeated | `text` columns |
| No CI | Gates aren't enforced automatically | Open as an accepted limit (CR-17). The implementer runs `make test` and `make sonar` before the PR. |

### Ruff

| Level | Applies to | Command | Baseline today | Requirement |
| --- | --- | --- | --- | --- |
| Repo configuration | Whole project | `docker compose exec -T api ruff check .` and `ruff format --check .` (through `make lint`) | Not runnable, because zoning-os has no Python and no Ruff configuration at `90ef901` | Passes |
| Target rule set | Each Python file created | `ruff check <files> --select E,W,F,I,UP,RUF,B,C4,SIM,RET,PERF,C90,PLE,PLW,PLR0913,N,ARG,T20,PTH,LOG,G,DTZ,S,ASYNC,FAST,PT,TRY --ignore E501,TRY003 --no-fix --statistics` | 0 files, so there are 0 findings by construction (2026-11-04, `90ef901`). Nothing was run. | No findings. The repo configuration equals the target set, so both levels pass with one command. |

### Sonar quality gate

Sonar isn't set up in zoning-os today: there's no `sonar-project.properties` and no CI. Checked by listing the repo at `90ef901`. The prompt asks for it, so step S1 adds `sonar-project.properties`, `docker-compose.sonar.yml` and `scripts/sonar_scan.sh`, and from then on `SONAR_TOKEN=${SONAR_TOKEN} make sonar` measures the gate locally. It must pass before the PR (SI-36).

| Condition on new code | Requirement | How it's checked | What that check can't catch |
| --- | --- | --- | --- |
| New issues | None | `make sonar` (`sonar.qualitygate.wait=true`) | Nothing, once the scanner runs |
| Security hotspots | All reviewed | `make sonar`, with hotspots reviewed in the local UI and each one's reason recorded in `SECURITY.md` | A reviewer must judge each hotspot |
| Coverage | At least 80% | `make sonar` using `.sonar-reports/coverage.xml` (unit plus API combined) and `lcov.info` | Test quality. The mutation check in section 10 covers that. |
| Duplicated lines | At most 3% | `make sonar` | Nothing |
| S3776 cognitive complexity | At most 15 | `make sonar`. Ruff C901 is the local early check. | C901 doesn't penalize nesting |
| S1192 duplicated strings | Constants for values used 3 or more times | `make sonar` | Nothing |
| S8414 middleware order | No finding | `make sonar` | Nothing |
| S9383 unhandled promises | No finding | `make sonar`, plus ESLint `no-floating-promises` | Nothing |

Note: the user's unit and API gates are 70% (SI-40), but Sonar's 80% on new code is measured across the combined reports, so overall coverage must exceed 80% for AC-2.

## 9. Security

| Concern | Risk in this work | Control | Proof |
| --- | --- | --- | --- |
| A01 Access control | History leakage, admin routes | BR-9 repository scoping, BR-10 `AdminDep`, 404 for another user's question | `test_other_users_question_returns_404`, `test_admin_route_forbidden_for_employee` |
| A02 Misconfiguration | Simulated login exposed, `/docs` exposed, CORS | NR-7 startup guard, `/docs` local only, CORS restricted, headers on every response | `test_api_refuses_to_start_outside_local`, `test_docs_disabled_when_not_local`, `test_security_headers_on_every_response`, `test_cors_rejects_other_origin` |
| A03 Supply chain | Many new dependencies and images | Lock files, pinned digests, `pip-audit --strict`, `npm audit --audit-level=high`, Dependabot | `make audit` |
| A04 Secrets | Anthropic key | `SecretStr`, read through `secrets_dir`, `.env` gitignored, never `VITE_`, never logged | `test_settings_repr_hides_key`, `make security-check` |
| A05 Injection | SQL from queries, prompt injection from code text, log forging | Bound parameters and `websearch_to_tsquery(:q)`, BR-8, control characters stripped from logs | `test_search_sql_injection_payload_is_inert`, `test_passage_injection_text_stays_in_search_result_block`, `test_json_formatter_strips_control_chars` |
| A05 XSS | Passage text rendered in the UI | React escaping, `Highlight` built from slices, no `dangerouslySetInnerHTML` | `Highlight.test.tsx` renders `<script>` as text |
| A06 Abuse | LLM cost, big bodies | BR-7 rate limits, 16 KB cap, pagination | `test_answers_rate_limited_after_10`, `test_body_over_16kb_returns_413` |
| A07 Authentication | No real authentication | One seam, 401 on missing or unknown identity, a "Local development only" banner | `test_unknown_user_401` |
| A08 Data integrity | Half-ingested documents | BR-5 atomic swap, database constraints | `test_changed_file_replaced_atomically` |
| A09 Logging | Question text or keys in logs | JSON logs with a request id. Questions logged only at DEBUG. The IP only on 401 and 429. | `test_question_not_logged_at_info`, `test_ip_logged_only_on_401_429` |
| A10 Exceptional conditions | Anthropic outages | NR-4 mapping, generic 500 with a request id | `test_anthropic_errors_map_to_status`, `test_unexpected_error_returns_generic_500_with_request_id` |
| Untrusted CSV | Oversized fields, formula prefixes, bad encoding in the export | `csv.field_size_limit`, UTF-8 only, sha256 pinned in the manifest, content stored and rendered as plain text | `test_csv_export_rejects_bad_header`, `test_csv_content_kept_as_text` |
| Source terms | Municode TOU §8 restricts retrieval-augmented use of exported Authority Data without written consent | Accepted by the user for now (DEC-16). The export is never committed, and the README and spec record its origin. | Review |
| Data sent to a third party | Passages sent to Anthropic | Only retrieved passages and the question are sent, documented in `SECURITY.md` and the README | Review |
| Copyright | ICC text in fixtures | At most 400 characters and 5 per corpus (SI-25), PDFs never committed | `test_export_fixtures_limits` |

## 10. Test Coverage

| Tier | Coverage gate | New or changed tests | Location | Command |
| --- | --- | --- | --- | --- |
| Backend unit | At least 70% lines and branches | Chunker, fusion, prompt, citations, generators, error mapping, CSV loader, manifest, settings, logging, middleware, startup guard | `api/tests/unit/` | `make test-unit` |
| Frontend unit and component | At least 70% lines and branches | Every screen and component, including all states, the switcher, citation panel, highlight, retry policy and admin link visibility | `web/src/**/*.test.tsx` | `make test-web` |
| Integration | At least 70% lines, together with contract | All routes against pgvector, BR-1 to BR-10 with exact status and error codes, ingestion idempotency and concurrency, retrieval ranking | `api/tests/api/` | `make test-api` |
| Contract | 0 failures and no diff | Schemathesis over every route with `FakeGenerator` and a seeded user header, plus the OpenAPI and TypeScript drift check | `api/tests/contract/`, `Makefile` | `make test-api`, `make contract-check` |
| End-to-end | 100% of UF-1 to UF-4 | Four specs, run against the dev stack and the cloudrun stack | `e2e/tests/` | `make test-e2e`, `make test-e2e-cloudrun` |
| Sonar new code | At least 80% combined | Not applicable | Not applicable | `make sonar` |

Coverage by ID: every BR, NR and edge-case row in section 4 names its test, and every SI in section 7 names its proof. New modules are all net-new, so the rule's 90% for new modules is a goal stated in the spec but not a gate, because the user set 70% for every tier (SI-40) and Sonar's 80% applies. Feature flags: none (DEC-1), so there are no on/off runs.

**Mutation check:** in a scratch copy, remove each of these guards in turn and confirm that the named test fails, then record the results in `docs/technical-specification.md`:

- `validate_citations`' membership check (BR-1)
- the sha256 skip and the transaction (BR-5)
- the `user_id` filter in `QuestionRepository.get_for_user` (BR-9)
- `AdminDep` on the admin router (BR-10)

**Rules:** no `skip`, `xfail` or `.only`, and no lowered gates. Tests use `EMBEDDER=stub` and `GENERATOR=fake`, and the network guard is active (SI-22).

## 11. Implementation Sequence

| Step | Work | Depends on | Done when |
| --- | --- | --- | --- |
| S1 | Repo skeleton: `.gitignore` additions (CH-1), `Makefile`, `docker-compose.yml`, `.env.example`, `db/init`, `api/pyproject.toml` and `uv.lock`, `api/Dockerfile` (`dev` stage), `api/app/main.py` with health only, `web/` Vite skeleton with configs, Sonar files, `.pre-commit-config.yaml`, Dependabot, `codebase_rules.md` | None | `make up` serves health and an empty web shell, and `make lint` passes |
| S2 | Settings, logging, errors, middleware (headers, body size, JSON only, CORS order), startup guard, rate limiter | S1 | Unit tests for NR-7, NR-8, D-14 and D-22 pass |
| S3 | Models, `0001_initial` migration, `migrate` service, seed users, `deps.py` identity and `AdminDep`, `/users` and `/me` | S2 | `alembic check` passes, and the 401 and 403 tests pass |
| S4 | Ingestion: manifest (`tomllib`), `copy_sources.py`, `LocalSourceStore`, PDF extraction, the Boston CSV loader, chunker, embedder, `IngestionService`, `ingestion_runs`, test PDFs and the test CSV | S3 | `make sources && make ingest` loads all four corpora, a second run is a no-op, and the BR-5 tests pass |
| S5 | Retrieval SQL, fusion, `/search`, `/corpora`, `/documents`, pages, `/passages`. Read the `anthropic` SDK types for `search_result` and citations (SI-10). Then the generator protocol, `FakeGenerator`, `AnthropicGenerator`, prompt builder, citation validation, `/answers`, `/questions`, `/admin/ingestion-runs` | S4 | BR-1 to BR-10 and NR-1 to NR-5 tests pass, and the manual ceiling-height check with a real key returns an R305 citation |
| S6 | OpenAPI dump, `openapi-typescript`, `contract-check`, Schemathesis tier | S5 | `make contract-check` and `make test-api` pass at 70% or more |
| S7 | Boston corpus check: ingest the real CSV and spot-check 10 Boston sections against their Municode links by hand. Record the skipped `NodeId` values and the missing articles in the spec. | S4 | NR-6 and NR-10 tests pass, and `boston-zoning` has more than 0 passages |
| S8 | Frontend: client, session, header, switcher, all screens and states (citations from `boston-zoning` show the Municode link), MSW handlers, `export_fixtures.py`, `fixtures-check` | S6 | `make test-web` passes at 70% or more, `make fixtures-check` passes, and mock mode works |
| S9 | E2E specs against the dev stack | S8 | `make test-e2e` passes all four flows |
| S10 | Cloud Run simulation: `runtime` Dockerfile stages, nginx config, `docker-compose.cloudrun.yml`, fake GCS seeding, `GcsSourceStore`, `cloudrun-*` targets, Knative manifests | S9 | `make cloudrun-up`, `make cloudrun-ingest` and `make test-e2e-cloudrun` pass |
| S11 | `make security-check`, `make audit`, Sonar scan and fixes, mutation check | S10 | `make test` and `make sonar` exit 0 |
| S12 | README, `docs/technical-specification.md` (with the measured performance, the Boston coverage gaps and the Future milestones FM-1 to FM-5), `SECURITY.md`, diagrams | S11 | Documentation acceptance criteria are met |
| S13 | Merge `origin/main` if it moved, rerun `make test` and `make sonar`, open the PR into `main` | S12 | PR open, with test results in the body |

Commit after each step, pushing to `claude/code-rag-mvp-a1c4e7`.

## 12. Decisions and Open Questions

### Decisions

| ID | Decision | Options considered | Chosen by | Reason |
| --- | --- | --- | --- | --- |
| DEC-1 | No feature flags. A full exemption from the planning standard. | Flag the risky parts (`GENERATOR`, the fetcher), flag every feature, no flags | User, 2026-11-04 | Greenfield, with no existing behaviour to protect. To restore, add `GENERATOR` as a default-off flag. |
| DEC-2 | `data/sources.toml` read with `tomllib`, instead of `data/sources.yaml` | TOML with stdlib, add PyYAML | User, 2026-11-04 | No new dependency |
| DEC-3 | No `Idempotency-Key` on `/answers` | Require it, as Atlas does on writes; skip it | Plan | A duplicate submission creates only a second history row, and the rate limit bounds cost. A reviewer can restore it if double charges matter. |
| DEC-4 | `slowapi` for rate limits | `slowapi` (Atlas), a custom token bucket | Plan, following Atlas | An existing pattern, and the prompt says to copy Atlas's shape |
| DEC-5 | Separate `routers/passages.py` | Fold it into `documents.py` | Plan | One router per resource, matching the INTERFACES table |
| DEC-6 | Compose secret file `.secrets/anthropic_api_key` (gitignored) | An environment variable in the cloudrun stack | Plan | Simulates Secret Manager file mounts, as the prompt requires |
| DEC-7 | `web/src/utils/` rather than `web/src/lib/` | Un-ignore `lib/` | Plan | SI-35 keeps `.gitignore` lines |
| DEC-8 | No RAG framework | LangChain, LlamaIndex, plain pgvector | Prompt (SI-20, SI-34) | Recorded in the prompt's RAG framework decision. LangGraph and LangChain come back only as future milestones (DEC-15). |
| DEC-9 | Add the `pgvector` Python package | `pgvector`, a hand-written `UserDefinedType` | User, 2026-11-04 (SI-41) | The official binding |
| DEC-10 | ICC excerpts allowed in mock fixtures | Real excerpts, synthetic text | User, 2026-11-04 (SI-43) | Mock mode shows real data, within SI-25's limits |
| DEC-11 | Unit gates at 70% for backend and frontend, API at 70% | 75% (prompt), 70% | User, 2026-11-04 (SI-40) | User direction. Sonar's 80% on new code still applies. |
| DEC-12 | Boston zoning from the CSV export, with the fetcher removed | Fetch from Municode, get PDFs from the City, request consent from CivicPlus, defer | User, 2026-11-04 (SI-44) | The user supplied the export. Municode needs JavaScript, and its terms restrict automated access, so nothing is fetched. |
| DEC-13 | Exclude the Medford ZBA rules PDF | Exclude, separate `medford-zba` corpus | User, 2026-11-04 (SI-45) | It isn't Boston law |
| DEC-14 | `ma-225cmr22` label is "MA Residential Stretch and Specialized Energy Code, 225 CMR 22 amendments (2023)" | Prompt wording without "Stretch", the PDF title | Plan. It conflicts with SI-5's "rather than 'Stretch Code'". | SI-5 rested on the prompt's guess that the file wasn't the Stretch Code. The PDF's own title shows that it is. The label still says "225 CMR 22 amendments", and the corpus does not include the base 2021 IECC. To restore SI-5 exactly, use "MA Energy Code, 225 CMR 22 amendments". |
| DEC-16 | Use the Municode CSV export despite CivicPlus TOU §8 | Use it now, get consent first, source the text from the City | User, 2026-11-04 ("use the csv it is fine for now") | User direction. Revisit before any wider rollout, and replace it with City-sourced text if consent isn't obtained. |
| DEC-17 | Postgres 17 (`pgvector/pgvector:pg17`) | Atlas's held-back 16, or 17 | User, 2026-11-04 ("use postgres 17") | Atlas's hold protects existing data, and this repo has none. Cloud SQL supports 17. CR-16 is not applied for Postgres only. |
| DEC-18 | Ingest the Boston CSV as it is, gaps included | Wait for a fuller export, ingest now | User, 2026-11-04 ("use whatever information we have for now") | Articles 1 to 39 are loaded. Skipped and truncated rows are recorded on the ingestion run and documented in the README and spec, and questions they would answer return `insufficient_evidence`. A fuller export later is a re-ingest, with no code change. |
| DEC-19 | Python 3.14 instead of Atlas's 3.15 | 3.15 with a different embedder, 3.14 | Implementation, 2026-11-05 | onnxruntime, which fastembed needs, has no Python 3.15 wheels. uuid7 is in the stdlib from 3.14. |
| DEC-20 | Dev ports 4100 (API), 3100 (web) and 5434 (DB) instead of 4000, 3001 and 5433 | Stop Atlas's containers, move the ports | Implementation, 2026-11-05 | atlas-interview-starter was running on 4000 and 3001. Ports are overridable with `API_HOST_PORT` and `WEB_HOST_PORT`. |
| DEC-21 | The evidence gate is cosine similarity of at least 0.65 or keyword coverage of at least 60%, instead of `MIN_RRF_SCORE` | RRF score threshold, similarity only | Implementation, 2026-11-05 | RRF depends only on rank, so an off-topic question still has a first place. On the real corpus, "capital of France" was answered because "capital" matched "capitalized". Measured similarities: on-topic 0.74 to 0.84, off-topic 0.51 to 0.59. |
| DEC-22 | The keyword list ORs `plainto_tsquery` terms instead of using `websearch_to_tsquery` | websearch (AND), OR'd plain terms | Implementation, 2026-11-05 | ANDing every term of a natural-language question found almost nothing |
| DEC-23 | openapi-typescript lives in `web/tools/openapi` with TypeScript 5 | Downgrade web to TypeScript 5, a separate tool package | Implementation, 2026-11-05 | openapi-typescript 7 accepts only TypeScript 5. The app keeps TypeScript 6. |
| DEC-24 | E2E tests use `api/tests/fixtures/` and a separate Compose project (`zoning-os-e2e`), instead of `e2e/fixtures/pdfs/` | Copy the fixtures, share them | Implementation, 2026-11-05 | One synthetic corpus, and the dev database is never touched |
| DEC-25 | The web image uses Atlas's `node:26-slim` pin | node 24 | Implementation, 2026-11-05 | Same digest as atlas-interview-starter. Its Dockerfile comment says 24, but the pin is 26. |
| DEC-26 | `--force` on the ingestion job, and skipping by sha256 before parsing | Always prepare, then skip | Implementation, 2026-11-05 | An unchanged re-run took the full 40 minutes before the check moved. Chunker changes need `--force`. |
| DEC-15 | LangGraph, LangChain and in-app web search as documented future milestones only | Build now, document only | User, 2026-11-04 (SI-42, SI-47) | The spec lists FM-1 to FM-5: FM-1 a LangGraph state graph that wraps `RetrievalService` and the `Generator` protocol as nodes, FM-2 a per-corpus router agent, FM-3 a citation-verifier agent re-checking BR-1 and BR-3, FM-4 multi-turn chat with conversation memory, and FM-5 web search inside the app (SI-47). FM-5 would use the Anthropic server-side web search tool, limited by `allowed_domains` to official sources such as `mass.gov` and `boston.gov`. Web results would be labelled and cited apart from the indexed codes, and BR-1 would be extended so a web citation can never stand in for a code citation. Sites whose terms forbid this use, such as Municode under DEC-12, would be excluded. Each names the seam it plugs into and the tests it would need, and all keep BR-1 to BR-10. |

### Open questions

None. All questions were answered by the user on 2026-11-04 (DEC-9 to DEC-18).

## 13. Risks

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| The IRC or IBC is partly scanned, with no text layer | Low, because every page except each cover was checked on 2026-11-04 | High: answers miss sections | `empty_pages` reported on the admin screen. OCR becomes a follow-up. |
| Section regexes miss headings in the PDF layout | Medium | Medium: wrong `section_id` | Parametrized chunker tests on synthetic PDFs, plus a manual spot check of 10 sections per corpus recorded in the spec |
| The Boston export is incomplete: Articles 1 to 39 only, plus 6 truncated rows | Certain | Medium: neighborhood-district and Article 80 questions return `insufficient_evidence` | DEC-18, skipped-node reporting, and the gaps documented in the README and spec |
| Using the Municode export breaches the CivicPlus terms | Medium | High: legal and contractual exposure | Accepted by the user for now (DEC-16). Keep the export out of git, and replace it with City-sourced text if consent isn't available. |
| Anthropic SDK citation field names differ from expectations | Medium | Medium | SI-10, mypy strict against the SDK types |
| Ingest time exceeds 30 minutes on CPU | Medium | Low | Batch size 64. Measure and record it. The prompt's target is a goal, measured rather than gated. |
| Sonar's 80% combined coverage is not reached | Medium | Medium: blocks the PR | Unit and API tiers together. Track the coverage summary from S5 onward. |
| Image size with the baked model and ONNX runtime | Medium | Low | `runtime` stage has no build tools. Record the size. |
| Prompt injection inside code or zoning text | Low | Medium | BR-8, and the system prompt treats results as data |
| Copyright exposure from fixtures | Low | Medium | SI-25 limits, approved by the user (DEC-10) |

## 14. Acceptance Criteria

1. AC-1: `make test` exits 0. This covers `lint` (including `alembic check`), `audit`, `security-check`, `contract-check`, `fixtures-check`, `test-unit` (at least 70% lines and branches), `test-web` (at least 70% lines and branches), `test-api` (at least 70% lines) and `test-e2e`.
2. AC-2: `SONAR_TOKEN=${SONAR_TOKEN} make sonar` passes the Sonar way gate with 0 issues, all hotspots reviewed, at least 80% coverage on new code, and at most 3% duplication.
3. AC-3: on a clean clone, `make up` makes `curl -sf http://localhost:4000/api/v1/health` return `{"status":"ok"}`, and http://localhost:3001 shows the user switcher.
4. AC-4: `make sources && make ingest` makes `GET /api/v1/corpora` report four corpora with `status: "ready"`, at least 1 document and more than 0 passages each. A second `make ingest` changes no rows, which is checked by comparing `SELECT count(*), max(ingested_at)` before and after.
5. AC-5: with `GENERATOR=anthropic` and a key, the ceiling-height question with IRC returns `answered` with an `irc-2021` citation whose `section_id` starts with `R305`.
6. AC-6: "What is the capital of France?" returns HTTP 200 with `insufficient_evidence` and no `answer_text`.
7. AC-7: `make cloudrun-up`, `make cloudrun-ingest` (reading from the GCS emulator) and `make test-e2e-cloudrun` pass, and `docker inspect` shows `ReadonlyRootfs: true` and a non-root user for `api` and `web`.
8. AC-8: `git ls-files data/source .env .secrets` prints nothing, and no file under 1 MB in the repo contains more than 400 characters of IBC or IRC text outside `web/src/mocks/fixtures.json`.
9. AC-9: every directive SI-1 to SI-47 in section 7 has its proof passing or recorded, and each superseded directive names what replaced it.
10. AC-10: both Ruff levels report 0 findings on all Python files, which is `make lint` with the target set equal to the configuration.
11. AC-11: every custom rule in section 8 is met as its status says. DEC-17 and DEC-18 are applied as recorded.
12. AC-12: the mutation check results for BR-1, BR-5, BR-9 and BR-10 are recorded in `docs/technical-specification.md`.
13. AC-13: `README.md`, `codebase_rules.md`, `SECURITY.md` and `docs/technical-specification.md` exist with the required sections. The spec records the measured ingestion time and `/search` p95, the Boston export's gaps, and Future milestones FM-1 to FM-5.
15. AC-15: `GET /api/v1/corpora` lists no document from `ZONING BOA RULES REGS Amended.pdf`. A Boston citation's link opens its `library.municode.com` node URL.
14. AC-14: there are no feature flags to test (DEC-1), and no compatibility tests apply (no refactor).
