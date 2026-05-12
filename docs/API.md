# Nexus AI Search — API Documentation

Base URL: `https://your-domain.com` (or `http://localhost:8000` for local dev)

## Authentication

Two methods are supported:

### API Key (recommended for production)
```
X-API-Key: nx_live_abc123...
```

### JWT Bearer Token
```
Authorization: Bearer eyJhbGciOi...
```

Obtain a token via `/api/v1/auth/login`.

---

## Endpoints

### Search

#### `GET /api/v1/search`

Search across multiple engines and get aggregated results.

**Parameters:**
| Name | Type | Required | Description |
|------|------|----------|-------------|
| `q` | string | Yes | Search query |
| `engines` | string | No | Comma-separated engine names (default: duckduckgo) |
| `ai` | boolean | No | Include AI answer (default: false) |

**Response:**
```json
{
  "query": "python programming",
  "results": [
    {
      "title": "Welcome to Python.org",
      "url": "https://www.python.org/",
      "snippet": "Python is a versatile programming language...",
      "source": "www.python.org"
    }
  ],
  "ai_answer": null,
  "took_ms": 342
}
```

**Rate limits:**
- Unauthenticated: 10 requests/hour
- Free tier: 100 requests/day
- Pro tier: 10,000 requests/day

---

### AI Answer

#### `POST /api/v1/ai`

Get an AI-generated answer for a query.

**Request body:**
```json
{
  "query": "What is Python?",
  "context": "optional additional context"
}
```

**Response:**
```json
{
  "answer": "Python is a high-level, general-purpose programming language...",
  "provider": "ollama",
  "took_ms": 1250
}
```

**Requires authentication.**

---

### Authentication

#### `POST /api/v1/auth/register`

Register a new user account.

**Request body:**
```json
{
  "email": "user@example.com",
  "password": "securepassword123"
}
```

**Response:**
```json
{
  "id": 1,
  "email": "user@example.com",
  "tier": "free",
  "api_key": "nx_live_abc123...",
  "created_at": "2026-01-15T10:30:00Z"
}
```

---

#### `POST /api/v1/auth/login`

Login and receive a JWT token.

**Request body (form data):**
```
username=user@example.com
password=securepassword123
```

**Response:**
```json
{
  "access_token": "eyJhbGciOi...",
  "token_type": "bearer"
}
```

---

### User

#### `GET /api/v1/user/me`

Get current user information. **Requires authentication.**

**Response:**
```json
{
  "id": 1,
  "email": "user@example.com",
  "tier": "free",
  "is_active": true,
  "created_at": "2026-01-15T10:30:00Z"
}
```

---

#### `POST /api/v1/user/api-key`

Generate a new API key. **Requires authentication.**

**Request body:**
```json
{
  "name": "My App"
}
```

**Response:**
```json
{
  "key": "nx_live_abc123...",
  "name": "My App",
  "created_at": "2026-01-15T10:30:00Z"
}
```

---

### Usage

#### `GET /api/v1/usage`

Get usage statistics for the current period. **Requires authentication.**

**Response:**
```json
{
  "tier": "free",
  "limit": 100,
  "used": 42,
  "remaining": 58,
  "period": "2026-01-15"
}
```

---

## Error Codes

| Code | Description |
|------|-------------|
| 400 | Bad request — missing or invalid parameters |
| 401 | Unauthorized — invalid or missing credentials |
| 403 | Forbidden — tier upgrade required |
| 404 | Not found |
| 429 | Rate limit exceeded — retry after `Retry-After` header |
| 500 | Internal server error |

**Error response format:**
```json
{
  "detail": "Rate limit exceeded. Try again in 3600 seconds."
}
```

---

## SDK Examples

### Python
```python
import requests

headers = {"X-API-Key": "nx_live_abc123..."}
r = requests.get("https://your-domain.com/api/v1/search", 
                  params={"q": "python"}, headers=headers)
data = r.json()
for result in data["results"]:
    print(result["title"], result["url"])
```

### JavaScript
```javascript
const response = await fetch("https://your-domain.com/api/v1/search?q=python", {
  headers: { "X-API-Key": "nx_live_abc123..." }
});
const data = await response.json();
data.results.forEach(r => console.log(r.title, r.url));
```

### cURL
```bash
curl -H "X-API-Key: nx_live_abc123..." \
     "https://your-domain.com/api/v1/search?q=python+programming"
```
