# Marketplace Backend API

A RESTful backend service for a multi-vendor online marketplace (inspired by Basalam), built with **FastAPI**, **PostgreSQL**, and **Raw SQL (`psycopg`)**. The project uses a clean layered architecture without an ORM to maintain full control over SQL queries, indexing, and database performance.

## Architecture & Tech Stack
- **Framework:** FastAPI + Uvicorn
- **Database:** PostgreSQL 16 (Dockerized)
- **Database Driver:** `psycopg` with connection pooling (Raw SQL)
- **Validation & Configuration:** Pydantic v2 & `pydantic-settings`
- **Authentication & Security:** Argon2id password hashing (`pwdlib[argon2]`), stateless JWT access tokens (`PyJWT` via `HTTPBearer`), opaque SHA-256 refresh tokens with rotation & reuse detection
- **Rate Limiting:** Thread-safe in-memory Sliding Window Log limiter (`collections.deque`, amortized $O(1)$) on auth endpoints
- **Package Manager:** `uv`

The codebase follows a layered structure separating HTTP handling, business rules, and data access:

```text
├── docs/
│   ├── api-design.md       # REST API specification (v1)
│   ├── erd-diagram.pdf     # Database ERD diagram
│   └── wireframes/         # UI wireframes
├── frontend/               # Lightweight vanilla HTML/CSS/JS SPA for local API testing
├── src/
│   ├── api/                # FastAPI routers, dependencies & v1 endpoint handlers
│   ├── services/           # Business logic, authorization & transaction control
│   ├── repositories/       # Parameterized Raw SQL queries
│   ├── schemas/            # Pydantic request/response models
│   ├── connections/        # PostgreSQL connection pool
│   ├── data/
│   │   └── migrations/     # Incremental SQL migrations (e.g., 001_add_auth.sql)
│   ├── utils/              # Argon2id, JWT, refresh token & rate-limiter helpers
│   ├── config.py           # Environment configuration
│   └── app.py              # Application entry point & CORS middleware
├── docker-compose.yml
├── schema.sql
├── .env.example
└── pyproject.toml
```

## Key Features
- **Authentication & Session Security:** Password-based authentication (`/v1/auth/register`, `/v1/auth/login`, `/v1/auth/refresh`, `/v1/auth/logout`) using Argon2id with timing-attack protection, short-lived access tokens (15 min), refresh token rotation (`FOR UPDATE` row locking), family revocation on token reuse, and sliding-window rate limiting (`429 Too Many Requests` with `Retry-After`).
- **User Profiles:** Authenticated profile retrieval and updates (`/v1/users/me`) with email uniqueness enforcement (`409 Conflict`).
- **Address Management:** Full CRUD endpoints for user delivery addresses (`/v1/users/me/addresses`) with strict user-scoped isolation (`404 Not Found` on unauthorized IDs) and order foreign-key protection.
- **Vendor Booths:** Booth creation, merchant management (`/v1/booths/me`) with immutable URL slugs, paginated listing with city filtering, public slug views with aggregated stats (product count, average rating, review count), and owner-only deletion (`403 Forbidden` / `409 Conflict`).
- **Products & Reviews:** Full product CRUD with booth and price-range filtering, owner-only write authorization (`403 Forbidden`), 1–5 star product reviews, and foreign-key conflict handling (`409 Conflict`).
- **Local Test Interface:** Includes a minimal zero-dependency static frontend (`frontend/`) for interactively testing the API alongside Swagger UI.

## Getting Started

1. **Install dependencies:**
   ```bash
   uv sync
   ```

2. **Configure environment variables:**
   Copy `.env.example` to `.env`, set your PostgreSQL credentials, and configure a strong JWT secret (minimum 32 characters):
   ```bash
   uv run python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```
   Required auth variables in `.env`:
   - `JWT_SECRET_KEY` (32+ characters)
   - `JWT_ALGORITHM` (default: `HS256`)
   - `ACCESS_TOKEN_EXPIRE_MINUTES` (default: `15`)
   - `REFRESH_TOKEN_EXPIRE_DAYS` (default: `7`)

3. **Start PostgreSQL with Docker:**
   ```bash
   docker compose up -d
   ```

4. **Apply database schema / migrations:**
   - For a **fresh database**, `schema.sql` contains the full schema (including `password_hash` and `refresh_tokens`).
   - For an **existing database**, apply incremental migrations from `src/data/migrations/`:
     ```bash
     docker compose exec -T db sh -c 'psql -U "${POSTGRES_USER:-postgres}" -d "${POSTGRES_DB:-marketplace}"' < src/data/migrations/001_add_auth.sql
     ```

5. **Run the API server:**
   ```bash
   uv run uvicorn src.app:app --reload
   ```

6. **Explore the API:**
   - Health check: `http://127.0.0.1:8000/health`
   - Swagger UI: `http://127.0.0.1:8000/docs`

7. **Run the test frontend (optional):**
   ```bash
   python -m http.server 5500 --directory frontend
   ```
   Then open `http://127.0.0.1:5500` in your browser.

## Documentation
- [API Design Specification (v1)](docs/api-design.md)
- [Database ERD Diagram](docs/erd-diagram.pdf)
- [Wireframes](docs/wireframes/)