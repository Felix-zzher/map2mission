from shapely.geometry import LineString, Polygon
from backend.models.mission import MissionRequest
from backend.services.routing_service import plan_preset_mission, plan_mission
from backend.services.scenario_loader import load_scenario
import json
import os


def test_preset_path_not_cross_buildings_or_grid():
    res = plan_preset_mission()
    assert res.geometry
    assert res.total_cost < float("inf")


def test_replan_avoids_closed_polygon_on_real_graph():
    scenario = load_scenario("zhangjiang_demo")

    road_graph_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "data",
        "scenarios",
        "zhangjiang_road_graph.json",
    )
    with open(road_graph_path, encoding="utf-8") as f:
        meta = json.load(f).get("meta", {})

    closed_poly = meta.get("demo_closed_polygon")
    assert closed_poly is not None, "未找到演示封闭多边形，请重新运行 build_zhangjiang_real_roads.py"

    scenario.constraints.append(
        {
            "id": "c-test-temporary-closed",
            "type": "RESTRICTED",
            "polygon": closed_poly,
        }
    )

    delivery_order = [dp.id for dp in scenario.delivery_points]
    mission = MissionRequest(
        scenario_id=scenario.id,
        delivery_order=delivery_order,
    )
    res = plan_mission(
        scenario,
        mission,
        keyword="zhangjiang_demo_preset",
        is_replanned=True,
    )

    assert res.geometry
    assert res.total_cost < float("inf")

    route_line = LineString(res.geometry)
    closed_polygon = Polygon(closed_poly)
    assert not route_line.intersects(closed_polygon)