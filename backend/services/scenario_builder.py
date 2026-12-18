import os
import json
import copy
from backend.models.scenario import Scenario, Point, RoadNode, RoadEdge
from backend.integrations.amap.client import AMapAdapter, _distance_m

ZHANGJIANG_CENTER = (121.599, 31.204)
ZHANGJIANG_RADIUS_M = 3000.0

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


def _nearest_road_node(nodes, lng, lat):
    return min(nodes, key=lambda n: _distance_m(lng, lat, n.lng, n.lat))


def build_scenario_from_amap(keyword: str, use_cache: bool = True) -> Scenario:
    if use_cache and keyword in _SCENARIO_CACHE:
        return copy.deepcopy(_SCENARIO_CACHE[keyword])

    adapter = AMapAdapter()
    pois = adapter.search_poi(
        keyword,
        city="上海",
        limit=4,
        center=ZHANGJIANG_CENTER,
        radius_m=ZHANGJIANG_RADIUS_M,
    )
    if len(pois) < 2:
        raise ValueError(
            f"张江科技园 {int(ZHANGJIANG_RADIUS_M / 1000)}km 内未找到足够 '{keyword}' 地点"
        )

    road_nodes, road_edges = load_road_graph()

    # 吸附到最近的真实道路节点，去重，避免道路外节点和穿建筑连接
    snapped = []
    used_node_ids = set()
    for p in pois:
        n = _nearest_road_node(road_nodes, p["lng"], p["lat"])
        if n.id in used_node_ids:
            continue
        used_node_ids.add(n.id)
        snapped.append((p, n))

    if len(snapped) < 2:
        raise ValueError("POI 吸附到真实道路节点后数量不足，请换个关键词")

    base_poi, base_node = snapped[0]

    base_point = Point(
        id="base-001",
        name=f"演示起点 / 返回点: {base_poi['name']}",
        lng=base_node.lng,
        lat=base_node.lat,
        node_id=base_node.id,
    )

    delivery_points = []
    for i, (poi, node) in enumerate(snapped[1:]):
        delivery_points.append(
            Point(
                id=f"dp-{i+1:03}",
                name=f"配送访问点 {i+1}: {poi['name']}",
                lng=node.lng,
                lat=node.lat,
                node_id=node.id,
            )
        )

    # 不添加任何人工平行辅路；路网完全来自真实道路图
    scenario = Scenario(
        id="dynamic_amap",
        name=f"张江科技园真实道路动态场景: {keyword}",
        base=base_point,
        delivery_points=delivery_points,
        road_nodes=road_nodes,
        road_edges=road_edges,
        constraints=[],
    )

    _SCENARIO_CACHE[keyword] = copy.deepcopy(scenario)
    return scenario