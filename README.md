# AgriVibe

## Requirements

- Python 3.12 and [uv](https://docs.astral.sh/uv/)
- Docker with Compose v2
- OpenAI and Pinecone API keys
- Copernicus Data Space OAuth client credentials

## Run locally

```bash
cd fieldsat
uv sync
cp .env.example .env
uv run fieldsat --transport http --port 8001
```

```bash
cd backend
uv sync
cp .env.example .env
uv run fastapi dev
```

```bash
cd frontend
uv sync
cp .env.example .env
AGRIVIBE_BACKEND_MODE=lesson2 uv run python app.py
```

## Run with Docker Compose

```bash
cp .env.example .env
docker compose up -d --build
```

The app runs at http://localhost:7860.

## Tests

```bash
cd backend && uv run pytest
cd frontend && uv run pytest
cd fieldsat && uv run pytest
```

---

## Final Project Extensions

This fork implements Case 5 (Ask First) and Case 7
(Language Layer - Sinhala).

### Live application

http://32.237.93.174:7860

### Documentation

- [Extension design](docs/extension.md)
- [Evaluation report](docs/evaluation.md)
- [Architecture diagrams](docs/architecture.md)
- [Deployment guide](docs/deployment.md)

### Verification

- Backend: 86 automated tests passed.
- FieldSat: 55 automated tests passed.
- Frontend: 45 automated tests passed in fullstack test mode.
- Golden dataset: 23 scenarios.
- Full golden evaluation: 91.3%, followed by two successful
  targeted retests.
- CI smoke evaluation: 100%.
- Production deployment: AWS EC2 with Docker Compose.

### Local testing

Run `uv sync` and `uv run pytest -q` from each service directory.

For the frontend test suite, use fullstack test mode.

The deployed application uses lesson2 mode.

No additional environment variables are required specifically
for the two extensions.

### Demo video

[Watch the AgriVibe Final Project Demo](https://drive.google.com/file/d/1WynQi4nZ4vWAHfx70YrLhWg56XNLwC8p/view?usp=sharing)

Duration: 7 minutes and 46 seconds.

