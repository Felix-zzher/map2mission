import os
import math
import json
import httpx
import networkx as nx
from dotenv import load_dotenv
from shapely.geometry import LineString, Polygon

load_dotenv()

AMAP_KEY = os.getenv("AMAP_WEB_SERVICE_KEY")
BASE_URL = "https://restapi.amap.com/v3"

SCENARIO_DIR = "backend/data/scenarios"
ROAD_GRAPH_PATH = os.path.join(SCENARIO_DIR, "zhangjiang_road_graph.json")
DEMO_SCENARIO_PATH = os.path.join(SCENARIO_DIR, "zhangjiang_demo.json")

ZHANGJIANG_CENTER = (121.599, 31.204)

# 张江科技园中心附近的一组路点，用来拼出真实街道网络
WAYPOINTS = [
    (121.5950, 31.2040),
    (121.6000, 31.2040),
    (121.6050, 31.2040),
    (121.5950, 31.2000),
    (121.6000, 31.2000),
    (121.6050, 31.2000),
    (121.6000, 31.2080),
    (121.5975, 31.2020),
    (121.6025, 31.2020),
    (121.5975, 31.2060),
    (121.6025, 31.2060),
]


def dist_m(lng1, lat1, lng2, lat2):
    mid_lat = (lat1 + lat2) / 2
    dx = (lng2 - lng1) * 111000 * math.cos(math.radians(mid_lat))
    dy = (lat2 - lat1) * 111000
    return math.hypot(dx, dy)


def fetch_driving_polyline(origin, dest, strategy=0):
    url = f"{BASE_URL}/direction/driving"
    params = {
        "key": AMAP_KEY,
        "origin": f"{origin[0]},{origin[1]}",
        "destination": f"{dest[0]},{dest[1]}",
        "strategy": strategy,
    }
    try:
        r = httpx.get(url, params=params, timeout=10.0)
        data = r.json()
        if data.get("status") != "1":
            return []
        paths = data.get("route", {}).get("paths", [])
        if not paths:
            return []
        steps = paths[0].get("steps", [])
        coords = []
        for step in steps:
            polyline = step.get("polyline", "")
            if not polyline:
                continue
            for seg in polyline.split(";"):
                if "," in seg:
                    lng, lat = map(float, seg.split(","))
                    coords.append((lng, lat))
        return coords
    except Exception as e:
        print(f"fetch error {origin}->{dest}: {e}")
        return []


def densify(coords, max_step_m=15.0):
    if not coords:
        return []
    out = [coords[0]]
    for (lng1, lat1), (lng2, lat2) in zip(coords, coords[1:]):
        d = dist_m(lng1, lat1, lng2, lat2)
        n = max(1, int(d / max_step_m))
        for k in range(1, n + 1):
            t = k / n
            out.append((lng1 + (lng2 - lng1) * t, lat1 + (lat2 - lat1) * t))
    return out


