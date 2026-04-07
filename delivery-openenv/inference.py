"""
OpenEnv Inference Script for Delivery Environment

This script implements an LLM-based agent for navigation in a grid-world delivery environment.
It follows the OpenEnv specification with proper logging and scoring.

MANDATORY environment variables:
- API_BASE_URL: The API endpoint for the LLM (default: https://router.huggingface.co/v1)
- MODEL_NAME: The model identifier to use for inference (default: Qwen/Qwen2.5-72B-Instruct)
- HF_TOKEN: Your Hugging Face API key
"""

import os
import sys
import textwrap
from typing import List, Optional, Tuple

# Add backend to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from openai import OpenAI
from env.delivery_env import DeliveryEnv
from env.tasks import get_task_config
from env.grader import grade_easy, grade_medium, grade_hard

# Environment configuration
API_KEY = os.getenv("HF_TOKEN") or os.getenv("API_KEY")
API_BASE_URL = os.getenv("API_BASE_URL", "https://router.huggingface.co/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "Qwen/Qwen2.5-72B-Instruct")

# Task configuration
TASK_NAME = os.getenv("TASK_NAME", "easy")
BENCHMARK = "delivery-openenv"
MAX_STEPS = 100
TEMPERATURE = 0.7
MAX_TOKENS = 200

# Action mappings
ACTIONS = {
    0: "up",
    1: "down",
    2: "left",
    3: "right",
}

ACTION_NAMES = {
    "up": 0,
    "down": 1,
    "left": 2,
    "right": 3,
}


def validate_environment() -> None:
    """Validate that all required environment variables are set."""
    if not API_KEY:
        raise ValueError("HF_TOKEN or API_KEY environment variable is required")
    if not API_BASE_URL:
        raise ValueError("API_BASE_URL environment variable is required")
    if not MODEL_NAME:
        raise ValueError("MODEL_NAME environment variable is required")


def log_start(task: str, env: str, model: str) -> None:
    """Log the start of an episode."""
    print(f"[START] task={task} env={env} model={model}", flush=True)


def log_step(step: int, action: str, reward: float, done: bool, error: Optional[str]) -> None:
    """Log a step in the episode."""
    error_val = error if error else "null"
    done_val = str(done).lower()
    print(
        f"[STEP] step={step} action={action} reward={reward:.2f} done={done_val} error={error_val}",
        flush=True,
    )


def log_end(success: bool, steps: int, score: float, rewards: List[float]) -> None:
    """Log the end of an episode."""
    rewards_str = ",".join(f"{r:.2f}" for r in rewards)
    success_val = str(success).lower()
    print(f"[END] success={success_val} steps={steps} score={score:.2f} rewards={rewards_str}", flush=True)


def build_state_prompt(state: dict, step: int, completed_targets: int, total_targets: int) -> str:
    """Build a prompt that describes the current state for the LLM."""
    pos = state.get("state", (0, 0))
    done = state.get("done", False)
    map_info = state.get("map", {})
    remaining = state.get("remaining_points", [])
    trail = state.get("trail", [])
    
    current_target = None
    if remaining:
        current_target = remaining[0]
    
    prompt = textwrap.dedent(f"""
        You are navigating a grid-based delivery environment.
        
        Current Step: {step}
        Grid Size: {map_info.get('width', 8)}x{map_info.get('height', 8)}
        Your Position: {pos}
        
        Task Progress:
        - Deliveries Completed: {completed_targets}/{total_targets}
        - Remaining Delivery Points: {remaining}
        - Current Target: {current_target}
        
        Grid Information:
        - Start: {map_info.get('start', (0, 0))}
        - Final Destination: {map_info.get('destination', (7, 7))}
        - Obstacles: {map_info.get('obstacles', [])}
        
        Available Actions: up (0), down (1), left (2), right (3)
        
        Respond with ONLY the action number (0, 1, 2, or 3) - nothing else.
    """).strip()
    
    return prompt


def get_next_action(client: OpenAI, state: dict, step: int, completed_targets: int, total_targets: int) -> Tuple[int, str]:
    """Get the next action from the LLM."""
    prompt = build_state_prompt(state, step, completed_targets, total_targets)
    
    try:
        completion = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "user", "content": prompt},
            ],
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
            stream=False,
        )
        response = (completion.choices[0].message.content or "").strip()
        
        # Try to parse the response as an action number
        try:
            action_num = int(response)
            if action_num in ACTIONS:
                return action_num, ACTIONS[action_num]
            else:
                # Default to a safe action
                return 0, "up"
        except (ValueError, TypeError):
            # If response is not a number, default to a safe action
            return 0, "up"
    except Exception as exc:
        print(f"[DEBUG] Model request failed: {exc}", flush=True)
        return 0, "up"


def grade_task(task_name: str, steps_taken: int, reached_goal: bool) -> float:
    """Grade the task based on steps and completion."""
    if task_name == "easy":
        return grade_easy(steps_taken, reached_goal)
    elif task_name == "medium":
        return grade_medium(steps_taken, reached_goal)
    elif task_name == "hard":
        return grade_hard(steps_taken, reached_goal)
    else:
        return 0.0


def run_episode(task_name: str, client: OpenAI) -> Tuple[bool, int, float, List[float]]:
    """Run a single episode of the delivery environment."""
    
    try:
        # Get task configuration
        config = get_task_config(task_name)
        env = DeliveryEnv(config)
        
        # Initialize
        rewards: List[float] = []
        steps_taken = 0
        success = False
        
        # Log episode start
        log_start(task=task_name, env=BENCHMARK, model=MODEL_NAME)
        
        # Reset environment
        state = env.reset()
        last_reward = 0.0
        completed_targets = 0
        total_targets = len(env.destinations)
        
        # Run episode
        for step in range(1, MAX_STEPS + 1):
            if state.get("done", False):
                break
            
            # Get action from LLM
            action_num, action_name = get_next_action(client, state, step, completed_targets, total_targets)
            
            # Take step
            try:
                state = env.step(action_num)
                reward = state.get("reward", 0.0)
                done = state.get("done", False)
                error = None
            except Exception as e:
                reward = 0.0
                done = True
                error = str(e)
                state = {"done": True}
            
            rewards.append(reward)
            steps_taken = step
            last_reward = reward
            
            # Update completed targets
            metrics = state.get("metrics", {})
            if metrics:
                completed_targets = metrics.get("deliveries_completed", 0)
            
            # Log step
            log_step(step=step, action=action_name, reward=reward, done=done, error=error)
            
            if done:
                break
        
        # Calculate final score
        metrics = state.get("metrics", {})
        reached_goal = state.get("done", False) and completed_targets == total_targets
        score = grade_task(task_name, steps_taken, reached_goal)
        success = score > 0.0
        
        # Log episode end
        log_end(success=success, steps=steps_taken, score=score, rewards=rewards)
        
        return success, steps_taken, score, rewards
        
    except Exception as e:
        print(f"[DEBUG] Episode failed: {e}", flush=True)
        log_end(success=False, steps=0, score=0.0, rewards=[])
        return False, 0, 0.0, []


def main() -> None:
    """Main entry point."""
    # Validate environment
    try:
        validate_environment()
    except ValueError as e:
        print(f"[ERROR] {e}", flush=True)
        sys.exit(1)
    
    # Create OpenAI client
    client = OpenAI(base_url=API_BASE_URL, api_key=API_KEY)
    
    # Run episode
    run_episode(TASK_NAME, client)


if __name__ == "__main__":
    main()
