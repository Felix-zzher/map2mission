import copy
from backend.models.scenario import Scenario, Point, RoadNode, RoadEdge
from backend.integrations.amap.client import AMapAdapter

# 张江科技园中心与 周围3 公里半径内的区域
ZHANGJIANG_CENTER = (121.599, 31.204)
ZHANGJIANG_RADIUS_M = 3000.0

_SCENARIO_CACHE = {}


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
            f"在张江科技园方圆 {int(ZHANGJIANG_RADIUS_M / 1000)} 公里内未找到足够的 '{keyword}' 相关地点"
        )

    base_poi = pois[0]
    delivery_pois = pois[1:]

    road_nodes = []
    road_edges = []

    base_point = Point(
        id="base-001",
        name=f"演示起点 / 返回点: {base_poi['name']}",
        lng=base_poi["lng"],
        lat=base_poi["lat"],
        node_id="n_base",
    )
    road_nodes.append(RoadNode(id="n_base", lng=base_poi["lng"], lat=base_poi["lat"]))

    delivery_points = []
    for i, p in enumerate(delivery_pois):
        node_id = f"n_dp{i + 1}"
        road_nodes.append(RoadNode(id=node_id, lng=p["lng"], lat=p["lat"]))
        delivery_points.append(
            Point(
                id=f"dp-{i + 1:03}",
                name=f"配送访问点 {i + 1}: {p['name']}",
                lng=p["lng"],
                lat=p["lat"],
                node_id=node_id,
            )
        )

    # 主路线来自高德真实导航折线参考；辅路为简化仿真平行通道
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
        offset_dist = 0.00035  # 约 35m，仿真平行辅路偏移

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

        for j in range(len(main_nids) - 1):
            road_edges.append(RoadEdge(from_node=main_nids[j], to_node=main_nids[j + 1]))

        for j in range(len(offset_nids) - 1):
            road_edges.append(RoadEdge(from_node=offset_nids[j], to_node=offset_nids[j + 1]))

        for j in range(len(main_nids)):
            road_edges.append(RoadEdge(from_node=main_nids[j], to_node=offset_nids[j]))

        road_edges.append(RoadEdge(from_node=p1.node_id, to_node=main_nids[0]))
        road_edges.append(RoadEdge(from_node=p1.node_id, to_node=offset_nids[0]))

        road_edges.append(RoadEdge(from_node=main_nids[-1], to_node=p2.node_id))
        road_edges.append(RoadEdge(from_node=offset_nids[-1], to_node=p2.node_id))

    # 初始 RISK 风险区（演示约束成本）
    mid_lng = (base_point.lng + delivery_points[0].lng) / 2
    mid_lat = (base_point.lat + delivery_points[0].lat) / 2
    constraints = [
        {
            "id": "c-risk",
            "type": "RISK",
            "polygon": [
                [mid_lng - 0.00015, mid_lat - 0.00015],
                [mid_lng + 0.00015, mid_lat - 0.00015],
                [mid_lng + 0.00015, mid_lat + 0.00015],
                [mid_lng - 0.00015, mid_lat + 0.00015],
            ],
        }
    ]

    scenario = Scenario(
        id="dynamic_amap",
        name=f"张江科技园 3km 动态场景: {keyword}",
        base=base_point,
        delivery_points=delivery_points,
        road_nodes=road_nodes,
        road_edges=road_edges,
        constraints=constraints,
    )

    _SCENARIO_CACHE[keyword] = copy.deepcopy(scenario)
    return scenario