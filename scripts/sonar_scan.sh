#!/bin/sh
# Starts the local SonarQube, collects coverage from the running app stack, then scans.
set -eu

APP="docker compose"
SONAR="docker compose -f docker-compose.sonar.yml"
REPORTS=.sonar-reports

$SONAR up -d --wait sonarqube

if [ -z "${SONAR_TOKEN:-}" ]; then
  echo "SONAR_TOKEN isn't set. Create a token at http://localhost:9000/account/security," >&2
  echo "then run: SONAR_TOKEN=<token> make sonar" >&2
  exit 1
fi

mkdir -p "$REPORTS"

# Unit, integration and contract tiers together: Sonar judges combined coverage.
$APP exec -T api pytest -m "unit or api or contract" --cov=app --cov-branch \
  --cov-report=xml:/tmp/sonar-coverage.xml -q -p no:cacheprovider
$APP cp api:/tmp/sonar-coverage.xml "$REPORTS/coverage.xml"

$APP exec -T web npx vitest run --coverage --coverage.reporter=lcov --coverage.reportsDirectory=/tmp/sonar-coverage
$APP cp web:/tmp/sonar-coverage/lcov.info "$REPORTS/lcov.info"

# Reports name paths inside the app containers. Rewrite them to match the scanner's mount.
sed -E 's#<source>[^<]*</source>#<source>/usr/src/api/app</source>#' "$REPORTS/coverage.xml" > "$REPORTS/coverage.tmp"
mv "$REPORTS/coverage.tmp" "$REPORTS/coverage.xml"
sed -E 's#^SF:(\./|/app/)?src/#SF:web/src/#' "$REPORTS/lcov.info" > "$REPORTS/lcov.tmp"
mv "$REPORTS/lcov.tmp" "$REPORTS/lcov.info"

$SONAR run --rm scanner
echo "Results: http://localhost:9000/dashboard?id=zoning-os"
