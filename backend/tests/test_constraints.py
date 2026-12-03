from backend.models.scenario import ConstraintZone
from backend.spatial.constraints import build_zone_index, point_penalty


def test_restricted_is_infinite():
    zones = [ConstraintZone(id="c1", type="RESTRICTED", polygon=[[0, 0], [1, 0], [1, 1], [0, 1]])]
    index = build_zone_index(zones)
    assert point_penalty(0.5, 0.5, index) == float("inf")


def test_risk_multiplier():
    zones = [ConstraintZone(id="c1", type="RISK", polygon=[[0, 0], [1, 0], [1, 1], [0, 1]])]
    index = build_zone_index(zones)
    assert point_penalty(0.5, 0.5, index) == 3.0


def test_outside_is_normal():
    zones = [ConstraintZone(id="c1", type="RISK", polygon=[[0, 0], [1, 0], [1, 1], [0, 1]])]
    index = build_zone_index(zones)
    assert point_penalty(2.0, 2.0, index) == 1.0