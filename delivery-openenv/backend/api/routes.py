from fastapi import APIRouter, HTTPException
import requests

from env.delivery_env import DeliveryEnv
from env.tasks import build_task_config
from inference import RoutePlan, build_route_plan, build_route_plan_for_env
from schemas.models import (
    GeocodeResponse,
    MetricsResponse,
    OptimalPathResponse,
    PreviewPathRequest,
    ResetRequest,
    ResetResponse,
    StateResponse,
    StepRequest,
    StepResponse,
)


router = APIRouter(tags=["delivery"])
_SESSION_ENV: DeliveryEnv | None = None
_SESSION_PLAN: RoutePlan | None = None

INDIA_LAT_MIN = 6.5
INDIA_LAT_MAX = 37.5
INDIA_LNG_MIN = 68.0
INDIA_LNG_MAX = 97.5


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/geocode", response_model=GeocodeResponse)
def geocode_address(address: str, task: str, grid_size: int | None = None) -> GeocodeResponse:
    normalized_task = task.lower().strip()
    try:
        config = build_task_config(normalized_task, grid_size=grid_size)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    query = address.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Address is required")

    try:
        scoped_query = f"{query}, India"
        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={
                "q": scoped_query,
                "format": "json",
                "limit": 1,
                "countrycodes": "in",
                "bounded": 1,
                "viewbox": f"{INDIA_LNG_MIN},{INDIA_LAT_MAX},{INDIA_LNG_MAX},{INDIA_LAT_MIN}",
            },
            headers={"User-Agent": "delivery-openenv/1.0"},
            timeout=8,
        )
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Failed to reach geocoding service") from exc

    if response.status_code != 200:
        raise HTTPException(status_code=502, detail="Geocoding service returned an error")

    payload = response.json()
    if not payload:
        raise HTTPException(status_code=404, detail="Address not found")

    latitude = float(payload[0]["lat"])
    longitude = float(payload[0]["lon"])

    if not (INDIA_LAT_MIN <= latitude <= INDIA_LAT_MAX and INDIA_LNG_MIN <= longitude <= INDIA_LNG_MAX):
        raise HTTPException(status_code=400, detail="Address is outside India map bounds")

    width_span = INDIA_LNG_MAX - INDIA_LNG_MIN
    height_span = INDIA_LAT_MAX - INDIA_LAT_MIN

    x = int(round((longitude - INDIA_LNG_MIN) / width_span * (config.width - 1)))
    y = int(round((INDIA_LAT_MAX - latitude) / height_span * (config.height - 1)))

    x = max(0, min(config.width - 1, x))
    y = max(0, min(config.height - 1, y))

    return GeocodeResponse(
        task=config.name,
        address=query,
        latitude=latitude,
        longitude=longitude,
        x=x,
        y=y,
    )


@router.post("/preview-path", response_model=OptimalPathResponse)
def preview_path(request: PreviewPathRequest) -> OptimalPathResponse:
    try:
        config = build_task_config(request.task, start=request.start, destination=request.destination, grid_size=request.grid_size)
        plan = build_route_plan(config)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    route_order = plan.route_order if plan.route_order else [config.destination]

    return OptimalPathResponse(
        task=config.name,
        path=list(plan.path),
        actions=list(plan.actions),
        route_order=list(route_order),
        steps=plan.steps,
        fuel_cost=plan.cost,
        total_distance=plan.steps,
        cost=plan.cost,
    )


@router.post("/reset", response_model=ResetResponse)
def reset_environment(request: ResetRequest) -> ResetResponse:
    global _SESSION_ENV, _SESSION_PLAN
    try:
        config = build_task_config(request.task, start=request.start, destination=request.destination, grid_size=request.grid_size)
        _SESSION_PLAN = build_route_plan(config)
        _SESSION_ENV = DeliveryEnv(config)
        _SESSION_ENV.set_optimal_plan(_SESSION_PLAN.path, _SESSION_PLAN.actions, _SESSION_PLAN.route_order, _SESSION_PLAN.steps)
        snapshot = _SESSION_ENV.reset()
        return ResetResponse(**snapshot)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/step", response_model=StepResponse)
def step_environment(request: StepRequest) -> StepResponse:
    if _SESSION_ENV is None:
        raise HTTPException(status_code=400, detail="Environment is not initialized. Call /reset first.")

    try:
        snapshot = _SESSION_ENV.step(request.action)
        return StepResponse(**snapshot)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/state", response_model=StateResponse)
def get_state() -> StateResponse:
    if _SESSION_ENV is None:
        raise HTTPException(status_code=400, detail="Environment is not initialized. Call /reset first.")
    return StateResponse(**_SESSION_ENV.state())


@router.get("/metrics", response_model=MetricsResponse)
def get_metrics() -> MetricsResponse:
    if _SESSION_ENV is None:
        raise HTTPException(status_code=400, detail="Environment is not initialized. Call /reset first.")

    snapshot = _SESSION_ENV.state()
    return MetricsResponse(task=snapshot["task"], metrics=snapshot["metrics"])


@router.get("/optimal-path", response_model=OptimalPathResponse)
def get_optimal_path() -> OptimalPathResponse:
    if _SESSION_ENV is None or _SESSION_PLAN is None:
        raise HTTPException(status_code=400, detail="Environment is not initialized. Call /reset first.")

    try:
        live_plan = build_route_plan_for_env(_SESSION_ENV)
    except ValueError:
        try:
            live_plan = build_route_plan_for_env(_SESSION_ENV, blocked_override=set(_SESSION_ENV.config.obstacles))
        except ValueError:
            # No feasible route at this instant (for example, temporary dynamic
            # obstacle lock). Return a safe empty-action plan.
            live_plan = RoutePlan(
                path=[_SESSION_ENV.robot_pos],
                actions=[],
                route_order=list(_SESSION_ENV.remaining_points),
                steps=0,
                cost=0.0,
            )

    _SESSION_ENV.set_optimal_plan(live_plan.path, live_plan.actions, live_plan.route_order, live_plan.steps)

    return OptimalPathResponse(
        task=_SESSION_ENV.config.name,
        path=list(live_plan.path),
        actions=list(live_plan.actions),
        route_order=list(live_plan.route_order),
        steps=live_plan.steps,
        fuel_cost=live_plan.cost,
        total_distance=live_plan.steps,
        cost=live_plan.cost,
    )
