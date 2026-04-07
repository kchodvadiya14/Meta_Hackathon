from __future__ import annotations

from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import permutations, product
from typing import Dict, List, Optional, Tuple

import requests

from env.delivery_env import DeliveryEnv
from env.tasks import Coordinate, TaskConfig, get_task_config


@dataclass(frozen=True)
class RoutePlan:
    path: List[Coordinate]
    actions: List[int]
    route_order: List[Coordinate]
    steps: int
    cost: float


DIRECTION_TO_ACTION: Dict[Coordinate, int] = {
    (0, -1): 0,
    (0, 1): 1,
    (-1, 0): 2,
    (1, 0): 3,
}


def manhattan(a: Coordinate, b: Coordinate) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def astar_path(width: int, height: int, start: Coordinate, goal: Coordinate, blocked: set[Coordinate]) -> Optional[List[Coordinate]]:
    if start == goal:
        return [start]

    open_set: List[Tuple[int, int, Coordinate]] = []
    heappush(open_set, (manhattan(start, goal), 0, start))
    came_from: Dict[Coordinate, Coordinate | None] = {start: None}
    g_score: Dict[Coordinate, int] = {start: 0}

    while open_set:
        _, current_cost, current = heappop(open_set)
        if current == goal:
            return _reconstruct_path(came_from, goal)

        if current_cost > g_score.get(current, 10**9):
            continue

        for dx, dy in DIRECTION_TO_ACTION:
            nxt = (current[0] + dx, current[1] + dy)
            if not (0 <= nxt[0] < width and 0 <= nxt[1] < height) or nxt in blocked:
                continue

            tentative = current_cost + 1
            if tentative < g_score.get(nxt, 10**9):
                came_from[nxt] = current
                g_score[nxt] = tentative
                priority = tentative + manhattan(nxt, goal)
                heappush(open_set, (priority, tentative, nxt))

    return None


def build_route_plan(config: TaskConfig) -> RoutePlan:
    blocked = set(config.obstacles)
    delivery_points = list(config.delivery_points)
    waypoint_count = len(delivery_points)

    if waypoint_count == 0:
        direct = astar_path(config.width, config.height, config.start, config.destination, blocked)
        if direct is None:
            raise ValueError("No route found from start to destination")
        return _path_to_plan(direct, [])

    pair_paths: Dict[Tuple[Coordinate, Coordinate], List[Coordinate]] = {}

    nodes = [config.start, *delivery_points, config.destination]
    for source, target in product(nodes, nodes):
        if source == target:
            continue
        path = astar_path(config.width, config.height, source, target, blocked)
        if path is not None:
            pair_paths[(source, target)] = path

    route_order = _solve_best_route(config.start, delivery_points, config.destination, pair_paths)
    full_path = _stitch_route(config.start, route_order, config.destination, pair_paths)
    if full_path is None:
        raise ValueError("No feasible route found for the current task")

    return _path_to_plan(full_path, route_order)


def _solve_best_route(
    start: Coordinate,
    delivery_points: List[Coordinate],
    destination: Coordinate,
    pair_paths: Dict[Tuple[Coordinate, Coordinate], List[Coordinate]],
) -> List[Coordinate]:
    if not delivery_points:
        return []

    count = len(delivery_points)
    all_mask = (1 << count) - 1
    dp: Dict[Tuple[int, int], Tuple[int, Optional[int]]] = {}

    for index, point in enumerate(delivery_points):
        path = pair_paths.get((start, point))
        if path is not None:
            dp[(1 << index, index)] = (len(path) - 1, None)

    for mask in range(all_mask + 1):
        for last in range(count):
            state = (mask, last)
            if state not in dp:
                continue
            current_cost, _ = dp[state]
            for nxt_index, nxt_point in enumerate(delivery_points):
                if mask & (1 << nxt_index):
                    continue
                segment = pair_paths.get((delivery_points[last], nxt_point))
                if segment is None:
                    continue
                next_state = (mask | (1 << nxt_index), nxt_index)
                next_cost = current_cost + len(segment) - 1
                if next_state not in dp or next_cost < dp[next_state][0]:
                    dp[next_state] = (next_cost, last)

    best_last = None
    best_cost = 10**9
    for last in range(count):
        state = (all_mask, last)
        if state not in dp:
            continue
        path_to_dest = pair_paths.get((delivery_points[last], destination))
        if path_to_dest is None:
            continue
        total_cost = dp[state][0] + len(path_to_dest) - 1
        if total_cost < best_cost:
            best_cost = total_cost
            best_last = last

    if best_last is None:
        raise ValueError("No optimal route could be built for the delivery points")

    order: List[Coordinate] = []
    mask = all_mask
    last = best_last
    while True:
        order.append(delivery_points[last])
        _, prev = dp[(mask, last)]
        if prev is None:
            break
        mask &= ~(1 << last)
        last = prev
    order.reverse()
    return order


def _stitch_route(
    start: Coordinate,
    route_order: List[Coordinate],
    destination: Coordinate,
    pair_paths: Dict[Tuple[Coordinate, Coordinate], List[Coordinate]],
) -> Optional[List[Coordinate]]:
    if not route_order:
        return pair_paths.get((start, destination))

    stitched: List[Coordinate] = [start]
    cursor = start
    for point in [*route_order, destination]:
        segment = pair_paths.get((cursor, point))
        if segment is None:
            return None
        stitched.extend(segment[1:])
        cursor = point
    return stitched


