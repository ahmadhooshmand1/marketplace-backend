from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.endpoints.v1.address import router as address_router
from src.api.endpoints.v1.analytics import router as analytics_router
from src.api.endpoints.v1.auth import router as auth_router
from src.api.endpoints.v1.booth import router as booth_router
from src.api.endpoints.v1.cart import router as cart_router
from src.api.endpoints.v1.coupon import router as coupon_router
from src.api.endpoints.v1.order import router as order_router
from src.api.endpoints.v1.product import router as product_router
from src.api.endpoints.v1.review import router as review_router
from src.api.endpoints.v1.user import router as user_router
from src.api.endpoints.v1.wallet import router as wallet_router
from src.connections.postgresql import close_db_pool, open_db_pool, pool
from src.connections.redis import close_redis, open_redis, redis_ping


@asynccontextmanager
async def lifespan(app: FastAPI):
    await open_db_pool()
    await open_redis()
    yield
    await close_redis()
    await close_db_pool()


app = FastAPI(title="Marketplace Backend", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(user_router)
app.include_router(address_router)
app.include_router(booth_router)
app.include_router(product_router)
app.include_router(review_router)
app.include_router(cart_router)
app.include_router(wallet_router)
app.include_router(coupon_router)
app.include_router(order_router)
app.include_router(analytics_router)


@app.get("/health", tags=["Health"])
async def health_check():
    async with pool.connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT current_database() AS db")
            row = await cur.fetchone()
    return {
        "status": "ok",
        "database": row["db"],
        "redis": "ok" if await redis_ping() else "unavailable",
    }
