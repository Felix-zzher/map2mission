from pydantic import BaseModel
from typing import List


class RouteResult(BaseModel):
    visited_order: List[str]
    path: List[str]
    total_cost: float
    warnings: List[str] = []