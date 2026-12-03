from pydantic import BaseModel
from typing import List


class MissionRequest(BaseModel):
    scenario_id: str
    delivery_order: List[str]