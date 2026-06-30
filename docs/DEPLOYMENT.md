# Production deployment

This guide describes the repository's production-oriented Docker Compose setup. Adapt it to your infrastructure and threat model before handling real documents.

## Requirements

- Linux host with Docker Engine and Docker Compose v2
- a DNS name pointing to the host
- TLS certificate and private key
- sufficient memory for OCR and any locally hosted language model
- external backups for PostgreSQL and MinIO data

## Configuration

Copy `.env.example` to `.env` and set at least:

- `POSTGRES_PASSWORD`
- `REDIS_PASSWORD`
- `MINIO_ACCESS_KEY`
- `MINIO_SECRET_KEY`
- `JWT_SECRET_KEY`
- `CORS_ORIGINS`
- the selected LLM provider variables

Use unique, randomly generated secrets. Do not reuse the example values from the development stack.

Place certificates at:

```text
nginx/certs/fullchain.pem
nginx/certs/privkey.pem
```

Certificate files are ignored by Git. For automated renewal, mount certificates from your reverse proxy or certificate manager instead of copying them into the repository.

## Validate and start

```bash
docker compose -f docker-compose.prod.yml config
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
```

Check the application health endpoint through the configured domain:

```bash
curl --fail https://YOUR_DOMAIN/health
```

## First-run security checklist

1. Sign in with the seeded development administrator and immediately change or replace it. Prefer removing the seed from `backend/migrations/init.sql` for a public deployment.
2. Confirm that ports 5432, 6379, 9000, and 9001 are not exposed publicly.
3. Restrict outbound access from OCR and document-processing containers where practical.
4. Set upload size, retention, and document deletion policies.
5. Test restore procedures for both PostgreSQL and MinIO.
6. Send application and proxy logs to a protected logging system.

## Updating

Back up persistent data, pull the desired release, rebuild, and inspect logs:

```bash
docker compose -f docker-compose.prod.yml pull
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml logs --tail=200
```

Database migrations in this repository are SQL files. Review and apply new migrations deliberately; do not assume that rebuilding a running database applies them automatically.

## Backup scope

Back up at minimum:

- the PostgreSQL `postgres-data` volume;
- the MinIO `minio-data` volume;
- deployment configuration and secret references;
- TLS and DNS configuration managed outside this repository.

Redis is used for transient state and queues, but decide whether it also requires persistence for your workload.
