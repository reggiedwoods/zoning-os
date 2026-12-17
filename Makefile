COMPOSE := docker compose
CLOUDRUN := docker compose -f docker-compose.cloudrun.yml
E2E := docker compose -p zoning-os-e2e -f docker-compose.yml -f docker-compose.e2e.yml
API := $(COMPOSE) exec -T api
WEB := $(COMPOSE) exec -T web

.PHONY: env up up-detached down clean logs sources ingest seed openapi lint audit \
	security-check contract-check fixtures fixtures-check test-unit test-api test-web \
	test-e2e test-e2e-cloudrun test cloudrun-up cloudrun-ingest cloudrun-down sonar sonar-down

env:
	@test -f .env || cp .env.example .env
	@mkdir -p .secrets && touch .secrets/anthropic_api_key

up: env
	$(COMPOSE) up --build --renew-anon-volumes

up-detached: env
	$(COMPOSE) up --build --renew-anon-volumes -d --wait

down:
	$(COMPOSE) down

clean:
	$(COMPOSE) --profile ingest --profile e2e down -v

logs:
	$(COMPOSE) logs -f api web

# Copies the PDFs and the Boston CSV from SOURCE_PDF_DIR (default ~/Downloads).
sources:
	python3 scripts/copy_sources.py

ingest: env
	$(COMPOSE) --profile ingest run --rm ingest

seed:
	$(COMPOSE) run --rm migrate

openapi:
	$(API) python -m app.openapi > api/openapi.json
	$(WEB) npm run gen:api

lint:
	$(API) ruff check .
	$(API) ruff format --check .
	$(API) mypy app tests
	$(API) alembic check
	$(WEB) npm run lint
	$(WEB) npm run format:check
	$(WEB) npm run typecheck

audit:
	$(API) pip-audit --strict
	$(WEB) npm audit --audit-level=high

# Checks no test covers: non-root containers, no sync I/O in the API, live headers,
# and no source text or secrets tracked by git.
security-check:
	$(API) sh -c 'test "$$(id -u)" != 0'
	$(WEB) sh -c 'test "$$(id -u)" != 0'
	! grep -rnE '^(import|from) requests|time\.sleep|\bSession\(' api/app --include='*.py'
	curl -sfI http://localhost:$${API_HOST_PORT:-4100}/api/v1/health | grep -qi '^x-frame-options: DENY'
	test -z "$$(git ls-files data/source .env .secrets | grep -v '^.secrets/.keep$$')"

# The committed contract and the generated TypeScript types must match the app.
contract-check:
	$(API) python -m app.openapi | diff -u api/openapi.json -
	$(WEB) sh -c 'node tools/openapi/node_modules/openapi-typescript/bin/cli.js /api/openapi.json -o /tmp/schema.d.ts >/dev/null && diff -u src/api/schema.d.ts /tmp/schema.d.ts'

# Regenerates the mock fixtures from the ingested database.
fixtures:
	$(API) python /scripts/export_fixtures.py /web-mocks/fixtures.json

fixtures-check:
	$(API) python /scripts/export_fixtures.py --check /web-mocks/fixtures.json
	$(WEB) npm run typecheck

test-unit:
	$(API) pytest -m unit --cov=app --cov-branch --cov-fail-under=70 -q --cov-report=term

test-api:
	$(API) pytest -m "api or contract" --cov=app --cov-branch --cov-fail-under=70 -q --cov-report=term

test-web:
	$(WEB) npm run test:coverage

# A separate project with its own database, loaded with the synthetic test corpus.
test-e2e: env
	$(E2E) up --build -d --wait web
	$(E2E) run --rm ingest
	$(E2E) --profile e2e run --rm --build e2e; status=$$?; $(E2E) --profile e2e down -v; exit $$status

test: up-detached lint audit security-check contract-check fixtures-check test-unit test-api test-web test-e2e test-e2e-cloudrun

cloudrun-up: env
	$(CLOUDRUN) up --build -d --wait api web

cloudrun-ingest:
	$(CLOUDRUN) --profile jobs run --rm ingest

cloudrun-down:
	$(CLOUDRUN) --profile jobs --profile e2e down -v

test-e2e-cloudrun: env
	$(CLOUDRUN) up --build -d --wait api web
	$(CLOUDRUN) --profile jobs run --rm ingest-fixtures
	$(CLOUDRUN) --profile e2e run --rm --build e2e; status=$$?; $(CLOUDRUN) --profile jobs --profile e2e down -v; exit $$status

# Local SonarQube at http://localhost:9000. Needs the app stack running and SONAR_TOKEN.
sonar:
	sh scripts/sonar_scan.sh

sonar-down:
	docker compose -f docker-compose.sonar.yml down
