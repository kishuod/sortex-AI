# Open-source release preparation

This document records the work performed to prepare Sortex.AI for its initial public GitHub release.

## Repository hygiene

- Initialized a Git repository using `main` as the default branch.
- Removed an unrelated PyCharm-generated sample entry point.
- Added `.gitignore`, `.gitattributes`, and `.editorconfig` rules.
- Excluded local Python environments, IDE metadata, generated frontend builds, test caches, OCR model downloads, database backups, application data, TLS keys, and environment files.
- Added a backend Docker ignore file so local OCR caches and test artifacts are not copied into production images.

## Credentials and private data

- Kept the real `.env` file outside Git.
- Replaced provider credentials with empty values in `.env.example`.
- Excluded SQL backups, uploaded documents, private certificates, and MinIO data.
- Scanned all committed files for common private-key, GitHub token, AWS key, Slack token, and model-provider key patterns before publication.

The repository intentionally includes development-only default credentials in the local Compose setup and seeded database. They are documented as unsafe for public deployment and must be rotated or removed in production.

## Documentation

- Rewrote the README in clean UTF-8 with an architecture overview, supported documents, configuration, quick start, local development, testing, production deployment, and security notes.
- Added an MIT license, contribution guide, security policy, and production deployment checklist.
- Corrected the documented seeded administrator email.

## Deployment

- Added complete environment-variable coverage for model, embedding, reranking, Redis, MinIO, JWT, logging, and optional TMS integrations.
- Changed the production database image from plain PostgreSQL to PostgreSQL with pgvector, matching the schema and semantic-search implementation.
- Validated both development and production Compose files.

## Automation and dependency safety

- Added GitHub Actions jobs for backend tests, frontend builds, and Compose validation.
- Added Dependabot configuration for Python, npm, Docker, and GitHub Actions.
- Updated direct frontend dependencies with known security fixes.
- Separated build/test dependencies from browser runtime dependencies so production audit results reflect the actual deployed frontend.

## Verification record

- Backend: 62 tests passed.
- Frontend: optimized production build completed successfully without ESLint warnings.
- Frontend runtime dependencies: `npm audit --omit=dev` reported zero known vulnerabilities.
- Python source and tests: bytecode compilation completed successfully.
- Compose: both configuration files parsed successfully.
- Secret scan: no high-confidence credential signatures found in committed files.
- Repository payload: 182 files and less than 1 MB before this document; generated OCR models and local data were excluded.

Docker image execution was not verified during preparation because the local Docker Desktop daemon was not running. The Dockerfiles and Compose definitions remain covered by static configuration validation and GitHub CI.