def _path_to_plan(path: List[Coordinate], route_order: List[Coordinate]) -> RoutePlan:
    actions: List[int] = []
    for current, nxt in zip(path, path[1:]):
        delta = (nxt[0] - current[0], nxt[1] - current[1])
        actions.append(DIRECTION_TO_ACTION[delta])
    return RoutePlan(path=path, actions=actions, route_order=list(route_order), steps=max(0, len(path) - 1), cost=float(max(0, len(path) - 1)))


def _reconstruct_path(came_from: Dict[Coordinate, Coordinate | None], goal: Coordinate) -> List[Coordinate]:
    path = [goal]
    while came_from[path[-1]] is not None:
        path.append(came_from[path[-1]])
    path.reverse()
    return path


def build_route_plan_for_env(env: DeliveryEnv, blocked_override: Optional[set[Coordinate]] = None) -> RoutePlan:
    start = env.robot_pos
    targets = list(env.remaining_points)
    blocked = set(blocked_override) if blocked_override is not None else set(env.blocked_cells())

    if not targets:
        return RoutePlan(path=[start], actions=[], route_order=[], steps=0, cost=0.0)

    pair_paths: Dict[Tuple[Coordinate, Coordinate], List[Coordinate]] = {}
    nodes = [start, *targets]
    for source, target in product(nodes, nodes):
        if source == target:
            continue
        try:
            pair_paths[(source, target)] = env.astar_path(source, target, blocked)
        except ValueError:
            continue

    best_path: Optional[List[Coordinate]] = None
    best_order: Optional[Tuple[Coordinate, ...]] = None
    best_steps = 10**9

    for order in permutations(targets):
        stitched = [start]
        cursor = start
        feasible = True
        steps = 0

        for target in order:
            segment = pair_paths.get((cursor, target))
            if segment is None:
                feasible = False
                break
            stitched.extend(segment[1:])
            steps += len(segment) - 1
            cursor = target

        if feasible and steps < best_steps:
            best_steps = steps
            best_order = order
            best_path = stitched

    if best_path is None or best_order is None:
        raise ValueError("No feasible optimal path from current state")

    return _path_to_plan(best_path, list(best_order))


def run_task_via_api(task_name: str, base_url: str = "http://127.0.0.1:8000", max_steps: int = 500) -> None:
    print("[START]")
    print(f"[TASK] {task_name}")
    try:
        session = requests.Session()
        reset_response = session.post(f"{base_url}/reset", json={"task": task_name}, timeout=15)
        reset_response.raise_for_status()
        initial_state = reset_response.json()
        
        # Extract task configuration for time window awareness
        config = get_task_config(task_name)
        if config.time_windows:
            print(f"[INFO] Time windows enabled: {config.time_windows}")

        step_number = 0
        while step_number < max_steps:
            plan_response = session.get(f"{base_url}/optimal-path", timeout=15)
            plan_response.raise_for_status()
            plan = plan_response.json()
            actions = plan.get("actions", [])
            if not actions:
                break

            step_response = session.post(
                f"{base_url}/step",
                json={"action": actions[0]},
                timeout=15,
            )
            step_response.raise_for_status()
            state_snapshot = step_response.json()

            step_number += 1
            state = tuple(state_snapshot.get("state", [0, 0]))
            action = int(actions[0])
            reward = float(state_snapshot.get("reward", 0.0))
            metrics = state_snapshot.get("metrics", {})
            
            # Enhanced logging for advanced features
            extra_info = ""
            if "time_window_violations" in metrics:
                extra_info += f" | TW_violations: {metrics['time_window_violations']}"
            if "on_time_deliveries" in metrics:
                extra_info += f" | On-time: {metrics['on_time_deliveries']}"
            
            print(f"[STEP] {step_number} | {state} | {action} | {reward}{extra_info}")

            if state_snapshot.get("done", False):
                final_metrics = metrics
                print(f"[COMPLETE] Deliveries: {final_metrics.get('deliveries_completed', 0)}/{final_metrics.get('deliveries_total', 0)}")
                print(f"[SCORE] Efficiency: {final_metrics.get('efficiency_pct', 0)}% | Task Score: {final_metrics.get('task_score', 0)}")
                break
    except Exception as e:
        # Keep the runner robust and prevent one failed task from aborting all tasks.
        print(f"[ERROR] {str(e)}")
    finally:
        print("[END]")


def run_all_tasks_via_api(base_url: str = "http://127.0.0.1:8000") -> None:
    # Original tasks
    original_tasks = ("easy", "medium", "hard")
    # New advanced tasks
    advanced_tasks = ("timed_medium", "multi_agent", "hard_partial")
    
    print("=" * 60)
    print("RUNNING BASELINE TASKS")
    print("=" * 60)
    for task_name in original_tasks:
        run_task_via_api(task_name=task_name, base_url=base_url)
        print()
    
    print("=" * 60)
    print("RUNNING ADVANCED TASKS")
    print("=" * 60)
    for task_name in advanced_tasks:
        run_task_via_api(task_name=task_name, base_url=base_url, max_steps=600)
        print()


if __name__ == "__main__":
    run_all_tasks_via_api()
