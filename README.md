# Nexus AI Search

<p align="center">
  <strong>🔍 Open-source search aggregation API with AI-powered answers</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11+-blue?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/docker-ready-2496ED?logo=docker&logoColor=white" alt="Docker Ready">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="MIT License">
  <img src="https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white" alt="FastAPI">
</p>

---

**Nexus AI Search** is a self-hosted search aggregation API that queries multiple search engines and returns AI-powered answers. Build search into your app in minutes with a clean REST API, tiered rate limiting, and a beautiful built-in web UI.

## ✨ Features

- **Multi-Engine Search** — Aggregates results from DuckDuckGo (more engines coming)
- **AI-Powered Answers** — Get summarized answers using Ollama (local) or OpenAI
- **REST API** — Clean, versioned API with JSON responses
- **Tiered Rate Limiting** — Free (100/day), Pro (10K/day), Enterprise (custom)
- **API Key & JWT Auth** — Flexible authentication for every use case
- **Built-in Web UI** — Beautiful dark-theme search interface with multiple themes
- **Voice Search** — Browser-based speech recognition
- **Search History** — Local history tracking with export
- **Self-Hostable** — Docker, Render, Fly.io, Railway ready
- **MIT Licensed** — Use it however you want

## 🚀 Quick Start

### Local Development

```bash
# Clone the repo
git clone https://github.com/your-org/nexus-search.git
cd nexus-search

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment config
cp .env.example .env

# Initialize the database
nexus init-db

# Start the server
nexus serve
```

Open [http://localhost:8000](http://localhost:8000) for the web UI, or [http://localhost:8000/docs](http://localhost:8000/docs) for the API docs.

### Docker

```bash
# Build and run
docker compose up --build

# Or standalone
docker build -t nexus-search .
docker run -p 8000:8000 -v nexus-data:/app/data nexus-search
```

### First API Call

```bash
# Search (no auth required, rate-limited)
curl "http://localhost:8000/api/v1/search?q=python+programming"

# Register an account
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "you@example.com", "password": "yourpassword"}'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "you@example.com", "password": "yourpassword"}"

# Use the JWT token for authenticated requests
curl http://localhost:8000/api/v1/search?q=hello \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

## 📖 API Documentation

| Endpoint | Method | Auth | Description |
|---|---|---|---|
| `/api/v1/search?q=...` | GET | Optional | Search across engines |
| `/api/v1/ai` | POST | Required | Get AI-powered answer |
| `/api/v1/auth/register` | POST | — | Create account |
| `/api/v1/auth/login` | POST | — | Login, get JWT |
| `/api/v1/user/me` | GET | Required | Current user info |
| `/api/v1/user/api-key` | POST | Required | Generate API key |
| `/api/v1/usage` | GET | Required | Usage statistics |

### Authentication

Nexus supports two authentication methods:

1. **JWT Bearer Token** — Obtain via `/api/v1/auth/login`, pass as `Authorization: Bearer <token>`
2. **API Key Header** — Generate via `/api/v1/user/api-key`, pass as `X-API-Key: <key>`

### Rate Limits

| Tier | Limit | Search | AI Answers |
|---|---|---|---|
| Unauthenticated | 10 requests/hour | ✅ | ❌ |
| Free | 100 requests/day | ✅ | ✅ |
| Pro | 10,000 requests/day | ✅ | ✅ |
| Enterprise | Custom | ✅ | ✅ |

Full API documentation is available at `/docs` (Swagger UI) and `/redoc` (ReDoc) when the server is running.

See [docs/API.md](docs/API.md) for detailed endpoint documentation with examples.

## 🏠 Self-Hosting

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./nexus.db` | Database connection string |
| `SECRET_KEY` | random | JWT signing key (set in production!) |
| `AI_PROVIDER` | `ollama` | AI backend: `ollama` or `openai` |
| `OLLAMA_URL` | `http://localhost:11434` | Ollama server URL |
| `OPENAI_API_KEY` | — | OpenAI API key (if using OpenAI) |
| `FREE_TIER_LIMIT` | `100` | Daily search limit for free tier |
| `PRO_TIER_LIMIT` | `10000` | Daily search limit for pro tier |
| `CORS_ORIGINS` | `*` | Allowed CORS origins |

### Deploy to Render

```bash
# Push to GitHub, then use render.yaml
render blueprint launch
```

### Deploy to Fly.io

```bash
fly launch
fly secrets set SECRET_KEY=$(openssl rand -hex 32)
fly deploy
```

### With Ollama (Local AI)

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Pull a model
ollama pull llama3

# Nexus will auto-detect Ollama at localhost:11434
```

## 🤝 Contributing

Contributions are welcome! Here's how:

1. **Fork** the repository
2. **Create** a feature branch (`git checkout -b feature/amazing-thing`)
3. **Commit** your changes (`git commit -m 'Add amazing thing'`)
4. **Push** to the branch (`git push origin feature/amazing-thing`)
5. **Open** a Pull Request

### Development Setup

```bash
# Install dev dependencies
pip install -r requirements.txt
pip install pytest pytest-asyncio httpx

# Run tests
pytest tests/ -v

# Run with auto-reload
uvicorn nexus.api.app:app --reload
```

### Ideas for Contributions

- Add more search engines (Brave, SearXNG, Google)
- Improve AI answer quality with better prompting
- Add WebSocket support for streaming AI responses
- Build admin dashboard
- Add PostgreSQL support
- Implement search result caching

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<p align="center">
  Built with ❤️ by the open-source community
</p>
