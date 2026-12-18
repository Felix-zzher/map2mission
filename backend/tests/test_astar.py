from backend.models.scenario import Scenario, Point, RoadNode, RoadEdge, ConstraintZone
from backend.spatial.graph import build_graph
from backend.spatial.astar import astar
from backend.services.scenario_loader import load_scenario


def test_astar_avoids_restricted_edge():
    # 最小测试图：
    # n1-n2-n3 是最短直线，但被 RESTRICTED 多边形封锁
    # n1-n4-n3 是可绕行的上方道路
    scenario = Scenario(
        id="unit_test",
        name="unit_test",
        base=Point(id="base", name="base", lng=0.0, lat=0.0, node_id="n1"),
        delivery_points=[
            Point(id="dp1", name="dp1", lng=0.02, lat=0.0, node_id="n3")
        ],
        road_nodes=[
            RoadNode(id="n1", lng=0.0, lat=0.0),
            RoadNode(id="n2", lng=0.01, lat=0.0),
            RoadNode(id="n3", lng=0.02, lat=0.0),
            RoadNode(id="n4", lng=0.01, lat=0.01),
        ],
        road_edges=[
            RoadEdge(from_node="n1", to_node="n2"),
            RoadEdge(from_node="n2", to_node="n3"),
            RoadEdge(from_node="n1", to_node="n4"),
            RoadEdge(from_node="n4", to_node="n3"),
        ],
        constraints=[
            ConstraintZone(
                id="c1",
                type="RESTRICTED",
                polygon=[
                    [0.005, -0.001],
                    [0.015, -0.001],
                    [0.015, 0.001],
                    [0.005, 0.001],
                ],
            )
        ],
    )

    g = build_graph(scenario)

    # 被封闭的边不应进入图
    assert not g.has_edge("n1", "n2")
    assert not g.has_edge("n2", "n3")

    # A* 必须走上方绕行路径
    path, cost = astar(g, "n1", "n3")
    assert path == ["n1", "n4", "n3"]
    assert cost > 0


def test_real_preset_graph_is_connected():
    # 验证真实道路预置场景图是连通的，不再依赖旧的 n00/n03 硬编码
    scenario = load_scenario("zhangjiang_demo")
    g = build_graph(scenario)

    start = scenario.base.node_id
    goal = scenario.delivery_points[0].node_id

    path, cost = astar(g, start, goal)
    assert len(path) >= 2
    assert cost > 0