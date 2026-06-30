# Contributing to Sortex.AI

Thank you for considering a contribution.

## Before opening a change

1. Search existing issues and pull requests.
2. Open an issue first for large architectural or schema changes.
3. Do not include real transport documents, credentials, database dumps, or customer information in examples or tests.

## Development setup

Copy `.env.example` to `.env`, provide local development secrets, and start the dependency services:

```bash
docker compose up postgres redis minio
```

Install and run the backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn src.api.main:app --reload
```

Install and run the frontend in a second terminal:

```bash
cd frontend
npm ci
npm start
```

## Validation

Before opening a pull request:

```bash
cd backend
pytest -q

cd ../frontend
npm run build
```

Also verify both Compose files:

```bash
docker compose config
docker compose -f docker-compose.prod.yml config
```

## Pull requests

- Keep changes focused and explain the user-visible behavior.
- Add or update tests for backend behavior.
- Update the README or deployment documentation when configuration changes.
- Never commit `.env`, generated OCR models, uploaded documents, backups, or private certificates.

By contributing, you agree that your contribution is licensed under the repository's MIT License.
