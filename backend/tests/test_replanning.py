from shapely.geometry import LineString, Polygon
from backend.models.mission import MissionRequest
from backend.services.routing_service import plan_mission, plan_preset_mission
from backend.services.scenario_loader import load_scenario


def test_preset_plan_offline():
    res = plan_preset_mission()
    assert res.geometry
    assert res.total_cost < float("inf")
    assert res.keyword == "zhangjiang_demo_preset"


def test_replan_avoids_closed_polygon():
    scenario = load_scenario("zhangjiang_demo")

    # 在张江本地预置场景上方路径 n11-n12 中间注入一个小的临时封闭区
    closed_poly = [
        [121.60065, 31.2004],
        [121.60085, 31.2004],
        [121.60085, 31.2006],
        [121.60065, 31.2006],
    ]
    scenario.constraints.append(
        {
            "id": "c-test-closed",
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

    line = LineString(res.geometry)
    poly = Polygon(closed_poly)
    assert not line.intersects(poly)