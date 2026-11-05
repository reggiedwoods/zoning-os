# Cloud Run reference manifests

These describe how the services in `docker-compose.cloudrun.yml` would map to Cloud Run.
Nothing deploys them. Replace `${PROJECT_ID}`, `${REGION}` and `${IMAGE_TAG}` before use,
and don't deploy while login is simulated: the API refuses to start unless `APP_ENV` is
`local` or `cloudrun-local`.

| Local service | Cloud Run resource |
| --- | --- |
| `api` | Service `zoning-os-api` (`api.service.yaml`) |
| `web` | Service `zoning-os-web` (`web.service.yaml`) |
| `migrate` | Job `zoning-os-migrate` (`migrate.job.yaml`) |
| `ingest` | Job `zoning-os-ingest` (`ingest.job.yaml`) |
| `db` | Cloud SQL for PostgreSQL 17 with the `vector` extension |
| `gcs` | Cloud Storage bucket `zoning-os-sources` |
| `anthropic_api_key` secret | Secret Manager secret `anthropic-api-key` |
