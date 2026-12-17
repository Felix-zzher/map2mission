from pydantic import BaseModel
from typing import List, Dict, Any


class RouteResult(BaseModel):
    visited_order: List[str]
    path: List[str]
    geometry: List[List[float]] = []
    total_cost: float
    warnings: List[str] = []

    # P1 展示与论文埋点字段
    keyword: str = ""
    distance_m: float = 0.0
    planning_time_ms: float = 0.0
    constraint_summary: List[str] = []
    pois: List[Dict[str, Any]] = []
    is_replanned: bool = False