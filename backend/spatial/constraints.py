from shapely.geometry import Polygon, Point
from backend.models.scenario import ConstraintZone

COST_MULTIPLIER = {
    "NORMAL": 1.0,
    "SLOW": 1.5,
    "RISK": 3.0,
    "RESTRICTED": float("inf"),
    "TEMPORARY_CLOSED": float("inf"),
}


def build_zone_index(constraints):
    zones = []
    for c in constraints:
        # 兼容字典类型和对象类型
        if isinstance(c, dict):
            zones.append((c["type"], Polygon(c["polygon"])))
        else:
            zones.append((c.type, Polygon(c.polygon)))
    return zones


def point_penalty(lng: float, lat: float, zone_index) -> float:
    pt = Point(lng, lat)
    penalty = 1.0
    for ctype, poly in zone_index:
        if poly.covers(pt):
            m = COST_MULTIPLIER[ctype]
            if m == float("inf"):
                return float("inf")
            penalty = max(penalty, m)
    return penalty