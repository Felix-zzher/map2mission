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
    return [(c.type, Polygon(c.polygon)) for c in constraints]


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