from __future__ import annotations

from dataclasses import dataclass, field
from heapq import heappop, heappush
from random import Random
from typing import Dict, Iterable, List, Optional, Set, Tuple

from env.tasks import Coordinate, TaskConfig


ACTIONS: Dict[int, Coordinate] = {
    0: (0, -1),
    1: (0, 1),
    2: (-1, 0),
    3: (1, 0),
}

DIRECTION_CYCLE: Tuple[Coordinate, ...] = ((0, -1), (1, 0), (0, 1), (-1, 0))


@dataclass
class MetricsState:
    steps_taken: int = 0
    total_reward: float = 0.0
    fuel_cost: float = 0.0
    deliveries_completed: int = 0
    optimal_steps: int = 0
    time_window_violations: int = 0
    on_time_deliveries: int = 0
    vehicle_capacity_violations: int = 0
    current_vehicle_load: int = 0


@dataclass
class DeliveryEnv:
    config: TaskConfig
    rng: Random = field(init=False)
    robot_pos: Coordinate = field(init=False)
    completed_points: List[Coordinate] = field(default_factory=list)
    remaining_points: List[Coordinate] = field(default_factory=list)
    trail: List[Coordinate] = field(default_factory=list)
    dynamic_obstacles: List[Coordinate] = field(default_factory=list)
    metrics: MetricsState = field(default_factory=MetricsState)
    done: bool = field(default=False)
    last_reward: float = field(default=0.0)
    optimal_path: List[Coordinate] = field(default_factory=list)
    optimal_actions: List[int] = field(default_factory=list)
    route_order: List[Coordinate] = field(default_factory=list)
    visibility_radius: int = field(default=5)  # For partial observability mode

    def __post_init__(self) -> None:
        self.rng = Random(self.config.seed)
        self.reset()

    @property
    def width(self) -> int:
        return self.config.width

    @property
    def height(self) -> int:
        return self.config.height

    @property
    def destination(self) -> Coordinate:
        return self.config.destination

    @property
    def destinations(self) -> List[Coordinate]:
        return [*self.config.delivery_points, self.destination]

    @property
    def start(self) -> Coordinate:
        return self.config.start

    def set_optimal_plan(self, path: List[Coordinate], actions: List[int], route_order: List[Coordinate], steps: int) -> None:
        self.optimal_path = list(path)
        self.optimal_actions = list(actions)
        self.route_order = list(route_order)
        self.metrics.optimal_steps = steps

    def manhattan_distance(self, start: Coordinate, goal: Coordinate) -> int:
        return abs(start[0] - goal[0]) + abs(start[1] - goal[1])

    def astar_path(
        self,
        start: Coordinate,
        goal: Coordinate,
        grid: Optional[Iterable[Coordinate]] = None,
    ) -> List[Coordinate]:
        """Return the optimal path from start to goal using A* search.

        The search uses Manhattan distance and avoids blocked cells from the
        provided grid, or the environment's current obstacle layout when no grid
        is supplied.
        """
        if start == goal:
            return [start]

        blocked: Set[Coordinate] = set(grid) if grid is not None else set(self.dynamic_obstacles)
        if start in blocked or goal in blocked:
            raise ValueError("Start or goal is blocked")

        open_heap: List[Tuple[int, int, Coordinate]] = []
        heappush(open_heap, (self.manhattan_distance(start, goal), 0, start))

        came_from: Dict[Coordinate, Coordinate | None] = {start: None}
        g_score: Dict[Coordinate, int] = {start: 0}

        while open_heap:
            _, current_cost, current = heappop(open_heap)
            if current == goal:
                return self._reconstruct_path(came_from, goal)

            if current_cost > g_score.get(current, 10**9):
                continue

            for neighbor in self._neighbors(current, blocked):
                tentative_cost = current_cost + 1
                if tentative_cost >= g_score.get(neighbor, 10**9):
                    continue

                came_from[neighbor] = current
                g_score[neighbor] = tentative_cost
                priority = tentative_cost + self.manhattan_distance(neighbor, goal)
                heappush(open_heap, (priority, tentative_cost, neighbor))

        raise ValueError("No path found between the requested points")

    def reset(self) -> Dict[str, object]:
        self.robot_pos = self.config.start
        self.completed_points = []
        self.remaining_points = list(self.destinations)
        self.trail = [self.robot_pos]
        self.dynamic_obstacles = list(self.config.obstacles)
        self.metrics = MetricsState(
            steps_taken=0,
            total_reward=0.0,
            fuel_cost=0.0,
            deliveries_completed=0,
            optimal_steps=self.metrics.optimal_steps,
            time_window_violations=0,
            on_time_deliveries=0,
            vehicle_capacity_violations=0,
            current_vehicle_load=0,
        )
        self.done = False
        self.last_reward = 0.0
        return self.snapshot(reward=0.0)

    def state(self) -> Dict[str, object]:
        return self.snapshot(reward=self.last_reward)

    def step(self, action: int) -> Dict[str, object]:
        if self.done:
            return self.snapshot(reward=0.0)

        if action not in ACTIONS:
            raise ValueError(f"Invalid action: {action}")

        self._move_dynamic_obstacles()

        dx, dy = ACTIONS[action]
        candidate = (self.robot_pos[0] + dx, self.robot_pos[1] + dy)
        reward = -1.0
        self.metrics.steps_taken += 1
        self.metrics.fuel_cost += self.config.fuel_rate

        if not self.in_bounds(candidate) or candidate in self.dynamic_obstacles:
            reward = -5.0
            self.metrics.total_reward += reward
            self.last_reward = reward
            self.trail.append(self.robot_pos)
            return self.snapshot(reward=reward)

        self.robot_pos = candidate
        self.trail.append(self.robot_pos)

        if self.robot_pos in self.remaining_points:
            self.remaining_points.remove(self.robot_pos)
            self.completed_points.append(self.robot_pos)
            self.metrics.deliveries_completed += 1
            reward += 10.0
            
            # Check time window constraints
            if self.config.time_windows and self.robot_pos in self.config.time_windows:
                earliest, latest = self.config.time_windows[self.robot_pos]
                if self.metrics.steps_taken < earliest or self.metrics.steps_taken > latest:
                    self.metrics.time_window_violations += 1
                    reward -= 2.0  # Penalty for late/early delivery
                else:
                    self.metrics.on_time_deliveries += 1
                    reward += 2.0  # Bonus for on-time delivery

        if not self.remaining_points:
            self.done = True

        self.metrics.total_reward += reward
        self.last_reward = reward
        return self.snapshot(reward=reward)

    def snapshot(self, reward: float) -> Dict[str, object]:
        efficiency_score = 0.0
        if self.metrics.steps_taken > 0 and self.metrics.optimal_steps > 0:
            efficiency_score = round(self.metrics.optimal_steps / self.metrics.steps_taken, 4)
        elif self.done and self.metrics.optimal_steps == 0:
            efficiency_score = 1.0

        efficiency_pct = round(efficiency_score * 100.0, 2)
        actual_steps = max(1, self.metrics.steps_taken)
        baseline_steps = max(1, self.metrics.optimal_steps)
        deviation_score = round(max(0.0, (actual_steps - baseline_steps) / baseline_steps), 4)

        # Time window penalty factor
        time_window_penalty = self.metrics.time_window_violations * 5.0

        score = round(max(0.0, min(100.0, efficiency_pct + max(self.metrics.total_reward, 0.0) * 1.5 - self.metrics.fuel_cost - time_window_penalty)), 2)

        # Apply partial observability filtering if enabled
        visible_obstacles = list(self.dynamic_obstacles)
        visible_destinations = list(self.destinations)
        if self.config.partial_observability:
            visible_obstacles = self._filter_visible_cell(self.dynamic_obstacles, self.robot_pos, self.visibility_radius)
            visible_destinations = self._filter_visible_cell(self.destinations, self.robot_pos, self.visibility_radius)

        return {
            "task": self.config.name,
            "state": self.robot_pos,
            "done": self.done,
            "reward": float(reward),
            "map": {
                "width": self.width,
                "height": self.height,
                "start": self.start,
                "destination": self.destination,
                "destinations": visible_destinations if self.config.partial_observability else list(self.destinations),
                "delivery_points": visible_destinations[:-1] if self.config.partial_observability else list(self.config.delivery_points),
                "obstacles": visible_obstacles,
                "dynamic_obstacles": self.config.dynamic_obstacles,
            },
            "trail": list(self.trail),
            "completed_destinations": list(self.completed_points),
            "remaining_destinations": list(self.remaining_points),
            "completed_points": list(self.completed_points),
            "remaining_points": list(self.remaining_points),
            "current_target": self._current_target(),
            "metrics": {
                "steps_taken": self.metrics.steps_taken,
                "total_reward": round(self.metrics.total_reward, 2),
                "fuel_cost": round(self.metrics.fuel_cost, 2),
                "efficiency_score": efficiency_score,
                "efficiency_pct": efficiency_pct,
                "deviation_score": deviation_score,
                "task_score": score,
                "deliveries_completed": self.metrics.deliveries_completed,
                "deliveries_total": len(self.destinations),
                "optimal_steps": self.metrics.optimal_steps,
                "time_window_violations": self.metrics.time_window_violations,
                "on_time_deliveries": self.metrics.on_time_deliveries,
            },
            "optimal_path": list(self.optimal_path),
            "optimal_actions": list(self.optimal_actions),
            "route_order": list(self.route_order),
        }

    def in_bounds(self, cell: Coordinate) -> bool:
        return 0 <= cell[0] < self.width and 0 <= cell[1] < self.height

    def blocked_cells(self) -> List[Coordinate]:
        return list(self.dynamic_obstacles)

    def neighbors(self, cell: Coordinate) -> List[Coordinate]:
        return self._neighbors(cell, set(self.config.obstacles))

    def _current_target(self) -> Coordinate | None:
        if self.remaining_points:
            return self.remaining_points[0]
        return None

    def _move_dynamic_obstacles(self) -> None:
        if not self.config.dynamic_obstacles or not self.dynamic_obstacles:
            return

        new_positions: List[Coordinate] = []
        occupied_static = {self.robot_pos, self.destination}
        current_positions = set(self.dynamic_obstacles)

        for obstacle in self.dynamic_obstacles:
            current_positions.discard(obstacle)
            candidate = obstacle

            should_move = self.rng.random() < self.config.obstacle_move_probability
            if should_move:
                options: List[Coordinate] = [obstacle]
                for dx, dy in ACTIONS.values():
                    options.append((obstacle[0] + dx, obstacle[1] + dy))
                self.rng.shuffle(options)

                for nxt in options:
                    if not self.in_bounds(nxt):
                        continue
                    if nxt in occupied_static:
                        continue
                    if nxt in current_positions:
                        continue
                    if nxt in new_positions:
                        continue
                    candidate = nxt
                    break

            new_positions.append(candidate)
            current_positions.add(candidate)

        self.dynamic_obstacles = new_positions

    def _neighbors(self, cell: Coordinate, blocked: Set[Coordinate]) -> List[Coordinate]:
        neighbors: List[Coordinate] = []
        for dx, dy in ACTIONS.values():
            candidate = (cell[0] + dx, cell[1] + dy)
            if self.in_bounds(candidate) and candidate not in blocked:
                neighbors.append(candidate)
        return neighbors

    def _reconstruct_path(self, came_from: Dict[Coordinate, Coordinate | None], goal: Coordinate) -> List[Coordinate]:
        path = [goal]
        while came_from[path[-1]] is not None:
            path.append(came_from[path[-1]])
        path.reverse()
        return path

    def _filter_visible_cell(self, cells: Iterable[Coordinate], origin: Coordinate, radius: int) -> List[Coordinate]:
        """Filter cells to only those visible from origin (within Manhattan distance radius)."""
        visible = []
        for cell in cells:
            distance = abs(cell[0] - origin[0]) + abs(cell[1] - origin[1])
            if distance <= radius:
                visible.append(cell)
        return visible
