from fastapi import APIRouter, HTTPException
from backend.models.mission import MissionRequest
from backend.models.route import RouteResult
from backend.services.routing_service import plan_mission
from backend.services.scenario_loader import load_scenario

router = APIRouter()


@router.post("/missions/plan", response_model=RouteResult)
def plan(mission: MissionRequest):
    try:
        scenario = load_scenario(mission.scenario_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Scenario not found")
    return plan_mission(scenario, mission)