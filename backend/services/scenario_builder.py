from backend.models.scenario import Scenario, Point, RoadNode, RoadEdge
from backend.integrations.amap.client import AMapAdapter
import math

def build_scenario_from_amap(keyword: str) -> Scenario:
    adapter = AMapAdapter()
    # 1. 搜索真实 POI
    pois = adapter.search_poi(keyword, limit=4)
    if len(pois) < 2:
        raise ValueError(f"没有找到足够的 '{keyword}' 相关地点")

    base_poi = pois[0]
    delivery_pois = pois[1:]  # 最多取3个作为配送点

    # 2. 构建节点
    road_nodes = []
    base_point = Point(
        id="base-001", name=f"起点: {base_poi['name']}",
        lng=base_poi['lng'], lat=base_poi['lat'], node_id="n_base"
    )
    road_nodes.append(RoadNode(id="n_base", lng=base_poi['lng'], lat=base_poi['lat']))

    delivery_points = []
    for i, p in enumerate(delivery_pois):
        node_id = f"n_dp{i+1}"
        road_nodes.append(RoadNode(id=node_id, lng=p['lng'], lat=p['lat']))
        delivery_points.append(Point(
            id=f"dp-{i+1:03}", name=p['name'],
            lng=p['lng'], lat=p['lat'], node_id=node_id
        ))

    # 3. 自动生成路网（简单做法：全连接，让 A* 自己选最短的）
    road_edges = []
    node_ids = [n.id for n in road_nodes]
    for i in range(len(node_ids)):
        for j in range(i + 1, len(node_ids)):
            road_edges.append(RoadEdge(from_node=node_ids[i], to_node=node_ids[j]))

    # 4. 构造一个虚拟的施工区（为了演示约束绕行）
    # 在 base 到第一个配送点的正中间放一个限制区
    mid_lng = (base_point.lng + delivery_points[0].lng) / 2
    mid_lat = (base_point.lat + delivery_points[0].lat) / 2
    delta = 0.0005
    constraints = [{
        "id": "c-construction",
        "type": "RESTRICTED",
        "polygon": [
            [mid_lng - delta, mid_lat - delta],
            [mid_lng + delta, mid_lat - delta],
            [mid_lng + delta, mid_lat + delta],
            [mid_lng - delta, mid_lat + delta]
        ]
    }]

    return Scenario(
        id="dynamic_amap",
        name=f"动态生成场景: {keyword}",
        base=base_point,
        delivery_points=delivery_points,
        road_nodes=road_nodes,
        road_edges=road_edges,
        constraints=constraints
    )