def main():
    if not AMAP_KEY:
        raise RuntimeError("缺少 AMAP_WEB_SERVICE_KEY")

    os.makedirs(SCENARIO_DIR, exist_ok=True)

    # 1. 采集多组真实驾车折线，合并成真实道路图
    raw_routes = []

    # 相邻路点对，strategy 0 和 2（速度优先/距离优先）获取不同真实街道分支
    pair_indices = []
    n = len(WAYPOINTS)
    for i in range(n):
        for j in range(i + 1, min(n, i + 4)):
            pair_indices.append((i, j))

    for i, j in pair_indices:
        p1, p2 = WAYPOINTS[i], WAYPOINTS[j]
        for strategy in (0, 2):
            coords = fetch_driving_polyline(p1, p2, strategy=strategy)
            if len(coords) >= 2:
                raw_routes.append((i, j, strategy, coords))
            print(f"route {i}->{j} strategy={strategy} points={len(coords)}")

    if not raw_routes:
        raise RuntimeError("未获取到任何高德真实路线，请检查 Key 和配额")

    # 2. 节点合并
    nodes = []  # [(lng, lat)]
    buckets = {}
    BUCKET_SIZE = 0.00012  # 约 12m

    def bucket_key(lng, lat):
        return (round(lng / BUCKET_SIZE), round(lat / BUCKET_SIZE))

    def get_node(lng, lat):
        bx, by = bucket_key(lng, lat)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for idx in buckets.get((bx + dx, by + dy), []):
                    nlng, nlat = nodes[idx]
                    if dist_m(lng, lat, nlng, nlat) <= 12.0:
                        return idx
        idx = len(nodes)
        nodes.append((lng, lat))
        buckets.setdefault((bx, by), []).append(idx)
        return idx

    edges = set()

    for _, _, _, coords in raw_routes:
        dense = densify(coords, max_step_m=15.0)
        prev_idx = None
        for lng, lat in dense:
            idx = get_node(lng, lat)
            if prev_idx is not None and prev_idx != idx:
                u, v = sorted((prev_idx, idx))
                edges.add((u, v))
            prev_idx = idx

    # 3. 只保留最大连通分量
    G = nx.Graph()
    for u, v in edges:
        G.add_edge(u, v)
    comps = list(nx.connected_components(G))
    if not comps:
        raise RuntimeError("道路图没有边")
    largest = max(comps, key=len)

    # 过滤
    old_to_new = {}
    new_nodes = []
    for old in largest:
        old_to_new[old] = len(new_nodes)
        new_nodes.append(nodes[old])

    new_edges = set()
    for u, v in edges:
        if u in largest and v in largest:
            a, b = sorted((old_to_new[u], old_to_new[v]))
            new_edges.add((a, b))

    G2 = nx.Graph()
    for i, (lng, lat) in enumerate(new_nodes):
        G2.add_node(i, lng=lng, lat=lat)
    for a, b in new_edges:
        lng1, lat1 = new_nodes[a]
        lng2, lat2 = new_nodes[b]
        G2.add_edge(a, b, weight=dist_m(lng1, lat1, lng2, lat2))

    # 4. 选起点与配送点（真实道路节点）
    def nearest_node(lng, lat):
        return min(
            G2.nodes,
            key=lambda n: dist_m(lng, lat, G2.nodes[n]["lng"], G2.nodes[n]["lat"]),
        )

    base_node = nearest_node(*ZHANGJIANG_CENTER)
    base_lng, base_lat = G2.nodes[base_node]["lng"], G2.nodes[base_node]["lat"]

    # 按图距离挑 3 个分散节点
    lengths = nx.single_source_dijkstra_path_length(G2, base_node, weight="weight")
    candidates = sorted(
        [(nid, d) for nid, d in lengths.items() if 250 <= d <= 900],
        key=lambda x: x[1],
    )

    selected = []
    for nid, d in candidates:
        if all(
            dist_m(
                G2.nodes[nid]["lng"],
                G2.nodes[nid]["lat"],
                G2.nodes[s]["lng"],
                G2.nodes[s]["lat"],
            )
            > 150
            for s in selected
        ):
            selected.append(nid)
        if len(selected) == 3:
            break

    if len(selected) < 3:
        raise RuntimeError("可用配送节点不足3个")

    # 5. 找一个可绕行的演示封闭多边形
    demo_closed_polygon = None
    base_to_dp1 = nx.shortest_path(G2, base_node, selected[0], weight="weight")

    for k in range(1, len(base_to_dp1) - 2):
        u = base_to_dp1[k]
        v = base_to_dp1[k + 1]
        u_lng, u_lat = G2.nodes[u]["lng"], G2.nodes[u]["lat"]
        v_lng, v_lat = G2.nodes[v]["lng"], G2.nodes[v]["lat"]
        mx = (u_lng + v_lng) / 2
        my = (u_lat + v_lat) / 2
        delta_lng = 0.00015
        delta_lat = 0.00013
        poly = [
            [mx - delta_lng, my - delta_lat],
            [mx + delta_lng, my - delta_lat],
            [mx + delta_lng, my + delta_lat],
            [mx - delta_lng, my + delta_lat],
        ]
        poly_shp = Polygon(poly)
        G_temp = G2.copy()
        removed = []
        for a, b in list(G_temp.edges):
            a_lng, a_lat = G_temp.nodes[a]["lng"], G_temp.nodes[a]["lat"]
            b_lng, b_lat = G_temp.nodes[b]["lng"], G_temp.nodes[b]["lat"]
            if LineString([(a_lng, a_lat), (b_lng, b_lat)]).intersects(poly_shp):
                G_temp.remove_edge(a, b)
                removed.append((a, b))
        if not removed:
            continue
        try:
            alt = nx.shortest_path(G_temp, base_node, selected[0], weight="weight")
            alt_line = LineString(
                [
                    (G_temp.nodes[n]["lng"], G_temp.nodes[n]["lat"])
                    for n in alt
                ]
            )
            if not alt_line.intersects(poly_shp):
                demo_closed_polygon = poly
                break
        except nx.NetworkXNoPath:
            continue

    # 6. 保存道路图 JSON
    road_graph = {
        "meta": {
            "source": "AMap driving polyline cache",
            "center": list(ZHANGJIANG_CENTER),
            "node_count": len(G2.nodes),
            "edge_count": len(G2.edges),
            "demo_closed_polygon": demo_closed_polygon,
        },
        "nodes": [
            {"id": f"r_{nid}", "lng": G2.nodes[nid]["lng"], "lat": G2.nodes[nid]["lat"]}
            for nid in G2.nodes
        ],
        "edges": [
            {"from_node": f"r_{a}", "to_node": f"r_{b}"}
            for a, b in G2.edges
        ],
    }
    with open(ROAD_GRAPH_PATH, "w", encoding="utf-8") as f:
        json.dump(road_graph, f, ensure_ascii=False, indent=2)

    # 7. 生成新的 zhangjiang_demo.json（真实道路节点）
    road_nodes = road_graph["nodes"]
    road_edges = road_graph["edges"]

    base_id = f"r_{base_node}"
    dp_ids = [f"r_{nid}" for nid in selected]
    node_map = {n["id"]: n for n in road_nodes}

    demo_scenario = {
        "id": "zhangjiang_demo",
        "name": "张江科技园真实道路预置场景",
        "base": {
            "id": "base-001",
            "name": "演示起点 / 返回点（张江科技园）",
            "lng": node_map[base_id]["lng"],
            "lat": node_map[base_id]["lat"],
            "node_id": base_id,
        },
        "delivery_points": [
            {
                "id": f"dp-{i+1:03}",
                "name": f"配送访问点 {i+1}",
                "lng": node_map[dp_id]["lng"],
                "lat": node_map[dp_id]["lat"],
                "node_id": dp_id,
            }
            for i, dp_id in enumerate(dp_ids)
        ],
        "road_nodes": road_nodes,
        "road_edges": road_edges,
        "constraints": [],
    }

    with open(DEMO_SCENARIO_PATH, "w", encoding="utf-8") as f:
        json.dump(demo_scenario, f, ensure_ascii=False, indent=2)

    print(f"生成成功: {len(road_nodes)} 节点, {len(road_edges)} 边")
    print(f"演示封闭多边形: {demo_closed_polygon}")


if __name__ == "__main__":
    main()