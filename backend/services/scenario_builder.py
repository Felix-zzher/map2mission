import copy
from backend.models.scenario import Scenario, Point, RoadNode, RoadEdge
from backend.integrations.amap.client import AMapAdapter

# 内存缓存：同一个 keyword 重规划时复用基础场景，减少高德波动与延迟
_SCENARIO_CACHE = {}


def build_scenario_from_amap(keyword: str, use_cache: bool = True) -> Scenario:
    if use_cache and keyword in _SCENARIO_CACHE:
        return copy.deepcopy(_SCENARIO_CACHE[keyword])

    adapter = AMapAdapter()
    pois = adapter.search_poi(keyword, limit=4)
    if len(pois) < 2:
        raise ValueError(f"没有找到足够的 '{keyword}' 相关地点，请换个词")

    base_poi = pois[0]
    delivery_pois = pois[1:]

    road_nodes = []
    road_edges = []

    base_point = Point(
        id="base-001",
        name=f"起点: {base_poi['name']}",
        lng=base_poi["lng"],
        lat=base_poi["lat"],
        node_id="n_base",
    )
    road_nodes.append(RoadNode(id="n_base", lng=base_poi["lng"], lat=base_poi["lat"]))

    delivery_points = []
    for i, p in enumerate(delivery_pois):
        node_id = f"n_dp{i+1}"
        road_nodes.append(RoadNode(id=node_id, lng=p["lng"], lat=p["lat"]))
        delivery_points.append(
            Point(
                id=f"dp-{i+1:03}",
                name=p["name"],
                lng=p["lng"],
                lat=p["lat"],
                node_id=node_id,
            )
        )

    # 真实轨迹 + 主辅路双线模型
    sequence = [base_point] + delivery_points + [base_point]

    for i in range(len(sequence) - 1):
        p1 = sequence[i]
        p2 = sequence[i + 1]

        coords = adapter.get_driving_path(p1.lng, p1.lat, p2.lng, p2.lat)

        if not coords or len(coords) < 2:
            print(f"Warning: 高德未返回有效路径 {p1.id} -> {p2.id}，使用插值直线兜底")
            coords = []
            for step in range(11):
                lng = p1.lng + (p2.lng - p1.lng) * (step / 10.0)
                lat = p1.lat + (p2.lat - p1.lat) * (step / 10.0)
                coords.append((lng, lat))

        main_nids = []
        offset_nids = []
        offset_dist = 0.0004  # 辅路偏移约 40m

        for j, (lng, lat) in enumerate(coords):
            main_nid = f"m_{i}_{j}"
            road_nodes.append(RoadNode(id=main_nid, lng=lng, lat=lat))
            main_nids.append(main_nid)

            if j < len(coords) - 1:
                dx = coords[j + 1][0] - lng
                dy = coords[j + 1][1] - lat
            else:
                dx = lng - coords[j - 1][0]
                dy = lat - coords[j - 1][1]

            length = (dx * dx + dy * dy) ** 0.5
            if length > 0:
                perp_x = -dy / length
                perp_y = dx / length
                off_lng = lng + perp_x * offset_dist
                off_lat = lat + perp_y * offset_dist
            else:
                off_lng, off_lat = lng, lat

            off_nid = f"o_{i}_{j}"
            road_nodes.append(RoadNode(id=off_nid, lng=off_lng, lat=off_lat))
            offset_nids.append(off_nid)

        # 主路连接
        for j in range(len(main_nids) - 1):
            road_edges.append(RoadEdge(from_node=main_nids[j], to_node=main_nids[j + 1]))

        # 辅路连接
        for j in range(len(offset_nids) - 1):
            road_edges.append(RoadEdge(from_node=offset_nids[j], to_node=offset_nids[j + 1]))

        # 主辅路横向连接（梯子）
        for j in range(len(main_nids)):
            road_edges.append(RoadEdge(from_node=main_nids[j], to_node=offset_nids[j]))

        # 起点接入主/辅路
        road_edges.append(RoadEdge(from_node=p1.node_id, to_node=main_nids[0]))
        road_edges.append(RoadEdge(from_node=p1.node_id, to_node=offset_nids[0]))

        # 终点接入主/辅路
        road_edges.append(RoadEdge(from_node=main_nids[-1], to_node=p2.node_id))
        road_edges.append(RoadEdge(from_node=offset_nids[-1], to_node=p2.node_id))

    # 初始风险区（演示 RISK 约束）
    mid_lng = (base_point.lng + delivery_points[0].lng) / 2
    mid_lat = (base_point.lat + delivery_points[0].lat) / 2
    constraints = [
        {
            "id": "c-risk",
            "type": "RISK",
            "polygon": [
                [mid_lng - 0.0002, mid_lat - 0.0002],
                [mid_lng + 0.0002, mid_lat - 0.0002],
                [mid_lng + 0.0002, mid_lat + 0.0002],
                [mid_lng - 0.0002, mid_lat + 0.0002],
            ],
        }
    ]

    scenario = Scenario(
        id="dynamic_amap",
        name=f"动态生成场景: {keyword}",
        base=base_point,
        delivery_points=delivery_points,
        road_nodes=road_nodes,
        road_edges=road_edges,
        constraints=constraints,
    )

    _SCENARIO_CACHE[keyword] = copy.deepcopy(scenario)
    return scenario