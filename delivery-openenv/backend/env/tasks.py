from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


Coordinate = Tuple[int, int]
TimeWindow = Tuple[int, int]  # (earliest, latest) step numbers


@dataclass(frozen=True)
class DeliveryPoint:
    """A delivery location with optional time constraints."""
    location: Coordinate
    time_window: Optional[TimeWindow] = None  # (earliest, latest) delivery steps
    priority: int = 0  # Higher = more important (reward bonus)


@dataclass(frozen=True)
class TaskConfig:
    name: str
    width: int
    height: int
    start: Coordinate
    destination: Coordinate
    delivery_points: Tuple[Coordinate, ...]
    obstacles: Tuple[Coordinate, ...]
    dynamic_obstacles: bool = False
    obstacle_move_probability: float = 0.0
    fuel_rate: float = 1.0
    seed: int = 7
    # New fields for advanced tasks
    time_windows: Optional[Dict[Coordinate, TimeWindow]] = None  # Time constraints
    vehicle_capacity: Optional[int] = None  # Max deliveries before return
    num_agents: int = 1  # Multi-agent support
    competitive: bool = False  # Competitive vs cooperative
    partial_observability: bool = False  # Limited sight radius
    max_steps: int = 100


TASKS: Dict[str, TaskConfig] = {
    "easy": TaskConfig(
        name="easy",
        width=8,
        height=8,
        start=(0, 0),
        destination=(7, 7),
        delivery_points=(),
        obstacles=((1, 3), (2, 3), (4, 4), (5, 4), (6, 4)),
        dynamic_obstacles=False,
        obstacle_move_probability=0.0,
        fuel_rate=1.0,
        seed=11,
        max_steps=20,
    ),
    "medium": TaskConfig(
        name="medium",
        width=10,
        height=10,
        start=(0, 0),
        destination=(9, 9),
        delivery_points=((3, 2),),
        obstacles=((1, 4), (2, 4), (3, 4), (4, 4), (5, 4), (5, 5), (6, 5), (7, 5), (4, 7), (5, 7)),
        dynamic_obstacles=False,
        obstacle_move_probability=0.0,
        fuel_rate=1.0,
        seed=17,
        max_steps=40,
    ),
    "hard": TaskConfig(
        name="hard",
        width=12,
        height=12,
        start=(0, 0),
        destination=(11, 11),
        delivery_points=((2, 8), (5, 2), (9, 7)),
        obstacles=((1, 1), (2, 1), (3, 1), (4, 1), (5, 5), (6, 5), (7, 5), (8, 5), (8, 6), (8, 7)),
        dynamic_obstacles=True,
        obstacle_move_probability=0.55,
        fuel_rate=1.15,
        seed=23,
        max_steps=70,
    ),
    # NEW: Time window constrained task (real-world delivery windows)
    "timed_medium": TaskConfig(
        name="timed_medium",
        width=10,
        height=10,
        start=(0, 0),
        destination=(9, 9),
        delivery_points=((3, 2), (7, 5)),
        obstacles=((1, 4), (2, 4), (3, 4), (4, 4), (5, 4), (5, 5), (6, 5), (7, 5), (4, 7), (5, 7)),
        dynamic_obstacles=False,
        obstacle_move_probability=0.0,
        fuel_rate=1.0,
        seed=19,
        time_windows={
            (3, 2): (5, 20),    # Must visit between steps 5-20
            (7, 5): (10, 30),   # Must visit between steps 10-30
        },
        max_steps=40,
    ),
    # NEW: Multi-agent cooperative task
    "multi_agent": TaskConfig(
        name="multi_agent",
        width=14,
        height=14,
        start=(0, 0),
        destination=(13, 13),
        delivery_points=((3, 3), (7, 2), (10, 6), (5, 10)),
        obstacles=((1, 5), (2, 5), (3, 5), (4, 5), (5, 5), (9, 8), (10, 8), (11, 8)),
        dynamic_obstacles=True,
        obstacle_move_probability=0.3,
        fuel_rate=1.0,
        seed=29,
        num_agents=2,  # Two agents cooperating
        competitive=False,
        max_steps=80,
    ),
    # NEW: Partial observability task (hard mode with limited vision)
    "hard_partial": TaskConfig(
        name="hard_partial",
        width=12,
        height=12,
        start=(0, 0),
        destination=(11, 11),
        delivery_points=((2, 8), (5, 2), (9, 7)),
        obstacles=((1, 1), (2, 1), (3, 1), (4, 1), (5, 5), (6, 5), (7, 5), (8, 5), (8, 6), (8, 7)),
        dynamic_obstacles=True,
        obstacle_move_probability=0.55,
        fuel_rate=1.15,
        seed=23,
        partial_observability=True,  # Limited vision radius
        max_steps=70,
    ),
}


def get_task_config(task: str) -> TaskConfig:
    if task not in TASKS:
        raise ValueError(f"Unknown task type: {task}")
    return TASKS[task]


def _scale_point(point: Coordinate, from_width: int, from_height: int, to_width: int, to_height: int) -> Coordinate:
    if from_width <= 1 or from_height <= 1:
        return (0, 0)
    x = int(round(point[0] * (to_width - 1) / (from_width - 1)))
    y = int(round(point[1] * (to_height - 1) / (from_height - 1)))
    return (x, y)


def build_task_config(
    task: str,
    start: Coordinate | None = None,
    destination: Coordinate | None = None,
    grid_size: int | None = None,
) -> TaskConfig:
    base = get_task_config(task)
    target_width = grid_size if grid_size is not None else base.width
    target_height = grid_size if grid_size is not None else base.height

    if start is None and destination is None and target_width == base.width and target_height == base.height:
        return base

    if target_width < 8 or target_height < 8:
        raise ValueError("grid_size must be at least 8")

    scaled_start = _scale_point(base.start, base.width, base.height, target_width, target_height)
    scaled_destination = _scale_point(base.destination, base.width, base.height, target_width, target_height)
    scaled_delivery = tuple(_scale_point(point, base.width, base.height, target_width, target_height) for point in base.delivery_points)
    scaled_obstacles = tuple(_scale_point(point, base.width, base.height, target_width, target_height) for point in base.obstacles)

    final_start = start if start is not None else scaled_start
    final_destination = destination if destination is not None else scaled_destination

    for point, label in ((final_start, "start"), (final_destination, "destination")):
        if not (0 <= point[0] < target_width and 0 <= point[1] < target_height):
            raise ValueError(f"{label} must be within map bounds: x in [0,{target_width - 1}], y in [0,{target_height - 1}]")

    if final_start == final_destination:
        raise ValueError("start and destination must be different")

    blocked = set(scaled_obstacles)
    if final_start in blocked:
        raise ValueError("start cannot be placed on an obstacle")
    if final_destination in blocked:
        raise ValueError("destination cannot be placed on an obstacle")

    use_custom_single_target = start is not None or destination is not None

    return TaskConfig(
        name=base.name,
        width=target_width,
        height=target_height,
        start=final_start,
        destination=final_destination,
        delivery_points=() if use_custom_single_target else scaled_delivery,
        obstacles=tuple(dict.fromkeys(scaled_obstacles)),
        dynamic_obstacles=base.dynamic_obstacles,
        obstacle_move_probability=base.obstacle_move_probability,
        fuel_rate=base.fuel_rate,
        seed=base.seed,
        time_windows=base.time_windows,
        num_agents=base.num_agents,
        competitive=base.competitive,
        partial_observability=base.partial_observability,
        max_steps=base.max_steps,
    )
