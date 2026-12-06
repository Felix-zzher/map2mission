from fastapi import APIRouter, HTTPException
from backend.models.mission import MissionRequest
from backend.models.route import RouteResult
from backend.services.routing_service import plan_mission
from backend.services.scenario_loader import load_scenario
from backend.services.routing_service import plan_mission, plan_dynamic_mission

router = APIRouter()


@router.post("/missions/plan", response_model=RouteResult)
def plan(mission: MissionRequest):
    try:
        scenario = load_scenario(mission.scenario_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Scenario not found")
    return plan_mission(scenario, mission)

@router.get("/missions/plan_dynamic", response_model=RouteResult)
def plan_dynamic(keyword: str = "张江人工智能岛"):
    try:
        return plan_dynamic_mission(keyword)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))