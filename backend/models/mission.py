from pydantic import BaseModel
from typing import List, Optional

class MissionRequest(BaseModel):
    scenario_id: str
    delivery_order: List[str]

class TextRequest(BaseModel):
    text: str

class ReplanRequest(BaseModel):
    keyword: str
    closed_polygon: Optional[List[List[float]]] = None