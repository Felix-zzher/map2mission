from backend.models.scenario import Scenario, Point, RoadNode, RoadEdge
from backend.integrations.amap.client import AMapAdapter

def build_scenario_from_amap(keyword: str) -> Scenario:
    adapter = AMapAdapter()
    pois = adapter.search_poi(keyword, limit=4)
    if len(pois) < 2:
        raise ValueError(f"没有找到足够的 '{keyword}' 相关地点，请换个词")

    base_poi = pois[0]
    delivery_pois = pois[1:] 

    road_nodes = []
    road_edges = []
    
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

    sequence = [base_point] + delivery_points + [base_point]
    
    for i in range(len(sequence) - 1):
        p1 = sequence[i]
        p2 = sequence[i+1]
        
        coords = adapter.get_driving_path(p1.lng, p1.lat, p2.lng, p2.lat)
        
        if not coords or len(coords) < 2:
            print(f"Warning: 高德未返回有效路径 {p1.id} -> {p2.id}，使用直线兜底")
            coords = []
            for step in range(11):
                lng = p1.lng + (p2.lng - p1.lng) * (step / 10.0)
                lat = p1.lat + (p2.lat - p1.lat) * (step / 10.0)
                coords.append((lng, lat))

        main_nids = []
        offset_nids = []
        offset_dist = 0.0004  # 辅路偏移距离，大约 40 米

        for j, (lng, lat) in enumerate(coords):
            main_nid = f"m_{i}_{j}"
            road_nodes.append(RoadNode(id=main_nid, lng=lng, lat=lat))
            main_nids.append(main_nid)

            # 计算垂直向量，生成辅路节点
            if j < len(coords) - 1:
                dx = coords[j+1][0] - lng
                dy = coords[j+1][1] - lat
                length = (dx**2 + dy**2) ** 0.5
                if length > 0:
                    perp_x = -dy / length
                    perp_y = dx / length
                    off_lng = lng + perp_x * offset_dist
                    off_lat = lat + perp_y * offset_dist
                    off_nid = f"o_{i}_{j}"
                    road_nodes.append(RoadNode(id=off_nid, lng=off_lng, lat=off_lat))
                    offset_nids.append(off_nid)
                else:
                    offset_nids.append(None)
            else:
                offset_nids.append(None)

        # 1. 连接主路 (沿轨迹前进)
        for j in range(len(main_nids) - 1):
            road_edges.append(RoadEdge(from_node=main_nids[j], to_node=main_nids[j+1]))
            
        # 2. 连接辅路 (沿轨迹前进)
        valid_offsets = [x for x in offset_nids if x is not None]
        for j in range(len(valid_offsets) - 1):
            road_edges.append(RoadEdge(from_node=valid_offsets[j], to_node=valid_offsets[j+1]))

        # 3. 主辅路之间横向连接 (像梯子一样)
        for j in range(min(len(main_nids), len(offset_nids))):
            if offset_nids[j]:
                road_edges.append(RoadEdge(from_node=main_nids[j], to_node=offset_nids[j]))

        # 4. 与起点 p1 相连
        road_edges.append(RoadEdge(from_node=p1.node_id, to_node=main_nids[0]))
        if offset_nids[0]:
            road_edges.append(RoadEdge(from_node=p1.node_id, to_node=offset_nids[0]))

        # 5. 与终点 p2 相连
        road_edges.append(RoadEdge(from_node=main_nids[-1], to_node=p2.node_id))
        if offset_nids[-1]:
            road_edges.append(RoadEdge(from_node=offset_nids[-1], to_node=p2.node_id))

    # 初始风险区（为了演示）
    mid_lng = (base_point.lng + delivery_points[0].lng) / 2
    mid_lat = (base_point.lat + delivery_points[0].lat) / 2
    constraints = [{
        "id": "c-risk",
        "type": "RISK",
        "polygon": [
            [mid_lng - 0.0002, mid_lat - 0.0002],
            [mid_lng + 0.0002, mid_lat - 0.0002],
            [mid_lng + 0.0002, mid_lat + 0.0002],
            [mid_lng - 0.0002, mid_lat + 0.0002]
        ]
    }]

    return Scenario(
        id="dynamic_amap", name=f"动态生成场景: {keyword}",
        base=base_point, delivery_points=delivery_points,
        road_nodes=road_nodes, road_edges=road_edges,
        constraints=constraints
    )