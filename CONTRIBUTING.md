# Contributing to BioReverse AI

Thank you for contributing to BioReverse AI! This project is an **evidence-first research-support platform** — contributions must never fabricate citations, imply clinical efficacy, or introduce patient-identifiable data (PHI/PII).

## Development Setup

```bash
# Start full local stack (PostgreSQL/pgvector, Redis, Neo4j, S3/Silo, API, Web)
docker compose up --build   # or use Podman

# Backend checks
cd backend
python -m pip install -e ".[dev]"
python -m pytest
python -m ruff check app tests migrations

# Frontend checks
cd frontend
npm ci
npm run lint
npm run build
```

## Contribution Guidelines

1. **Scientific integrity:** Every statistical calculation must be implemented in deterministic Python/R code with unit/benchmark tests. Unavailable metadata must remain explicitly `null` / unknown.
2. **Provenance:** External data connectors must preserve provider IDs, official URLs, retrieval timestamps, and respect upstream rate limits (e.g., NCBI `tool`/`email` parameters).
3. **Safety:** Do not add diagnostic, prescription, or dosage advice features. Keep human-in-the-loop review gates intact.
4. **Pull requests:** Keep changes focused, update tests, and ensure CI passes before requesting review.

## License

By contributing, you agree that your contributions will be licensed under the Apache-2.0 License.
