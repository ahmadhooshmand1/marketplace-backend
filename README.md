# Marketplace Backend API

A high-throughput RESTful backend service for a multi-vendor online marketplace (inspired by Basalam), built with **FastAPI**, **PostgreSQL 16**, **Redis 7**, and **Raw Async SQL (`psycopg`)**. The project uses a layered monolith architecture without an ORM to maintain full control over query plans, row-level locking, indexing, and caching.

## Architecture & Tech Stack
- **Framework & Runtime:** FastAPI + Uvicorn (fully asynchronous via `async/await` and `run.py` with Windows `SelectorEventLoop` support)
- **Database:** PostgreSQL 16 (Dockerized) with `pg_trgm` extension
- **Database Driver:** `psycopg` with `AsyncConnectionPool` (Raw parameterized SQL, no ORM)
- **Caching:** Redis 7 (Dockerized, `allkeys-lru`) via `redis.asyncio` using Cache-Aside (TTL and write-triggered invalidation)
- **Validation & Configuration:** Pydantic v2 & `pydantic-settings`
- **Authentication & Security:** Argon2id password hashing (`pwdlib[argon2]`) offloaded via `asyncio.to_thread`, stateless JWT access tokens (`PyJWT` via `HTTPBearer`), opaque SHA-256 refresh tokens with `FOR UPDATE` rotation and family reuse detection
- **Rate Limiting:** Thread-safe in-memory Sliding Window Log limiter (`collections.deque`, amortized O(1)) on auth endpoints
- **Seeding & Load Testing:** Bulk data generator (`COPY ... FROM STDIN` + `Faker`) and `Locust` load-test suites
- **Package Manager:** `uv`

The codebase follows a 4-layer structure separating HTTP handling, business rules, and data access:

```text
├── docs/
│   ├── api-design.md           # REST API specification (v1)
│   ├── erd-diagram.pdf         # Database ERD diagram
│   └── wireframes/             # UI wireframes
├── frontend/                   # Lightweight vanilla HTML/CSS/JS SPA for local API testing
├── scripts/
│   └── seed.py                 # Bulk dataset seeder (empty, 150k, 1m, 3m presets via COPY)
├── src/
│   ├── api/                    # FastAPI routers, async dependencies & v1 endpoints
│   ├── services/               # Business logic, authorization, transactions & cache logic
│   ├── repositories/           # Parameterized Raw SQL queries
│   ├── schemas/                # Pydantic v2 request/response models
│   ├── connections/            # Async PostgreSQL pool & async Redis client
│   ├── data/
│   │   └── migrations/         # Incremental SQL migrations
│   ├── utils/                  # Argon2id, JWT, refresh token & rate-limiter helpers
│   ├── config.py               # Environment settings
│   └── app.py                  # FastAPI entry point, lifespan hooks & CORS middleware
├── docker-compose.yml          # PostgreSQL 16 + Redis 7 services
├── locustfile.py               # Core marketplace load-test scenario
├── locust_analytics.py         # Analytics & Redis cache benchmark scenario
├── run.py                      # Cross-platform Uvicorn launcher
├── schema.sql                  # Full 13-table schema with B-Tree, covering & GIN indexes
├── .env.example
└── pyproject.toml
```

## Key Features
- **Authentication & Session Security:** Password-based auth (`/v1/auth/register`, `/v1/auth/login`, `/v1/auth/refresh`, `/v1/auth/logout`) using Argon2id with timing-attack protection and zero DB connection holding during hashing, 15-minute JWT access tokens, refresh token rotation (`FOR UPDATE`), family revocation on token reuse, and sliding-window rate limiting (`429 Too Many Requests` with `Retry-After`).
- **User Profiles & Addresses:** Authenticated profile management (`/v1/users/me`) and delivery address CRUD (`/v1/users/me/addresses`) with user-scoped isolation (`404 Not Found` on unauthorized IDs) and order foreign-key protection.
- **Vendor Booths:** Merchant booth creation and management (`/v1/booths/me`) with immutable URL slugs, paginated city-filtered listing, public slug pages with single-query aggregated stats (product count, average rating, review count), and owner-only authorization (`403 Forbidden`).
- **Products, Search & Reviews:** Product CRUD with dynamic SQL filtering (`booth_id`, `min_price`, `max_price`, `city`, `min_rating`, full-text `q`), whitelisted sorting (`newest`, `price_asc`, `price_desc`, `best_selling`, `top_rated`), and 1–5 star reviews.
- **Shopping Cart:** Upsert-based cart management (`/v1/cart`) using `ON CONFLICT (cart_id, product_id)`, stock validation, and `is_saved_for_later` support.
- **Idempotent Wallet:** Balance inquiries, deposits, and transaction history (`/v1/wallet`) protected by row-level `FOR UPDATE` locks and unique `idempotency_key` constraints to prevent duplicate deposits or double charges.
- **Discount Coupons:** Booth-scoped coupon creation, minimum-order validation, and discount calculation (`/v1/coupons`).
- **Atomic Order Checkout:** Single ACID transaction (`/v1/orders`) that locks products in deterministic ascending ID order (`ORDER BY id ASC FOR UPDATE`) to prevent deadlocks and overselling, computes server-side totals/shipping/service fees, debits the wallet, records `price_at_purchase`, and clears active cart items. Includes user and booth order listings with product-title search (`q`) and vendor status updates.
- **Analytics & Redis Caching:** Heavy aggregation endpoints using Cache-Aside:
  - `GET /v1/analytics/platform` — platform-wide totals, AOV, and top 10 selling products (cached with 60s TTL).
  - `GET /v1/analytics/booths/me/sales` — vendor sales summary and top 5 products (cached without TTL and explicitly invalidated on order creation or status updates).

