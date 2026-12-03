from backend.services.scenario_loader import load_scenario
from backend.spatial.graph import build_graph
from backend.spatial.astar import astar


def test_astar_avoids_restricted_edge():
    scenario = load_scenario("zhangjiang_demo")
    g = build_graph(scenario)

    # n01-n02 被施工区封住，图里不应存在这条边
    assert not g.has_edge("n01", "n02")

    path, cost = astar(g, "n00", "n03")
    edges = list(zip(path, path[1:]))

    assert ("n01", "n02") not in edges
    assert ("n02", "n01") not in edges
    assert cost > 0