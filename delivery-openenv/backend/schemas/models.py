from typing import List, Literal, Tuple

from pydantic import BaseModel, Field


Coordinate = Tuple[int, int]
TaskType = Literal["easy", "medium", "hard"]


class TaskMap(BaseModel):
    width: int
    height: int
    start: Coordinate
    destination: Coordinate
    destinations: List[Coordinate]
    delivery_points: List[Coordinate]
    obstacles: List[Coordinate]
    dynamic_obstacles: bool = False


class Metrics(BaseModel):
    steps_taken: int
    total_reward: float
    fuel_cost: float
    efficiency_score: float
    efficiency_pct: float
    deviation_score: float
    task_score: float
    deliveries_completed: int
    deliveries_total: int
    optimal_steps: int


class EnvironmentSnapshot(BaseModel):
    task: TaskType
    state: Coordinate
    done: bool
    reward: float
    map: TaskMap
    trail: List[Coordinate]
    completed_destinations: List[Coordinate]
    remaining_destinations: List[Coordinate]
    completed_points: List[Coordinate]
    remaining_points: List[Coordinate]
    current_target: Coordinate | None
    metrics: Metrics


class ResetRequest(BaseModel):
    task: TaskType
    start: Coordinate | None = None
    destination: Coordinate | None = None
    grid_size: int | None = Field(default=None, ge=8, le=120)


class PreviewPathRequest(BaseModel):
    task: TaskType
    start: Coordinate
    destination: Coordinate
    grid_size: int | None = Field(default=None, ge=8, le=120)


class ResetResponse(EnvironmentSnapshot):
    optimal_path: List[Coordinate] = Field(default_factory=list)
    optimal_actions: List[int] = Field(default_factory=list)
    route_order: List[Coordinate] = Field(default_factory=list)


class StepRequest(BaseModel):
    action: int = Field(ge=0, le=3)


class StepResponse(EnvironmentSnapshot):
    optimal_path: List[Coordinate] = Field(default_factory=list)
    optimal_actions: List[int] = Field(default_factory=list)
    route_order: List[Coordinate] = Field(default_factory=list)


class StateResponse(EnvironmentSnapshot):
    optimal_path: List[Coordinate] = Field(default_factory=list)
    optimal_actions: List[int] = Field(default_factory=list)
    route_order: List[Coordinate] = Field(default_factory=list)


class OptimalPathResponse(BaseModel):
    task: TaskType
    path: List[Coordinate]
    actions: List[int]
    route_order: List[Coordinate]
    steps: int
    fuel_cost: float
    total_distance: int
    cost: float


class MetricsResponse(BaseModel):
    task: TaskType
    metrics: Metrics


class GeocodeResponse(BaseModel):
    task: TaskType
    address: str
    latitude: float
    longitude: float
    x: int
    y: int
