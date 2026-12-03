import json
from pathlib import Path
from backend.models.scenario import Scenario

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "scenarios"


def load_scenario(scenario_id: str) -> Scenario:
    path = DATA_DIR / f"{scenario_id}.json"
    if not path.exists():
        raise FileNotFoundError(path)
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return Scenario(**data)