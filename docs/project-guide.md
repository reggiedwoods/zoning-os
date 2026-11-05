# zoning-os: Project Guide

| | |
| --- | --- |
| **Verdict** | **Merge with follow-ups, once `make sonar` passes.** It's complete for local development with the offline generator, but not ready for production: login is simulated, and Claude itself was never called. |
| **Assessed** | `reggiedwoods/zoning-os`, branch `claude/code-rag-mvp-a1c4e7`, commit `911754670c8af7abfa3294eeb7d038bd9d8b931e`, 0 uncommitted files |
| **Branch ID** | a1c4e7, from `claude/code-rag-mvp-a1c4e7` |
| **Run ID** | guide-a1c4e7-20261105T110547EST |
| **Prepared** | 2026-11-05T11:05:47-05:00 EST |

## Contents

<!-- toc -->
- [1. Executive Summary](#1-executive-summary)
- [2. Sources Compared](#2-sources-compared)
- [3. Completion Summary](#3-completion-summary)
- [4. What Was Completed](#4-what-was-completed)
- [5. Requirements Traceability](#5-requirements-traceability)
  - [Prompt success criteria](#prompt-success-criteria)
  - [Business rules](#business-rules)
  - [Plan rules](#plan-rules)
  - [Plan acceptance criteria](#plan-acceptance-criteria)
  - [Plan directives](#plan-directives)
- [6. Code Changes](#6-code-changes)
  - [Uncommitted work](#uncommitted-work)
  - [Planned but not changed, or changed but not planned](#planned-but-not-changed-or-changed-but-not-planned)
- [7. Deviations](#7-deviations)
- [8. Documentation Discrepancies](#8-documentation-discrepancies)
- [9. Verification Results](#9-verification-results)
  - [Not re-run](#not-re-run)
- [10. Remaining Work](#10-remaining-work)
- [11. Risks](#11-risks)
- [12. Development Guide](#12-development-guide)
- [13. What Needs Human Validation](#13-what-needs-human-validation)
<!-- /toc -->

## 1. Executive Summary

**Asked for:** a greenfield monorepo (FastAPI and React with Vite) that answers employees' questions from the 2021 IBC, the 2021 IRC, the Massachusetts energy code and Boston zoning, with cited answers. It should run in Docker, simulate Cloud Run, mock login, and meet 70% unit and 70% API and contract test gates.

**Delivered:** all of that, running locally on the real corpora:

- 11,460 passages from the four sources.
- Citations checked against the retrieved text.
- An offline generator.
- Both Compose stacks, with every test tier passing at the assessed commit.

**Largest gaps:**

1. The Sonar quality gate was never run, because it needs a token.
2. The Claude path is tested only against a hand-made fake client.
3. Five behaviours the plan named have no test.
4. One frontend test fails intermittently under load.
5. The Boston export covers Articles 1 to 39 only.

**Next action:** run `SONAR_TOKEN=<token> make sonar`, fix what it reports, then open the pull request into `main`.

## 2. Sources Compared

| Input | Location | Version or date | Status |
| --- | --- | --- | --- |
| Technical specification | `docs/technical-specification.md` | Commit `f1ad01e`, 2026-11-05 | Found. Written by the implementation run, so it is a record of the build rather than an independent spec. Its claims were re-checked below. |
| README | `README.md`, plus `SECURITY.md` and `codebase_rules.md` | Commit `f1ad01e` | Found |
| Structured prompt | `.agentic-pdlc/code-rag-mvp-prompt-a1c4e7-20261104T215452EST.md` in the user's clone | Run `prompt-a1c4e7-20261104T215452EST` | Found. **`.agentic-pdlc/` is gitignored**, so reviewers of the pull request won't have it. The plan's section 7 quotes its directives. |
| Agent action plan | `docs/agent-action-plan.md` | Last changed in `9117546` (DEC-19 to DEC-26 added after implementation) | Found |
| Code changes | `git log 021d872..HEAD` | 17 commits, 209 files, +23,222 lines | Found. `021d872` is the plan's last commit before implementation. |

The user's chat directives after the plan (coverage at 70%, pgvector, ICC excerpts, LangGraph and web-search milestones, the Municode CSV, excluding the Medford PDF, Postgres 17) are captured in the plan as SI-40 to SI-47 and DEC-9 to DEC-18. They were compared through the plan.

## 3. Completion Summary

| Source of requirements | Total | Complete | Partial | Not started | Deviates |
| --- | --- | --- | --- | --- | --- |
| Prompt success criteria (SC-1 to SC-9) | 9 | 5 | 2 | 1 | 1 |
| Business rules (BR-1 to BR-10) | 10 | 10 | 0 | 0 | 0 |
| Plan rules (NR-1 to NR-10) | 10 | 8 | 1 | 0 | 1 |
| Plan acceptance criteria (AC-1 to AC-15) | 15 | 9 | 4 | 1 | 1 |
| Plan directives (SI-1 to SI-47) | 47 | 36 | 4 | 1 | 6 |

Deviating directives are SI-5 and SI-14 (implementer's calls), plus SI-6, SI-7, SI-24 (in part) and SI-32, which the user later replaced. Each row in section 5 notes what replaced it.

## 4. What Was Completed

| Area | Delivered | Evidence | Evidence level |
| --- | --- | --- | --- |
| Ingestion | PDF extraction with pypdfium2, the Municode CSV loader, section-aware chunking with header removal, local embeddings, and a sha256 skip with `--force` | `api/app/services/ingestion.py:137` `record_skipped`, `:175` advisory lock. A real-data re-run changed no rows (count 4 documents and 11,460 passages before and after, in 10.7 s). | Verified |
| Retrieval | One SQL statement fusing vector, keyword and exact-section lists. The evidence gate is similarity of at least 0.65 or keyword coverage of at least 60%. | `api/app/services/retrieval.py:31`, `:157`. On the real corpus, "capital of France" and "World Series" return `insufficient_evidence`, and the ceiling-height question cites `IRC 2021 §R305.1, p. 100`. | Verified |
| Answers | `search_result` request, citation validation, notice, history | `api/app/rag/citations.py:23`, `api/app/services/answers.py:19`, `:63`, `:69` | Verified (fake generator) |
| Claude integration | `AnthropicGenerator` with fallbacks, a cached system prompt and error mapping | `api/app/generation/anthropic_generator.py`, and `test_anthropic_errors_map_to_status` against a fake client | Claimed for the live API. Not checked: no key was available. |
| API and contract | 12 operations, the error envelope, a committed `openapi.json`, generated TypeScript types | `make contract-check` passes. The Schemathesis test covers 12 operations. | Verified |
| Web app | Ask, Search, Library, page viewer, History and Ingestion screens, a citation panel with highlighting, mock mode | 35 Vitest tests and 4 Playwright flows | Verified |
| Simulated login | `X-User-Id`, one seam, a startup guard | `api/app/deps.py:28`, `api/app/main.py:68` | Verified |
| Cloud Run simulation | Runtime images on `$PORT`, read-only and non-root, limits, a compose secret, jobs, fake GCS | `docker inspect`: api `readonly=true`, uid 1000, 2 GiB. web `readonly=true`, uid 101, 256 MiB. `make test-e2e-cloudrun` 4/4. | Verified earlier this session, at the same code |
| Docs | README, spec (18 sections, FM-1 to FM-5), SECURITY.md, codebase_rules.md, diagrams | Files present, and `check_markdown.py` passes on each | Verified |

## 5. Requirements Traceability

### Prompt success criteria

| ID | Requirement | Status | Code | Proof | Evidence level |
| --- | --- | --- | --- | --- | --- |
| SC-1 | `make up` serves http://localhost:3001 and the API's health on :4000 | Deviates | `docker-compose.yml` | Serves on **3100 and 4100**. `curl http://127.0.0.1:4100/api/v1/health` returns `{"status":"ok"}`. | Verified |
| SC-2 | `make sources && make ingest` makes four corpora ready, and a re-run changes nothing | Complete | `scripts/copy_sources.py`, `app/ingest/__main__.py` | Before-and-after row counts equal | Verified |
| SC-3 | With `GENERATOR=anthropic` and a key, the ceiling question cites `R305` | Partial | `anthropic_generator.py` | Shown with the fake generator only | Not checked (no key) |
| SC-4 | Everything works offline with `GENERATOR=fake` | Complete | `fake_generator.py` | All tiers ran without a key, and the socket guard is in `api/tests/conftest.py` | Verified |
| SC-5 | An off-topic question returns `insufficient_evidence` with HTTP 200 | Complete | `retrieval.py:157` | `test_off_topic_question_is_insufficient`, a live call, and e2e UF-2 | Verified |
| SC-6 | `make cloudrun-up`, `cloudrun-ingest` from the GCS emulator, and `test-e2e-cloudrun` | Partial | `docker-compose.cloudrun.yml` | E2E passed using `ingest-fixtures`, the same job definition, from GCS. **`make cloudrun-ingest` on the real sources was never run.** | Verified (fixtures only) |
| SC-7 | `make test` exits 0 with the coverage gates | Complete | `Makefile` | `make test` exited 0 earlier this session. The gates are 70%, per SI-40. | Verified |
| SC-8 | `make sonar` passes the Sonar way gate | Not started | `scripts/sonar_scan.sh` | Needs `SONAR_TOKEN` | Not checked |
| SC-9 | README, rules, SECURITY and spec exist with the required structure | Complete | Root and `docs/` | Files present, and their headings match the plan | Verified |

### Business rules

| ID | Requirement | Status | Code | Proof | Evidence level |
| --- | --- | --- | --- | --- | --- |
| BR-1 | Cite only retrieved passages, else `insufficient_evidence` | Complete | `citations.py:23`, `answers.py:69` | `test_answer_drops_citation_outside_retrieved_set`, `test_answer_becomes_insufficient_when_no_valid_citation`. Mutation killed. | Verified |
| BR-2 | Default and deduplicated corpora, `unknown_corpus` 422 | Complete | `schemas/common.py`, `errors.py` | `test_unknown_corpus_returns_422`, `test_empty_and_duplicate_corpora` | Verified |
| BR-3 | Quote is a substring of the passage, and metadata is carried | Complete | `citations.py:23` | `test_citation_quote_is_substring_of_passage` | Verified |
| BR-4 | Fixed notice on answered responses | Complete | `answers.py:19` | `test_notice_present_on_answered` | Verified |
| BR-5 | Idempotent by sha256, atomic swap | Complete | `ingestion.py:137`, `:175` | `test_reingest_same_sha_is_noop`, `test_changed_file_replaced_atomically`, `test_concurrent_ingest_same_file`. Mutation killed. | Verified |
| BR-6 | Length bounds after cleaning, `extra="forbid"` | Complete | `schemas/search.py` | `test_question_length_bounds`, `test_question_control_chars_stripped`, `test_extra_field_rejected` | Verified |
| BR-7 | 10 and 60 per minute, 16 KB, 100 per page | Complete | `rate_limit.py:9`, `middleware.py:15` | `test_answers_rate_limited_after_10`, `test_body_over_16kb_returns_413`, `test_pagination_bounds` | Verified |
| BR-8 | Passages only in `search_result` blocks | Complete | `prompt.py:56` | `test_passage_injection_text_stays_in_search_result_block` | Verified |
| BR-9 | History scoped to owner, 404 otherwise | Complete | `repositories/questions.py:27`, `:35` | `test_other_users_question_returns_404`. Mutation killed. | Verified |
| BR-10 | Admin 401 and 403 | Complete | `deps.py:52` | `test_admin_route_forbidden_for_employee`, `test_admin_route_401_without_user`. Mutation killed. | Verified |

### Plan rules

| ID | Requirement | Status | Proof | Evidence level |
| --- | --- | --- | --- | --- |
| NR-1 | Hybrid RRF, with an exact section ranked first | Partial | `test_exact_section_token_ranks_first` passes. **The planned `test_sql_fusion_matches_python_fusion` doesn't exist.** `app/rag/fusion.py`'s `rrf_scores` and `fuse` are used only by tests, so the SQL fusion has no independent check. | Verified |
| NR-2 | Low evidence skips the generator | Deviates (DEC-21) | `test_low_score_skips_generator`. The gate is now similarity or keyword coverage, not `MIN_RRF_SCORE`. | Verified |
| NR-3 | Section splitting, header removal | Complete | `test_chunker_splits_on_section_headings`, `test_running_headers_removed`, `test_running_headers_are_not_indexed` | Verified |
| NR-4 | Anthropic error and refusal mapping | Complete | `test_anthropic_errors_map_to_status`, `test_refusal_returns_refused`, `test_refusal_returns_unavailable_and_is_saved` | Verified (fake client) |
| NR-5 | No sampling parameters, no prefill, cached system prompt | Complete | `test_request_has_no_sampling_params_or_prefill` | Verified |
| NR-6 | CSV loader skips and records truncated rows, with section ids and URLs | Complete | `test_csv_export_skips_truncated_and_empty_rows`, `test_csv_section_ids_from_titles`, `test_csv_citation_carries_source_url` | Verified |
| NR-7 | Startup guard, `/docs` only locally | Complete | `test_api_refuses_to_start_outside_local`, `test_docs_disabled_when_not_local` | Verified |
| NR-8 | Security headers on every response | Complete | `test_security_headers_on_every_response` | Verified |
| NR-9 | `make sources` verifies sha256 | Complete | `test_copy_sources_rejects_hash_mismatch`, plus a real run | Verified |
| NR-10 | Medford and compliance report excluded | Complete | `test_manifest_excludes_compliance_report_and_medford_rules` | Verified |

### Plan acceptance criteria

| ID | Requirement | Status | Proof | Evidence level |
| --- | --- | --- | --- | --- |
| AC-1 | `make test` exits 0 with every gate | Complete | Exit 0 earlier this session. Tiers re-run for this guide (section 9). | Verified |
| AC-2 | Sonar gate passes | Not started | No token | Not checked |
| AC-3 | `make up` health on :4000 and the switcher on :3001 | Deviates (DEC-20) | Works on 4100 and 3100 | Verified |
| AC-4 | Four corpora ready, and a re-run changes nothing | Complete | Row counts, and `/corpora` all `ready` | Verified |
| AC-5 | A key gives an answer citing `R305` | Partial | Fake generator only | Not checked |
| AC-6 | Off-topic gives 200 and `insufficient_evidence` | Complete | Live call on the real corpus | Verified |
| AC-7 | Cloud Run up, ingest from GCS, e2e, read-only and non-root | Partial | All passed except real-source `cloudrun-ingest` | Verified |
| AC-8 | No source files, `.env` or secrets tracked, and no ICC text outside fixtures | Complete | `git ls-files data/source .env .secrets` is empty. `git grep` for ICC running headers and R305.1 text outside `fixtures.json` and `docs/` finds nothing. | Verified |
| AC-9 | Every SI has its proof | Partial | SI-10, SI-22 and SI-25 lack the named proof (see below) | Verified |
| AC-10 | Both Ruff levels clean | Complete | `make lint` passes, and the config equals the target set | Verified |
| AC-11 | Custom rules met | Partial | CR-15 (client IP only on 401 and 429) is in code at `middleware.py:19` but untested. The planned `test_ip_logged_only_on_401_429` doesn't exist. | Verified |
| AC-12 | Mutation results recorded | Complete | Spec section 10. Four guards were killed, and the BR-10 sanity run survived as expected. | Verified |
| AC-13 | Docs exist, with measured performance and FM-1 to FM-5 | Complete | Spec sections 11 and 17 | Verified |
| AC-14 | No flags to test | Complete | DEC-1 | Verified |
| AC-15 | No Medford document, and Boston links go to Municode | Complete | Manifest test, plus e2e UF-3 checking the `library.municode.com` href | Verified |

### Plan directives

Statuses are Verified unless noted.

| ID | Directive (short form) | Status | Proof or note |
| --- | --- | --- | --- |
| SI-1 | Query IBC, IRC and Stretch Code | Complete | Four corpora ready |
| SI-2 | Mock: see data from the PDFs | Complete | Library screens, plus `fixtures.json` exported from the real DB |
| SI-3 | Mock user login, no authentication | Complete | User switcher, `X-User-Id` |
| SI-4 | Don't commit PDFs | Complete | `make security-check` |
| SI-5 | Exclude the compliance report, and the label wording | Deviates (DEC-14) | Report excluded. The label includes "Stretch", because the PDF's own title says it. |
| SI-6 | Check Boston URLs | Deviates (superseded by SI-44) | Fetcher dropped |
| SI-7 | Fetcher is the only network code, tests use respx | Deviates (superseded) | Ingestion has no network code at all |
| SI-8 | No sampling parameters, prefill or forced tool | Complete | NR-5 |
| SI-9 | No authentication, one seam | Complete | `deps.py:28` |
| SI-10 | Read SDK field names, don't guess | Partial | The names were read from SDK 1.17.0 in a container (`search_result_index`, `cited_text`). **The planned `test_citation_mapping_uses_sdk_types` doesn't exist.** Tests use `SimpleNamespace`, which can't catch an SDK shape change. |
| SI-11 | Quote is a substring | Complete | BR-3 |
| SI-12 | Client and mocks use generated types | Complete | `web/src/api/types.ts`, `handlers.ts`, `tsc` |
| SI-13 | Atlas not edited or depended on | Complete | Nothing in zoning-os imports or mounts it. Atlas's git status wasn't re-read for this guide. |
| SI-14 | Atlas major versions, digests | Deviates (DEC-19, DEC-25) | Python 3.14 instead of 3.15. Base images are pinned by digest. |
| SI-15 | Full Ruff set | Complete | `api/pyproject.toml` |
| SI-16 | Strict TypeScript and type-checked ESLint | Complete | `web/tsconfig.json`, `web/eslint.config.js` |
| SI-17 | No `dangerouslySetInnerHTML`, highlight from slices | Complete | `utils/highlight.ts`, `highlight.test.ts` |
| SI-18 | Don't retry 4xx | Complete | `AppProviders.test.tsx` |
| SI-19 | No PDFs, `.env`, keys or model weights committed | Complete | AC-8. Model weights live only in images. |
| SI-20 | No LangChain, LlamaIndex or vector DB | Complete | `api/pyproject.toml` |
| SI-21 | Fusion in SQL | Complete | `retrieval.py`. The equivalence test is missing (NR-1). |
| SI-22 | No Anthropic or Boston calls from tests | Partial | The guard exists in `api/tests/conftest.py`, but **the planned `test_network_blocked_in_tests` doesn't exist**, so the guard itself is unproven. |
| SI-23 | Local Docker and Cloud Run simulation | Complete | Section 4 |
| SI-24 | The listed make targets | Deviates (in part) | All present except `fetch-boston-zoning`, which was dropped with the fetcher |
| SI-25 | Fixtures at most 5 per corpus and 400 characters | Partial | Enforced by `make fixtures-check` (`scripts/export_fixtures.py --check`). No pytest test, unlike the planned `test_export_fixtures_limits`. |
| SI-26 | No secrets in `VITE_` | Complete | Only `VITE_USE_MOCKS` exists |
| SI-27 | Follow Atlas rules | Complete | `codebase_rules.md` |
| SI-28 | `make sonar` 0 issues | Not started | No token |
| SI-29 | README in Atlas's structure | Complete | `README.md` |
| SI-30 | Spec, 18 sections | Complete | `docs/technical-specification.md` |
| SI-31 | SECURITY.md maps OWASP to tests | Complete | Every test it names exists |
| SI-32 | 75% unit gate | Deviates (superseded by SI-40) | 70% |
| SI-33 | Monorepo, greenfield | Complete | `api/`, `web/`, `e2e/` |
| SI-34 | Efficient RAG framework | Complete | Spec section 7 |
| SI-35 | Keep existing `.gitignore` lines | Complete | `git diff 021d872..HEAD -- .gitignore` shows additions only |
| SI-36 | PR only after `make test` and `make sonar` | Complete so far | No PR is open, and Sonar is pending |
| SI-37 | Boston zoning queryable | Complete | `boston-zoning` corpus, 492 passages |
| SI-38 | Only compose hosts in tests | Partial | Same as SI-22: guard present, no test |
| SI-39 | Each rule tests exact status and code | Complete | Section 5 business rules |
| SI-40 | 70% gates | Complete | `Makefile`, `web/vite.config.ts` |
| SI-41 | pgvector | Complete | `api/uv.lock` pgvector 0.5.1 |
| SI-42 | LangGraph and LangChain as future milestones | Complete | Spec FM-1 to FM-4 |
| SI-43 | ICC excerpts OK | Complete | `fixtures.json` |
| SI-44 | Use the Municode CSV | Complete | `data/sources.toml` |
| SI-45 | Exclude Medford | Complete | NR-10 |
| SI-46 | Municode link for zoning | Complete | `source_url` on pages and citations |
| SI-47 | Web search as a future milestone | Complete | Spec FM-5 |


## 6. Code Changes

| Commit or change | Summary | Files | In plan? |
| --- | --- | --- | --- |
| `d12bbb2` | Dev stack, API tooling (Python 3.14) | 17 | Yes (S1). The Python version deviates. |
| `df2e945` | Settings, models, migration, middleware, seed | 13 | Yes (S2, S3) |
| `70227fb` | PDF and CSV ingestion, chunker, test corpus | 25 | Yes (S4) |
| `6942da1` | Retrieval, generation, routers, OpenAPI, unit and API tests | 59 | Yes (S5) |
| `7ecb321` | Schemathesis contract tests | 3 | Yes (S6) |
| `e33a2c7` | Run timestamps, `--force`, appendix headings | 7 | Unplanned fix, recorded as DEC-26 |
| `9ddfc15` | Web app and mock mode | 50 | Yes (S8) |
| `354a907` | Makefile, fixture export | 4 | Yes |
| `5720e1e` | Playwright flows, e2e override | 9 | Yes (S9) |
| `6780a00`, `c7170b6` | Cloud Run stack, manifests, GCS emulator | 12 | Yes (S10) |
| `71f09bc` | Evidence gate by similarity or keyword coverage | 3 | Deviates (DEC-21) |
| `21eca7e` | Ports 4100 and 3100 | 3 | Deviates (DEC-20) |
| `28215cc` | Refreshed fixtures | 1 | Yes |
| `0a0ee48` | Sonar setup, Dependabot | 4 | Yes (S11) |
| `f1ad01e` | README, spec, SECURITY, rules, diagrams | 8 | Yes (S12) |
| `9117546` | Plan records DEC-19 to DEC-26 | 1 | Yes |

### Uncommitted work

None. `git status --short` printed nothing at `9117546`.

### Planned but not changed, or changed but not planned

| File or item | Direction | Explanation |
| --- | --- | --- |
| `web/src/components/{UserSwitcher,EmptyState,Loading,CitationChip,Pager,LocalOnlyBanner}.tsx` | Planned, not created | Folded into `Header.tsx`, `QueryState.tsx`, `AnswerView.tsx` and `PageViewer.tsx`. The behaviour is present and tested. |
| `scripts/gen_api_types.sh` | Planned, not created | Replaced by `npm run gen:api` and `make openapi` |
| `api/tests/fixtures/boston/zoning_sample.csv`, `e2e/fixtures/pdfs/` | Planned, not created | The synthetic CSV is `api/tests/fixtures/pdfs/sample-boston.csv`, shared with e2e (DEC-24) |
| Tests: `test_sql_fusion_matches_python_fusion`, `test_network_blocked_in_tests`, `test_ip_logged_only_on_401_429`, `test_empty_pages_recorded`, `test_search_empty_index`, `test_citation_mapping_uses_sdk_types`, `test_question_not_logged_at_info` | Planned, not created | Gaps listed in section 10. The code does log no question text (no `log_event` call includes it), but no test pins that. |
| `web/tools/openapi/`, `docker-compose.e2e.yml`, `api/scripts/fetch_model.py`, `api/app/corpora.py`, `api/app/rag/types.py`, `api/app/services/presenters.py`, `.gitattributes`, `deploy/cloudrun/README.md` | Changed, not planned | Supporting files: the type generator's own TypeScript (DEC-23), the e2e project override, a model download at build, one home for corpus labels, shared types, response mapping, pinned fixture bytes, and manifest notes |

## 7. Deviations

| Item | Asked for | Delivered | Reason given | Accepted by |
| --- | --- | --- | --- | --- |
| Python version | Atlas majors (3.15) | 3.14 | onnxruntime has no 3.15 wheels | Implementer (DEC-19). **The user hasn't accepted it.** |
| Dev ports | 4000, 3001, 5433 | 4100, 3100, 5434 | The Atlas stack was running on 4000 and 3001 | Implementer (DEC-20). **The user hasn't accepted it.** |
| Evidence gate | `MIN_RRF_SCORE` 0.016 | Similarity of at least 0.65 or keyword coverage of at least 60% | RRF can't detect off-topic questions. "capital" matched "capitalized". | Implementer (DEC-21) |
| Keyword query | `websearch_to_tsquery` | OR'd `plainto_tsquery` | AND over full questions found nothing | Implementer (DEC-22) |
| 225 CMR label | No "Stretch Code" wording | "MA Residential Stretch and Specialized Energy Code, 225 CMR 22 amendments (2023)" | The PDF title is the Stretch Code | Implementer (DEC-14) |
| Boston source | A fetcher | Municode CSV export | Terms of use and JavaScript-only pages | User (DEC-12, DEC-16) |
| Medford PDF | In `boston-zoning` | Excluded | It isn't Boston's | User (DEC-13) |
| Coverage gates | 75% unit | 70% everywhere | User request | User (DEC-11) |
| Feature flags | One per feature | None | Greenfield | User (DEC-1) |
| Ingest time | Under 30 minutes (a goal) | About 40 minutes | CPU embedding. Parallel mode hung. | Not accepted. Recorded in the spec, section 11. |

## 8. Documentation Discrepancies

| Claim | Location | Conflicts with | Correct value, if known |
| --- | --- | --- | --- |
| `ingestion_runs.document_id ... ON DELETE CASCADE` | `docs/agent-action-plan.md:167` | `api/app/models.py` and migration `0001_initial.py` use `ON DELETE SET NULL` | `SET NULL`, which keeps run history. No DEC entry records the change. |
| `MIN_RRF_SCORE` as the gate and a named constant | `docs/agent-action-plan.md:205`, `:540` | DEC-21 and `retrieval.py:31` | `MIN_VECTOR_SIMILARITY` 0.65 and `MIN_TERM_COVERAGE` 0.6. Superseded, but the old rows still read as current. |
| `websearch_to_tsquery(:q)` as the injection control | `docs/agent-action-plan.md:606` | DEC-22 and `retrieval.py` | `plainto_tsquery`, with terms OR'd |
| 16 test names (listed in section 6) | `docs/agent-action-plan.md` | `api/tests/` | 9 exist under other names. 7 don't exist. |
| Ports 4000 and 3001 | Prompt SC-1, plan AC-3 | `docker-compose.yml` | 4100 and 3100 (DEC-20). The README and spec are correct. |
| "Tests: 35 passed" | `docs/technical-specification.md` section 10 | This review's full-suite run: 34 passed, 1 failed | 35 pass when run alone. The test is flaky under load (section 9). |

## 9. Verification Results

| Check | Command | Snapshot | Result | Evidence level |
| --- | --- | --- | --- | --- |
| Lint, types, `alembic check` | `make lint` | `9117546` | Exit 0 | Verified |
| Contract drift | `make contract-check` | `9117546` | Exit 0 | Verified |
| Fixture limits | `make fixtures-check` | `9117546` | Exit 0 | Verified |
| Security check | `make security-check` | `9117546` | Exit 0 | Verified |
| Audit | `make audit` | `9117546` | Exit 0. `pip-audit` clean. `npm audit` shows 7 moderate advisories in the typescript-eslint tree, none high. | Verified |
| Backend unit | `make test-unit` | `9117546` | 69 passed, 76.92% (gate 70%) | Verified |
| API and contract | `make test-api` (database `zoning_os_test`) | `9117546` | 68 passed, 91.20% (gate 70%) | Verified |
| Frontend | `make test-web` | `9117546` | **34 passed, 1 failed**: `library.test.tsx > lists corpora with their counts and opens a corpus` couldn't find the Boston link within the default 1 s wait (the test took 1.6 s). It passed in 3 of 3 runs of that file alone, and in the full `make test` earlier this session. | Verified |
| Source text not tracked | `git ls-files data/source .env .secrets`, plus `git grep` for ICC phrases | `9117546` | Nothing found outside `fixtures.json` and `docs/` | Verified |
| Real-data answers | `curl POST /api/v1/answers` | Running dev stack | On-topic questions answered with correct sections. Off-topic questions insufficient. | Verified |

### Not re-run

| Check | Why | What the docs claim |
| --- | --- | --- |
| `make test-e2e`, `make test-e2e-cloudrun` | They rebuild images and create and destroy their own stacks. Both ran inside the full `make test` earlier this session, at the same code. | 4 of 4 flows each (`docs/technical-specification.md` section 10) |
| Full `make test` | It renews the dev stack's volumes | Exit 0 (an earlier run this session, after commit `9117546`) |
| `make sonar` | Needs `SONAR_TOKEN` | Not measured (README, spec, SECURITY.md) |
| Live Claude call | No API key | Not claimed as verified |
| `make cloudrun-ingest` on real sources | About 40 minutes. The fixture path through the same job passed. | Spec section 11 doesn't claim it |
| Search and answer latency | Measured by the implementation earlier in this session, not re-run | `/search` p95 262 ms. `/answers` p95 138 ms without model time. |

## 10. Remaining Work

Effort figures are estimates.

| Priority | Item | Why it matters | Depends on | Done when |
| --- | --- | --- | --- | --- |
| 1 | Run the Sonar gate and fix its findings | SI-28 and SI-36 block the pull request | A token from the local SonarQube | `make sonar` passes (estimate: 0.5 h to run, plus fixes) |
| 2 | Validate the Claude path with a real key | SC-3 and AC-5. Citation mapping is tested only against `SimpleNamespace`. | `ANTHROPIC_API_KEY` | The ceiling question cites `§R305` through `GENERATOR=anthropic`, and a test builds responses from SDK model classes (estimate: 1–2 h) |
| 3 | Make the library test stable | `make test` can fail at random | None | Wait for the corpora list before clicking, or raise `findBy` timeouts. 10 consecutive `make test-web` runs pass (estimate: 0.5 h). |
| 4 | Add the 7 missing tests | SI-22, SI-25, CR-15 and NR-1 lack proof | None | Tests exist for SQL vs Python fusion, the network guard, IP logging, empty pages, the empty index, SDK-typed citations and no question in logs (estimate: 2–3 h) |
| 5 | Correct the stale plan rows | Section 8 discrepancies mislead reviewers | None | The plan matches the code, or each mismatch has a DEC entry (estimate: 0.5 h) |
| 6 | Get the user's acceptance of DEC-19 to DEC-26 | Python 3.14 and the port changes were the implementer's call | The user | Recorded as accepted in the plan |
| 7 | Run `make cloudrun-ingest` on the real sources | SC-6 and AC-7 are only partly proven | About 40 minutes of CPU | `/corpora` on :8080 shows four ready corpora |
| 8 | Fuller Boston data, IECC, 780 CMR | Coverage gaps (spec section 14) | Licensed sources | New manifest entries are ingested |

## 11. Risks

| Risk | Area | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- | --- |
| The live Anthropic response shape differs from the fake client's | Integration | Medium | High: answers fail or lose citations | Remaining work item 2 |
| Municode terms (CivicPlus §8) on using the export for RAG | Legal | Medium | High | DEC-16 accepted it "for now". Get consent or City-sourced text before wider use. |
| The flaky frontend test hides real failures | Operational | Medium | Medium | Item 3 |
| The Sonar gate fails on cognitive complexity or duplication | Quality | Unknown | Medium | Item 1 |
| Simulated login reaches a shared network | Security | Low | High | The startup guard plus 127.0.0.1 bindings. Replace `get_current_user` before any deployment. |
| Ingestion is slow on the first run | Operational | Certain | Low | Documented. Unchanged re-runs take 11 s. |
| The keyword-coverage gate rejects valid short or unusual phrasings | Product | Low | Medium | Search still works. Tune `MIN_VECTOR_SIMILARITY` and `MIN_TERM_COVERAGE`. |

## 12. Development Guide

The [README's Getting started](../README.md#getting-started) covers prerequisites, `make sources`, `make up-detached` and `make ingest`. [Testing and quality checks](../README.md#testing-and-quality-checks) lists every tier. Points the README doesn't stress:

- **Reset data:** `make clean` removes the dev volumes, including all ingested passages and history. Re-ingesting takes about 40 minutes.
- **After changing the chunker:** run `docker compose --profile ingest run --rm ingest python -m app.ingest --force`.
- **"Port is already allocated":** another stack, such as atlas-interview-starter, holds the port. Set `API_HOST_PORT` or `WEB_HOST_PORT`.
- **After API schema changes:** run `make openapi`, then commit `api/openapi.json` and `web/src/api/schema.d.ts` together. `make contract-check` fails until you do.
- **Mock fixtures:** `make fixtures` re-exports them from the dev database. Do this after re-ingesting, because passage ids change.

## 13. What Needs Human Validation

- [ ] Create a SonarQube token and run `SONAR_TOKEN=<token> make sonar`. Confirm 0 issues and that all hotspots have been reviewed.
- [ ] Put a key in `.env` and ask the ceiling-height question with IRC selected. Confirm the answer cites `§R305.1` and that the highlighted quote is real code text.
- [ ] Spot-check five answers from each corpus against the PDFs, especially IRC appendix sections (`AQ`, `AJ`) and table-heavy IBC sections.
- [ ] Decide whether to accept Python 3.14 (DEC-19) and the ports 4100 and 3100 (DEC-20).
- [ ] Confirm that the Municode export's terms of use are acceptable for internal use (DEC-16).
- [ ] Decide whether `make cloudrun-ingest` on the real sources is needed before merge.
