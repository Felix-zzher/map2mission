import os
import json
import copy
from backend.models.scenario import Scenario, Point, RoadNode, RoadEdge
from backend.integrations.amap.client import AMapAdapter, _distance_m

ZHANGJIANG_CENTER = (121.599, 31.204)
ZHANGJIANG_RADIUS_M = 3000.0

# POI 到缓存真实道路节点的最大允许吸附距离
MAX_POI_SNAP_DISTANCE_M = 150.0

ROAD_GRAPH_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "data",
    "scenarios",
    "zhangjiang_road_graph.json",
)

_SCENARIO_CACHE = {}


def load_road_graph():
    with open(ROAD_GRAPH_PATH, encoding="utf-8") as f:
        data = json.load(f)
    nodes = [RoadNode(**n) for n in data["nodes"]]
    edges = [RoadEdge(**e) for e in data["edges"]]
    return nodes, edges


def _nearest_road_node_with_dist(nodes, lng, lat):
    nearest = min(
        nodes,
        key=lambda n: _distance_m(lng, lat, n.lng, n.lat),
    )
    dist = _distance_m(lng, lat, nearest.lng, nearest.lat)
    return nearest, dist


def build_scenario_from_amap(keyword: str, use_cache: bool = True) -> Scenario:
    if use_cache and keyword in _SCENARIO_CACHE:
        return copy.deepcopy(_SCENARIO_CACHE[keyword])

    adapter = AMapAdapter()
    pois = adapter.search_poi(
        keyword,
        city="上海",
        limit=6,
        center=ZHANGJIANG_CENTER,
        radius_m=ZHANGJIANG_RADIUS_M,
    )
    if len(pois) < 2:
        raise ValueError(
            f"张江科技园 {int(ZHANGJIANG_RADIUS_M / 1000)}km 内未找到足够 '{keyword}' 地点"
        )

    road_nodes, road_edges = load_road_graph()

    # POI 吸附到最近真实道路节点，并限制最大吸附距离
    snapped = []
    used_node_ids = set()
    rejected = []

    for p in pois:
        node, dist = _nearest_road_node_with_dist(road_nodes, p["lng"], p["lat"])
        if dist > MAX_POI_SNAP_DISTANCE_M:
            rejected.append(f"{p['name']}({dist:.0f}m)")
            continue
        if node.id in used_node_ids:
            continue
        used_node_ids.add(node.id)
        snapped.append((p, node))

    if len(snapped) < 2:
        reason = (
            f"POI 吸附到真实道路节点后数量不足（阈值 {MAX_POI_SNAP_DISTANCE_M:.0f}m）。"
            f"被过滤: {', '.join(rejected[:3]) if rejected else '无'}"
        )
        raise ValueError(reason)

    base_poi, base_node = snapped[0]

    base_point = Point(
        id="base-001",
        name=f"{base_poi['name']}",
        lng=base_node.lng,
        lat=base_node.lat,
        node_id=base_node.id,
    )

    delivery_points = []
    for i, (poi, node) in enumerate(snapped[1:]):
        delivery_points.append(
            Point(
                id=f"dp-{i + 1:03}",
                name=f"{poi['name']}",
                lng=node.lng,
                lat=node.lat,
                node_id=node.id,
            )
        )

    scenario = Scenario(
        id="dynamic_amap",
        name=f"张江局部道路图动态场景: {keyword}",
        base=base_point,
        delivery_points=delivery_points,
        road_nodes=road_nodes,
        road_edges=road_edges,
        constraints=[],
    )

    _SCENARIO_CACHE[keyword] = copy.deepcopy(scenario)
    return scenario