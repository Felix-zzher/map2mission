import math
import networkx as nx
from shapely.geometry import LineString
from backend.models.scenario import Scenario
from backend.spatial.constraints import build_zone_index

METERS_PER_DEGREE = 111_000


def _distance_m(lng1, lat1, lng2, lat2):
    mid_lat = (lat1 + lat2) / 2
    dx = (lng2 - lng1) * METERS_PER_DEGREE * math.cos(math.radians(mid_lat))
    dy = (lat2 - lat1) * METERS_PER_DEGREE
    return math.hypot(dx, dy)


def build_graph(scenario: Scenario) -> nx.Graph:
    g = nx.Graph()
    for node in scenario.road_nodes:
        g.add_node(node.id, lng=node.lng, lat=node.lat)

    zone_index = build_zone_index(scenario.constraints)

    for edge in scenario.road_edges:
        if edge.from_node not in g.nodes or edge.to_node not in g.nodes:
            continue

        n1 = g.nodes[edge.from_node]
        n2 = g.nodes[edge.to_node]

        if n1["lng"] == n2["lng"] and n1["lat"] == n2["lat"]:
            continue

        line = LineString([(n1["lng"], n1["lat"]), (n2["lng"], n2["lat"])])

        blocked = False
        multiplier = 1.0

        for ctype, poly in zone_index:
            if line.intersects(poly):
                m = {
                    "NORMAL": 1.0,
                    "SLOW": 1.5,
                    "RISK": 3.0,
                    "RESTRICTED": float("inf"),
                    "TEMPORARY_CLOSED": float("inf"),
                }.get(ctype, 1.0)

                if m == float("inf"):
                    blocked = True
                    break
                multiplier = max(multiplier, m)

        if blocked:
            continue

        base_weight = _distance_m(n1["lng"], n1["lat"], n2["lng"], n2["lat"])
        g.add_edge(edge.from_node, edge.to_node, weight=base_weight * multiplier)

    return g