from backend.models.scenario import Scenario
from backend.models.mission import MissionRequest
from backend.models.route import RouteResult
from backend.spatial.graph import build_graph
from backend.spatial.astar import astar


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
            warnings.append(f"Unreachable {pid}: {e}")
            return RouteResult(
                visited_order=[scenario.base.id] + mission.delivery_order + [scenario.base.id],
                path=full_path,
                total_cost=float("inf"),
                warnings=warnings,
            )
        full_path.extend(path[1:])
        total_cost += cost
        current = dp.node_id

    try:
        path, cost = astar(g, current, base_node)
        full_path.extend(path[1:])
        total_cost += cost
    except Exception as e:
        warnings.append(f"Return to base failed: {e}")
        total_cost = float("inf")

    visited_order = [scenario.base.id] + mission.delivery_order + [scenario.base.id]
    return RouteResult(
        visited_order=visited_order,
        path=full_path,
        total_cost=round(total_cost, 2),
        warnings=warnings,
    )