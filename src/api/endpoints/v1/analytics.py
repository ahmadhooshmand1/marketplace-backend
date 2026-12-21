from fastapi import APIRouter, Depends
from psycopg import AsyncConnection

from src.api.dependencies import get_db
from src.schemas.analytics import BoothSalesStatsResponse, PlatformStatsResponse
from src.services import analytics as analytics_service
from src.utils.security import get_current_user_id

router = APIRouter(prefix="/v1/analytics", tags=["Analytics"])


@router.get("/booths/me/sales", response_model=BoothSalesStatsResponse)
async def get_my_booth_sales_stats(
    user_id: int = Depends(get_current_user_id),
    db: AsyncConnection = Depends(get_db),
):
    return await analytics_service.get_my_booth_sales_stats(db, user_id)


@router.get("/platform", response_model=PlatformStatsResponse)
async def get_platform_stats(
    db: AsyncConnection = Depends(get_db),
):
    return await analytics_service.get_platform_stats(db)
