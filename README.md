# Sortex.AI

Sortex.AI is an open-source intelligent document processing platform for transport and logistics. It classifies shipping documents, extracts structured data with OCR and LLMs, validates the result against business rules, and provides a human-in-the-loop review interface.

> **Project status:** active development. Review extracted data before using it in operational, customs, financial, or compliance workflows.

## Features

- Classifies 11 transport document types using weighted keyword scoring, fuzzy matching, and an optional LLM fallback.
- Extracts text from PDFs and images with PaddleOCR or Tesseract.
- Converts OCR output into typed fields with Ollama or an OpenAI-compatible API.
- Validates extracted fields with configurable business rules and confidence scores.
- Provides document upload, review, correction, semantic search, and export workflows.
- Supports JWT authentication, refresh tokens, role-based access control, file validation, and rate limiting.
- Stores relational data in PostgreSQL/pgvector and documents in MinIO.

## Technology

| Layer | Technology |
| --- | --- |
| Frontend | React 18, TypeScript, Tailwind CSS |
| Backend | Python 3.11, FastAPI, SQLAlchemy, Pydantic v2 |
| OCR | PaddleOCR or Tesseract |
| LLM | Ollama or an OpenAI-compatible endpoint |
| Search | pgvector, optional SiliconFlow embeddings and reranking |
| Data | PostgreSQL 15, MinIO, Redis 7 |
| Operations | Docker Compose, Nginx, OpenTelemetry, Prometheus |

## Architecture

The backend follows a ports-and-adapters structure:

```text
backend/src/
|-- domain/          # Entities, value objects, domain services
|-- application/     # Use cases, DTOs, extraction schemas
|-- infrastructure/  # Persistence, OCR, LLM, storage, auth, messaging
`-- api/             # FastAPI routes and middleware
```

The normal processing flow is:

```text
Upload -> file validation -> OCR -> document classification
       -> field extraction -> business validation -> human review -> export
```

## Quick start with Docker

### Requirements

- Docker Engine with Docker Compose v2
- At least 8 GB RAM recommended when running PaddleOCR and Ollama locally
- Ollama, or credentials for an OpenAI-compatible model provider

### 1. Configure the application

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/sortex-ai.git
cd sortex-ai
cp .env.example .env
```

Generate strong values for `POSTGRES_PASSWORD`, `REDIS_PASSWORD`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, and `JWT_SECRET_KEY` in `.env`. Never commit that file.

For local Ollama:

```bash
ollama pull qwen2.5:3b
```

For an OpenAI-compatible provider, set `DEFAULT_LLM_PROVIDER=openai` and configure `OPENAI_API_KEY`, `OPENAI_BASE_URL`, and `OPENAI_MODEL`.

### 2. Start the development stack

```bash
docker compose up --build
```

| Service | Address |
| --- | --- |
| Web application | <http://localhost:3000> |
| Backend API | <http://localhost:8000> |
| OpenAPI documentation | <http://localhost:8000/docs> |
| MinIO console | <http://localhost:9001> |

The development database seeds `admin@sortex.ai` with password `admin123`. Change or remove this account before exposing the application outside a local development environment.

### 3. Stop the stack

```bash
docker compose down
```

Use `docker compose down -v` only when you intentionally want to delete local database, Redis, and MinIO volumes.

## Local development

### Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn src.api.main:app --reload
```

PostgreSQL/pgvector, Redis, and MinIO must be available. You can start only those dependencies with:

```bash
docker compose up postgres redis minio
```

Run backend tests from `backend/`:

```bash
pytest -q
```

### Frontend

```bash
cd frontend
npm ci
npm start
```

Run a production build with `npm run build`.

## Production deployment

The production Compose file expects TLS certificates at `nginx/certs/fullchain.pem` and `nginx/certs/privkey.pem`.

```bash
docker compose -f docker-compose.prod.yml config
docker compose -f docker-compose.prod.yml up -d --build
```

Read [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) before deploying. In particular, rotate the seeded development account, use strong secrets, restrict network access, and back up PostgreSQL and MinIO.

## Supported documents

- CMR / road consignment note
- Commercial or freight invoice
- Delivery note
- Bill of lading
- Air waybill
- Sea waybill
- Packing list
- Customs declaration
- Certificate of origin
- Dangerous goods declaration
- Freight bill

## Repository layout

```text
sortex-ai/
|-- backend/                 # FastAPI application, migrations, tests
|-- frontend/                # React and TypeScript application
|-- nginx/                   # Production reverse proxy configuration
|-- docs/                    # Deployment and project documentation
|-- .github/workflows/       # GitHub Actions checks
|-- docker-compose.yml       # Local development stack
|-- docker-compose.prod.yml  # Production-oriented stack
`-- .env.example             # Safe configuration template
```

## Security

Do not publish `.env`, database dumps, uploaded documents, TLS private keys, or local OCR model caches. To report a vulnerability, follow [SECURITY.md](SECURITY.md).

## Open-source release improvements

The initial public release was prepared with the following repository and deployment improvements:

- removed local IDE boilerplate and excluded virtual environments, OCR model caches, database backups, uploaded data, certificates, and private `.env` files;
- replaced real provider credentials with a documented, empty `.env.example` template;
- added reproducible development and production Compose configurations;
- corrected the production PostgreSQL image to include pgvector support;
- added backend tests, frontend production builds, Compose validation, and dependency updates to GitHub Actions;
- added Dependabot, contribution guidelines, a security policy, deployment guidance, editor settings, and an explicit MIT license;
- updated vulnerable direct frontend dependencies and separated build-time packages from runtime dependencies;
- verified 62 backend tests, a clean frontend production build, and zero known runtime npm vulnerabilities at release preparation time.

See [docs/OPEN_SOURCE_RELEASE.md](docs/OPEN_SOURCE_RELEASE.md) for the complete preparation and verification record.

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for setup and validation steps.

## License

Released under the [MIT License](LICENSE).