## Database Indexing & Optimization
All performance-critical queries avoid sequential scans via targeted indexing in `schema.sql`:
- **Composite B-Tree Indexes:** `(created_at DESC, price)`, `(price ASC, id DESC)`, `(booth_id, created_at DESC)`, `(city, created_at DESC)`, `(user_id, created_at DESC, id DESC)`, and `(wallet_id, created_at DESC, id DESC)`.
- **Covering Indexes (`INCLUDE`):** `product_reviews (product_id) INCLUDE (rating)` and `order_items (product_id) INCLUDE (quantity)` for index-only aggregations.
- **Trigram GIN Index:** `products USING GIN (title gin_trgm_ops)` via `pg_trgm` for fast substring `ILIKE` search.

## Performance Benchmarks

### 1. Core API Load Tests (Async + Decoupled Argon2id + B-Tree Indexes)
Measured with `locustfile.py` (60s duration, full Argon2id authentication enabled):

| Dataset & Concurrency | Requests | Error Rate | Throughput (Avg / Steady) | Overall `p50` / `p95` | `price_filter` `p50` / `p95` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline (Pre-Phase 4, `150k`, 200u, Sync)** | 828 | 3.74% (`500`) | 19.97 req/s | 38 ms / 560 ms (`p99`: 30s) | — |
| **`150k` — 200 users (Optimized)** | 11,007 | 0.00% | 184.23 / ~215 req/s | 4 ms / 19 ms | 4 ms / 13 ms |
| **`150k` — 400 users (Optimized)** | 21,540 | 0.00% | 360.23 / ~430 req/s | 7 ms / 150 ms | 7 ms / 100 ms |
| **`1m` products — 200 users (Optimized)** | 10,907 | 0.00% | 182.89 / ~215 req/s | 5 ms / 19 ms | 5 ms / 14 ms |
| **`3m` products — 200 users (Optimized)** | 11,027 | 0.00% | 184.59 / ~215 req/s | 5 ms / 20 ms | 4 ms / 13 ms |

### 2. Analytics & Redis Cache-Aside Benchmark
Measured with `locust_analytics.py` (100 users, 45s duration, `150k` products + `100k` orders / `200k` order items):

| Mode | Requests | Throughput (Avg / Steady) | `/v1/analytics/platform` (`p50` / `p95`) | `/v1/analytics/booths/me/sales` (`p50` / `p95`) | Error Rate |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Without Cache (`CACHE_ENABLED=false`)** | 3,382 | 76.49 / ~82 req/s | 1,100 ms / 1,500 ms | 370 ms / 560 ms | 0.00% |
| **With Redis (`CACHE_ENABLED=true`)** | 7,837 | 176.10 / ~200 req/s | **5 ms / 16 ms** (220x median) | **9 ms / 21 ms** (41x median) | 0.00% |

## Getting Started

1. **Install dependencies:**
   ```bash
   uv sync
   ```

2. **Configure environment variables:**
   Copy `.env.example` to `.env`, set PostgreSQL credentials, and generate a strong JWT secret (32+ characters):
   ```bash
   uv run python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```
   Key variables in `.env`:
   - `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`, `POSTGRES_PORT`
   - `JWT_SECRET_KEY` (32+ characters), `JWT_ALGORITHM` (`HS256`), `ACCESS_TOKEN_EXPIRE_MINUTES` (`15`), `REFRESH_TOKEN_EXPIRE_DAYS` (`7`)
   - `REDIS_URL` (default: `redis://127.0.0.1:6379/0`)
   - `CACHE_ENABLED` (default: `true`), `PLATFORM_CACHE_TTL_SECONDS` (default: `60`)
   - `RATE_LIMIT_ENABLED` (default: `true`)

3. **Start PostgreSQL and Redis with Docker:**
   ```bash
   docker compose up -d
   ```

4. **Apply database schema (fresh databases load `schema.sql` automatically via Docker entrypoint):**
   If updating an existing database, apply `schema.sql` or incremental migrations from `src/data/migrations/`.

5. **Seed sample data (optional):**
   Supports `empty`, `150k`, `1m`, and `3m` presets (seeds users, addresses, booths, products, reviews, wallets, coupons, orders, and order items):
   ```bash
   uv run python scripts/seed.py 150k
   ```

6. **Run the API server:**
   ```bash
   uv run python run.py
   ```
   *(Pass `--reload` during local development. `run.py` enforces `SelectorEventLoop` on Windows for async `psycopg` compatibility.)*

7. **Explore the API:**
   - Health check (PostgreSQL + Redis): `http://127.0.0.1:8000/health`
   - Swagger UI: `http://127.0.0.1:8000/docs`

8. **Run Load Tests (optional):**
   Disable rate limiting temporarily in the server terminal (`RATE_LIMIT_ENABLED=false`), then run:
   ```bash
   # Core marketplace load test
   uv run locust --headless -u 200 -r 10 -t 60s --host [http://127.0.0.1:8000](http://127.0.0.1:8000)

   # Analytics & Redis cache benchmark
   uv run locust -f locust_analytics.py --headless -u 100 -r 10 -t 45s --host [http://127.0.0.1:8000](http://127.0.0.1:8000)
   ```

9. **Run the local test frontend (optional):**
   ```bash
   python -m http.server 5500 --directory frontend
   ```
   Then open `http://127.0.0.1:5500` in your browser.

## Documentation
- [API Design Specification (v1)](docs/api-design.md)
- [Database ERD Diagram](docs/erd-diagram.pdf)
- [Wireframes](docs/wireframes/)
