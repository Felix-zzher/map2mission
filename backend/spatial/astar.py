import math
import networkx as nx

METERS_PER_DEGREE = 111_000


def astar(graph: nx.Graph, start: str, goal: str):
    def heuristic(n1, n2):
        x1, y1 = graph.nodes[n1]["lng"], graph.nodes[n1]["lat"]
        x2, y2 = graph.nodes[n2]["lng"], graph.nodes[n2]["lat"]
        mid_lat = (y1 + y2) / 2
        dx = (x2 - x1) * METERS_PER_DEGREE * math.cos(math.radians(mid_lat))
        dy = (y2 - y1) * METERS_PER_DEGREE
        return math.hypot(dx, dy)

    path = nx.astar_path(graph, start, goal, heuristic=heuristic, weight="weight")
    cost = sum(graph[u][v]["weight"] for u, v in zip(path, path[1:]))
    return path, cost