import math
import time
from backend.models.scenario import Scenario
from backend.models.mission import MissionRequest
from backend.models.route import RouteResult
from backend.spatial.graph import build_graph
from backend.spatial.astar import astar
from backend.services.scenario_builder import build_scenario_from_amap
from backend.services.scenario_loader import load_scenario

METERS_PER_DEGREE = 111_000


def _coord_distance(lng1, lat1, lng2, lat2):
    mid_lat = (lat1 + lat2) / 2
    dx = (lng2 - lng1) * METERS_PER_DEGREE * math.cos(math.radians(mid_lat))
    dy = (lat2 - lat1) * METERS_PER_DEGREE
    return math.hypot(dx, dy)


def _compute_distance_m(geometry):
    total = 0.0
    for i in range(len(geometry) - 1):
        total += _coord_distance(
            geometry[i][0],
            geometry[i][1],
            geometry[i + 1][0],
            geometry[i + 1][1],
        )
    return round(total, 2)


def _build_pois(scenario: Scenario):
    pois = [
        {
            "id": scenario.base.id,
            "name": scenario.base.name,
            "lng": scenario.base.lng,
            "lat": scenario.base.lat,
            "role": "base",
        }
    ]
    for dp in scenario.delivery_points:
        pois.append(
            {
                "id": dp.id,
                "name": dp.name,
                "lng": dp.lng,
                "lat": dp.lat,
                "role": "delivery",
            }
        )
    return pois


def _build_constraint_summary(scenario: Scenario):
    counts = {}
    for c in scenario.constraints:
        ctype = c["type"] if isinstance(c, dict) else c.type
        counts[ctype] = counts.get(ctype, 0) + 1
    return [f"{k} ×{v}" for k, v in counts.items()]


def plan_mission(
    scenario: Scenario,
    mission: MissionRequest,
    keyword: str = "",
    is_replanned: bool = False,
) -> RouteResult:
    t0 = time.perf_counter()

    g = build_graph(scenario)
    point_map = {p.id: p for p in scenario.delivery_points}
    base_node = scenario.base.node_id

    full_path = [base_node]
    total_cost = 0.0
    warnings = []
    current = base_node

    for pid in mission.delivery_order:
        dp = point_map.get(pid)
        if dp is None:
            warnings.append(f"Unknown delivery point: {pid}")
            continue
        try:
            path, cost = astar(g, current, dp.node_id)
        except Exception as e:
            raise ValueError(f"无法从 {current} 到达 {dp.node_id}: {str(e)}")
        full_path.extend(path[1:])
        total_cost += cost
        current = dp.node_id

    try:
        path, cost = astar(g, current, base_node)
    except Exception as e:
        raise ValueError(f"无法从 {current} 返回起点: {str(e)}")

    full_path.extend(path[1:])
    total_cost += cost

    geometry = []
    for node_id in full_path:
        node_data = g.nodes[node_id]
        geometry.append([node_data["lng"], node_data["lat"]])

    planning_time_ms = round((time.perf_counter() - t0) * 1000, 2)
    distance_m = _compute_distance_m(geometry)

    visited_order = [scenario.base.id] + mission.delivery_order + [scenario.base.id]

    return RouteResult(
        visited_order=visited_order,
        path=full_path,
        geometry=geometry,
        total_cost=round(total_cost, 2),
        warnings=warnings,
        keyword=keyword,
        distance_m=distance_m,
        planning_time_ms=planning_time_ms,
        constraint_summary=_build_constraint_summary(scenario),
        pois=_build_pois(scenario),
        is_replanned=is_replanned,
    )


def plan_preset_mission() -> RouteResult:
    """
    离线场景预案：不调用高德 API，断网也能演示和重规划。
    """
    scenario = load_scenario("zhangjiang_demo")
    delivery_order = [dp.id for dp in scenario.delivery_points]
    mission = MissionRequest(
        scenario_id=scenario.id,
        delivery_order=delivery_order,
    )
    res = plan_mission(
        scenario,
        mission,
        keyword="zhangjiang_demo_preset",
        is_replanned=False,
    )
    res.warnings.append("当前为本地预置张江园区离线地图（未调用高德 API）。")
    return res


def plan_dynamic_mission(keyword: str, allow_fallback: bool = True) -> RouteResult:
    try:
        scenario = build_scenario_from_amap(keyword)
        delivery_order = [dp.id for dp in scenario.delivery_points]
        mission = MissionRequest(scenario_id=scenario.id, delivery_order=delivery_order)
        return plan_mission(scenario, mission, keyword=keyword, is_replanned=False)
    except Exception as e:
        if not allow_fallback:
            raise
        scenario = load_scenario("zhangjiang_demo")
        mission = MissionRequest(
            scenario_id=scenario.id,
            delivery_order=["dp-001", "dp-002", "dp-003"],
        )
        res = plan_mission(
            scenario,
            mission,
            keyword="zhangjiang_demo_preset",
            is_replanned=False,
        )
        res.warnings.append(f"高德动态构建失败，已回退本地张江预置场景: {e}")
        return res