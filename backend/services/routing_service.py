from backend.models.scenario import Scenario
from backend.models.mission import MissionRequest
from backend.models.route import RouteResult
from backend.spatial.graph import build_graph
from backend.spatial.astar import astar
from backend.services.scenario_builder import build_scenario_from_amap


def plan_mission(scenario: Scenario, mission: MissionRequest) -> RouteResult:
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

    visited_order = [scenario.base.id] + mission.delivery_order + [scenario.base.id]
    return RouteResult(
        visited_order=visited_order,
        path=full_path,
        geometry=geometry,
        total_cost=round(total_cost, 2),
        warnings=warnings,
    )


def plan_dynamic_mission(keyword: str) -> RouteResult:
    scenario = build_scenario_from_amap(keyword)
    delivery_order = [dp.id for dp in scenario.delivery_points]
    mission = MissionRequest(scenario_id=scenario.id, delivery_order=delivery_order)
    return plan_mission(scenario, mission)