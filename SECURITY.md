# Security

zoning-os runs locally only. Login is simulated, so anyone who can reach the API can act as any seeded user. The API refuses to start unless `APP_ENV` is `local` or `cloudrun-local`.

## Rules and the checks that prove them

Each row of the OWASP Top 10:2025 baseline in `codebase_rules.md` maps to at least one automated test or tool.

| Risk | Control | Proof |
| --- | --- | --- |
| **A01 Access control** | History is scoped to its owner in `QuestionRepository`. Another user's question returns 404. Admin routes use `AdminDep`. Public ids are UUIDv7. | `test_other_users_question_returns_404`, `test_malformed_question_id_404`, `test_admin_route_forbidden_for_employee`, `test_admin_route_401_without_user` |
| **A02 Misconfiguration** | Security headers on every response, `/docs` only when `APP_ENV=local`, CORS limited to `WEB_ORIGIN` with explicit methods and headers. The web CSP has one home, `web/security-headers.json`. | `test_security_headers_on_every_response`, `test_docs_disabled_when_not_local`, `test_api_refuses_to_start_outside_local`, `test_cors_allows_only_web_origin`, `make security-check` |
| **A03 Supply chain** | Lock files committed (`api/uv.lock`, `web/package-lock.json`, `web/tools/openapi/package-lock.json`, `e2e/package-lock.json`). Base images pinned by digest. Dependabot on. | `make audit` (`pip-audit --strict`, `npm audit --audit-level=high`) |
| **A04 Secrets** | `ANTHROPIC_API_KEY` is a `SecretStr`, read from the environment or a mounted secret file, and never logged or put in a `VITE_` variable. `.env` and `.secrets/` are git-ignored. | `test_settings_repr_hides_key`, `make security-check` |
| **A05 Injection** | SQLAlchemy expressions with bound parameters only. Keyword search goes through `plainto_tsquery`. Log values have control characters removed. Passage text reaches the model only inside `search_result` blocks (BR-8). | `test_search_sql_injection_payload_is_inert`, `test_passage_injection_text_stays_in_search_result_block`, `test_json_formatter_strips_control_chars` |
| **A05 Cross-site scripting** | React escapes all text. Quote highlighting is built from string slices, never HTML. `dangerouslySetInnerHTML` is banned by ESLint `react/no-danger`. | `highlight.test.ts` ("keeps markup as plain text"), `make lint` |
| **A06 Insecure design** | 10 answers and 60 searches a minute per user (429 with `Retry-After`), a 16 KB body cap (413), JSON-only writes (415), at most 100 items per page. | `test_answers_rate_limited_after_10`, `test_body_over_16kb_returns_413`, `test_non_json_post_415`, `test_pagination_bounds` |
| **A07 Authentication** | One dependency, `get_current_user`, rejects missing or unknown identities with 401. No cookies are used. | `test_unknown_user_401` |
| **A08 Data integrity** | Database constraints back the rules: unique sha256 and source key, unique `(document_id, ordinal)`, page-range checks, and foreign keys with explicit `ON DELETE`. Ingestion swaps a document in one transaction. | `test_changed_file_replaced_atomically`, `test_concurrent_ingest_same_file`, `make lint` (`alembic check`) |
| **A09 Logging** | JSON logs with a request id. Question text is never logged at INFO. Failures are logged once, with the error class rather than the message. | `test_json_formatter_strips_control_chars`, `test_validation_error_does_not_echo_input` |
| **A10 Exceptional conditions** | A generic 500 with a request id and no stack trace. Anthropic errors map to 502 or 503, and a refusal maps to `unavailable`. | `test_unexpected_error_returns_generic_500_with_request_id`, `test_anthropic_errors_map_to_status`, `test_refusal_returns_unavailable_and_is_saved` |

## Data sent to third parties

- **Indexing:** none. Embeddings are computed locally with `BAAI/bge-small-en-v1.5`, which is baked into the API image.
- **Answering:** with `GENERATOR=anthropic`, each question and its retrieved passages, up to 8 of them, are sent to the Anthropic Messages API. Nothing else is sent: no user names and no history. With `GENERATOR=fake`, the default when no key is set, nothing leaves the machine.

## Deliberate deviations

- **Simulated login.** It is acceptable only on a developer machine. The startup guard enforces that.
- **Source text stays out of git.** The ICC codes, the Massachusetts code PDF and the Municode export live in git-ignored `data/source/`. Mock fixtures commit short excerpts (at most 5 passages per corpus, each at most 400 characters), which the owner approved.
- **Municode export.** The CivicPlus Terms of Use (section 8) restrict using exported Municode content for retrieval augmentation without written consent. The owner chose to use the export for now (decision DEC-16 in `docs/agent-action-plan.md`). Revisit this before any wider rollout.
- **Client IP.** It is logged only on 401 and 429 responses, as in atlas-interview-starter.

## Known gaps in these controls

- `npm audit` reports 7 moderate advisories in typescript-eslint's dependency tree, which is dev tooling only. None is high or critical.
- There is no CI, so these checks run only when someone runs `make test`.
- The Sonar quality gate hasn't been measured yet, because it needs a token from the local SonarQube.

## Reporting a problem

Open an issue in `reggiedwoods/zoning-os` without exploit details, and the owner will follow up.
