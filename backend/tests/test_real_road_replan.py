import os
import json
from shapely.geometry import LineString, Polygon

from backend.models.mission import MissionRequest
from backend.services.routing_service import plan_preset_mission, plan_mission
from backend.services.scenario_loader import load_scenario


def _load_demo_closed_polygon():
    road_graph_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "data",
        "scenarios",
        "zhangjiang_road_graph.json",
    )
    with open(road_graph_path, encoding="utf-8") as f:
        data = json.load(f)
    meta = data.get("meta", {})
    return meta.get("demo_closed_polygon")


def test_preset_plan_returns_finite_route():
    res = plan_preset_mission()
    assert res.geometry
    assert len(res.geometry) >= 2
    assert res.total_cost < float("inf")
    assert res.distance_m and res.distance_m > 0


def test_replan_before_after_closed_polygon():
    # 1. 原始路线
    original = plan_preset_mission()
    assert original.geometry and len(original.geometry) >= 2

    closed_poly = _load_demo_closed_polygon()
    assert closed_poly is not None, (
        "未找到 demo_closed_polygon，请重新运行 scripts/build_zhangjiang_real_roads.py"
    )
    closed_polygon = Polygon(closed_poly)
    original_line = LineString(original.geometry)

    # 2. 原始路线必须确实穿过该封闭区（证明该约束对原路径是有效扰动）
    assert original_line.intersects(closed_polygon), (
        "原始路线未经过 demo_closed_polygon，无法构成有效的前后对照测试"
    )

    # 3. 注入临时封闭约束
    scenario = load_scenario("zhangjiang_demo")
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

    # 4. 重新规划
    replanned = plan_mission(
        scenario,
        mission,
        keyword="zhangjiang_demo_preset",
        is_replanned=True,
    )

    assert replanned.geometry and len(replanned.geometry) >= 2
    assert replanned.total_cost < float("inf")

    # 5. 新路线不再穿过封闭区
    replanned_line = LineString(replanned.geometry)
    assert not replanned_line.intersects(closed_polygon), (
        "重规划路线仍然穿过临时封闭区"
    )

    # 6. 新旧路线确实不同
    assert replanned.path != original.path
    assert replanned.geometry != original.geometry