from pydantic import BaseModel


class TopProductStat(BaseModel):
    product_id: int
    booth_id: int
    title: str
    units_sold: int
    revenue: int


class BoothSalesStatsResponse(BaseModel):
    booth_id: int
    total_orders: int
    total_items_sold: int
    total_revenue: int
    avg_order_value: float
    top_products: list[TopProductStat]
    cache_hit: bool
    cache_strategy: str


class PlatformStatsResponse(BaseModel):
    total_orders: int
    total_revenue: int
    avg_order_value: float
    top_selling_products: list[TopProductStat]
    cache_hit: bool
    cache_strategy: str
