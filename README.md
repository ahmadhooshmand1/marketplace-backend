# Marketplace Backend API

A RESTful backend service for a multi-vendor online marketplace (inspired by Basalam), built with **FastAPI**, **PostgreSQL**, and **Raw SQL (`psycopg`)**. The project uses a clean layered architecture without an ORM to keep full control over SQL queries, indexing, and database performance.

## Architecture & Tech Stack
- **Framework:** FastAPI + Uvicorn
- **Database:** PostgreSQL 16 (Dockerized)
- **Database Driver:** `psycopg` with connection pooling (Raw SQL)
- **Validation & Configuration:** Pydantic v2 & `pydantic-settings`
- **Authentication:** JWT (`PyJWT`) via `HTTPBearer`
- **Package Manager:** `uv`

The codebase follows a layered structure separating HTTP handling, business rules, and data access:

```text
├── docs/
│   ├── api-design.md       # REST API specification (v1)
│   ├── erd-diagram.pdf     # Database ERD diagram
│   └── wireframes/         # UI wireframes
├── frontend/               # Lightweight vanilla HTML/CSS/JS SPA for local API testing
├── src/
│   ├── api/                # FastAPI routers & endpoint handlers
│   ├── services/           # Business logic & validation rules
│   ├── repositories/       # Raw SQL queries
│   ├── schemas/            # Pydantic request/response models
│   ├── connections/        # PostgreSQL connection pool
│   ├── utils/              # JWT & security helpers
│   ├── config.py           # Environment configuration
│   └── app.py              # Application entry point & CORS middleware
├── docker-compose.yml
├── schema.sql
├── .env.example
└── pyproject.toml
```

## Key Features
- **Authentication & User Profiles:** Mobile-based login/registration with JWT authentication and profile management (`/v1/auth/login`, `/v1/users/me`).
- **Address Management:** Full CRUD endpoints for managing user delivery addresses (`/v1/users/me/addresses`).
- **Vendor Booths:** Booth creation, merchant management with immutable URL slugs, paginated listing with city filtering, and public booth views by slug with aggregated stats (product count, average rating, and review count).
- **Products & Reviews:** Full product CRUD with price range and booth filtering, 1–5 star product reviews, and foreign-key conflict handling (`409 Conflict`).
- **Local Test Interface:** Includes a minimal zero-dependency static frontend (`frontend/`) for interactively testing the API alongside Swagger UI.

## Getting Started

1. **Install dependencies:**
   ```bash
   uv sync
   ```

2. **Configure environment variables:**
   Copy `.env.example` to `.env` and set your PostgreSQL credentials and JWT secret.

3. **Start PostgreSQL with Docker:**
   ```bash
   docker compose up -d
   ```

4. **Run the API server:**
   ```bash
   uv run uvicorn src.app:app --reload
   ```

5. **Explore the API:**
   - Health check: `http://127.0.0.1:8000/health`
   - Swagger UI: `http://127.0.0.1:8000/docs`

6. **Run the test frontend (optional):**
   ```bash
   python -m http.server 5500 --directory frontend
   ```
   Then open `http://127.0.0.1:5500` in your browser.

## Documentation
- [API Design Specification (v1)](docs/api-design.md)
- [Database ERD Diagram](docs/erd-diagram.pdf)
- [Wireframes](docs/wireframes/)