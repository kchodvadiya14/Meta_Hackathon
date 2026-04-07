EASY_MAX_STEPS = 20
MEDIUM_MAX_STEPS = 40
HARD_MAX_STEPS = 70
TIMED_MAX_STEPS = 40
MULTI_AGENT_MAX_STEPS = 80
HARD_PARTIAL_MAX_STEPS = 70


def _score_with_max_steps(steps_taken: int, reached_goal: bool, max_steps: int) -> float:
    if not reached_goal:
        return 0.0

    score = max(0.0, 1.0 - (steps_taken / max_steps))
    return round(score, 3)


def _efficiency_bracket(efficiency_ratio: float) -> tuple[str, float]:
    """Calculate efficiency bracket and multiplier.
    
    Args:
        efficiency_ratio: optimal_steps / actual_steps (perfect=1.0, worse<1.0)
    
    Returns:
        tuple of (bracket_name, score_multiplier)
    """
    if efficiency_ratio >= 0.95:
        return "perfect", 1.0
    elif efficiency_ratio >= 0.85:
        return "excellent", 0.95
    elif efficiency_ratio >= 0.70:
        return "good", 0.85
    elif efficiency_ratio >= 0.50:
        return "passed", 0.70
    else:
        return "failed", 0.0


def grade_easy(steps_taken: int, reached_goal: bool) -> float:
    return _score_with_max_steps(steps_taken, reached_goal, EASY_MAX_STEPS)


def grade_medium(steps_taken: int, reached_goal: bool) -> float:
    return _score_with_max_steps(steps_taken, reached_goal, MEDIUM_MAX_STEPS)


def grade_hard(steps_taken: int, reached_goal: bool) -> float:
    return _score_with_max_steps(steps_taken, reached_goal, HARD_MAX_STEPS)


def grade_timed(state: dict) -> tuple[float, str]:
    """Grade time-constrained delivery task.
    
    Factors:
    - Success (reached goal and all deliveries)
    - On-time delivery compliance
    - Efficiency bracket
    """
    steps = state.get("steps", 0)
    delivered = state.get("delivered", False)
    metrics = state.get("metrics", {})
    
    # Base score from efficiency
    if not delivered:
        return 0.0, "Delivery failed"
    
    efficiency = max(0.0, 1.0 - (steps / TIMED_MAX_STEPS))
    
    # Time window bonus
    on_time = metrics.get("on_time_deliveries", 0)
    violations = metrics.get("time_window_violations", 0)
    total_deliveries = metrics.get("deliveries_total", 1)
    
    time_compliance = 1.0
    if total_deliveries > 0:
        time_compliance = (on_time / total_deliveries) * 1.1  # 10% bonus for on-time
    
    score = round(min(1.0, efficiency * time_compliance), 3)
    message = f"On-time: {on_time}/{total_deliveries}, Violations: {violations}"
    return score, message


def grade_multi_agent(state: dict) -> tuple[float, str]:
    """Grade cooperative multi-agent delivery task.
    
    Factors:
    - All agents reached destinations
    - Task efficiency
    - Cooperation quality
    """
    steps = state.get("steps", 0)
    delivered = state.get("delivered", False)
    metrics = state.get("metrics", {})
    
    if not delivered:
        return 0.0, "Multi-agent delivery failed"
    
    efficiency = max(0.0, 1.0 - (steps / MULTI_AGENT_MAX_STEPS))
    
    # Bonus for completing with multiple agents
    deliveries = metrics.get("deliveries_completed", 0)
    total = metrics.get("deliveries_total", 1)
    
    completion_bonus = 1.0 if deliveries == total else 0.8
    
    score = round(min(1.0, efficiency * completion_bonus), 3)
    message = f"Completed: {deliveries}/{total}, Efficiency: {efficiency:.2%}"
    return score, message


def grade_hard_partial(state: dict) -> tuple[float, str]:
    """Grade hard task with partial observability (limited sight).
    
    Factors:
    - Successful navigation with limited visibility
    - All deliveries completed
    - Efficiency under visibility constraint
    """
    steps = state.get("steps", 0)
    delivered = state.get("delivered", False)
    metrics = state.get("metrics", {})
    
    if not delivered:
        return 0.0, "Hard partial task failed"
    
    efficiency = max(0.0, 1.0 - (steps / HARD_PARTIAL_MAX_STEPS))
    
    # Difficulty bonus for partial observability
    difficulty_bonus = 1.15  # 15% bonus for solving under limited visibility
    
    score = round(min(1.0, efficiency * difficulty_bonus), 3)
    message = f"Solved under partial observability, Efficiency: {efficiency:.2%}"
    return score, message


def grade_episode(state: dict, optimal_steps: int) -> tuple[float, str]:
    # Backward-compatible wrapper used by the current API route.
    # state dict should have 'steps' and 'delivered' keys
    steps = state.get("steps", 0) if isinstance(state, dict) else getattr(state, "steps", 0)
    delivered = state.get("delivered", False) if isinstance(state, dict) else getattr(state, "delivered", False)
    score = _score_with_max_steps(steps, delivered, max(1, optimal_steps))
    message = "Delivery completed" if delivered else "Delivery failed"
    return score, message
