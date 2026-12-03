import math
import networkx as nx
from backend.models.scenario import Scenario
from backend.spatial.constraints import build_zone_index, point_penalty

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
        n1 = g.nodes[edge.from_node]
        n2 = g.nodes[edge.to_node]
        mid_lng = (n1["lng"] + n2["lng"]) / 2
        mid_lat = (n1["lat"] + n2["lat"]) / 2
        multiplier = point_penalty(mid_lng, mid_lat, zone_index)

        # 不可通行边直接不加入图，A* 自然绕行
        if multiplier == float("inf"):
            continue

        base_weight = _distance_m(n1["lng"], n1["lat"], n2["lng"], n2["lat"])
        g.add_edge(edge.from_node, edge.to_node, weight=base_weight * multiplier)

    return g