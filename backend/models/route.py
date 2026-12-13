from pydantic import BaseModel
from typing import List


class RouteResult(BaseModel):
    visited_order: List[str]
    path: List[str]
    geometry: List[List[float]] = []  # 新增：存放 [lng, lat] 列表，供前端画线
    total_cost: float
    warnings: List[str] = []