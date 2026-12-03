from pydantic import BaseModel
from typing import List, Literal

ConstraintType = Literal["NORMAL", "SLOW", "RISK", "RESTRICTED", "TEMPORARY_CLOSED"]


class Point(BaseModel):
    id: str
    name: str
    lng: float
    lat: float
    node_id: str


class ConstraintZone(BaseModel):
    id: str
    type: ConstraintType
    polygon: List[List[float]]


class RoadNode(BaseModel):
    id: str
    lng: float
    lat: float


class RoadEdge(BaseModel):
    from_node: str
    to_node: str


class Scenario(BaseModel):
    id: str
    name: str
    base: Point
    delivery_points: List[Point]
    road_nodes: List[RoadNode]
    road_edges: List[RoadEdge]
    constraints: List[ConstraintZone]