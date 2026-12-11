from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI
from psycopg import Connection
from fastapi.middleware.cors import CORSMiddleware

from src.api.endpoints.v1.address import router as address_router
from src.api.endpoints.v1.booth import router as booth_router
from src.api.endpoints.v1.product import router as product_router
from src.api.dependencies import get_db
from src.api.endpoints.v1.user import router as user_router
from src.connections.postgresql import close_db_pool, open_db_pool
from src.api.endpoints.v1.review import router as review_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    open_db_pool()
    yield
    close_db_pool()


app = FastAPI(title="marketplace Backend API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(user_router)
app.include_router(address_router)
app.include_router(booth_router)
app.include_router(product_router)
app.include_router(review_router)


@app.get("/health")
def health_check(db: Connection = Depends(get_db)):
    result = db.execute("SELECT current_database()").fetchone()
    return {
        "status": "ok",
        "database": result["current_database"],
    }