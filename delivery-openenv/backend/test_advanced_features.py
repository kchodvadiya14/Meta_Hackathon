#!/usr/bin/env python
"""Test script for advanced OpenEnv features."""

from env.tasks import get_task_config
from env.delivery_env import DeliveryEnv
from env.grader import grade_timed, grade_multi_agent, grade_hard_partial
import random


def test_timed_medium():
    """Test time window tracking in timed_medium task."""
    print("\n" + "=" * 70)
    print("TEST: timed_medium with time window tracking")
    print("=" * 70)
    
    config = get_task_config("timed_medium")
    print(f"Task: {config.name}")
    print(f"Grid: {config.width}x{config.height}")
    print(f"Delivery Points: {config.delivery_points}")
    print(f"Time Windows: {config.time_windows}")
    print()
    
    env = DeliveryEnv(config)
    state = env.reset()
    
    print("Initial State:")
    print(f"  Robot Position: {state['state']}")
    print(f"  Remaining Deliveries: {state['remaining_destinations']}")
    print()
    
    # Simulate random steps
    random.seed(42)
    step_count = 0
    
    print("Simulating random steps with time window tracking:")
    print("-" * 70)
    
    while step_count < 20 and not state["done"]:
        action = random.choice([0, 1, 2, 3])
        state = env.step(action)
        step_count += 1
        
        metrics = state["metrics"]
        print(f"Step {step_count}: Pos={state['state']}, Reward={state['reward']:.1f}")
        print(f"  Deliveries: {metrics['deliveries_completed']}/{metrics['deliveries_total']}")
        print(f"  On-time: {metrics['on_time_deliveries']}, Violations: {metrics['time_window_violations']}")
    
    print("\n✓ timed_medium test complete")
    return state


def test_multi_agent():
    """Test multi-agent task."""
    print("\n" + "=" * 70)
    print("TEST: multi_agent cooperative delivery")
    print("=" * 70)
    
    config = get_task_config("multi_agent")
    print(f"Task: {config.name}")
    print(f"Grid: {config.width}x{config.height}")
    print(f"Agents: {config.num_agents}")
    print(f"Delivery Points: {config.delivery_points}")
    print()
    
    env = DeliveryEnv(config)
    state = env.reset()
    
    print("Initial State:")
    print(f"  Robot Position: {state['state']}")
    print(f"  Remaining Deliveries: {len(state['remaining_destinations'])}")
    print()
    
    # Simulate a few steps
    random.seed(42)
    step_count = 0
    
    print("Simulating steps:")
    print("-" * 70)
    
    while step_count < 10 and not state["done"]:
        action = random.choice([0, 1, 2, 3])
        state = env.step(action)
        step_count += 1
        
        metrics = state["metrics"]
        print(f"Step {step_count}: {state['state']}, Reward={state['reward']:.1f}, Deliveries: {metrics['deliveries_completed']}/{metrics['deliveries_total']}")
    
    print("\n✓ multi_agent test complete")
    return state


def test_hard_partial():
    """Test hard task with partial observability."""
    print("\n" + "=" * 70)
    print("TEST: hard_partial with limited observability")
    print("=" * 70)
    
    config = get_task_config("hard_partial")
    print(f"Task: {config.name}")
    print(f"Grid: {config.width}x{config.height}")
    print(f"Partial Observability: {config.partial_observability}")
    print(f"Delivery Points: {config.delivery_points}")
    print()
    
    env = DeliveryEnv(config)
    state = env.reset()
    
    print("Initial State:")
    print(f"  Robot Position: {state['state']}")
    print(f"  Visible Destinations: {state['map']['destinations']}")
    print(f"  All Delivery Points: {state['completed_points'] + state['remaining_points']}")
    print()
    
    # Simulate steps and check visibility filtering
    random.seed(42)
    step_count = 0
    
    print("Simulating steps with visibility filtering:")
    print("-" * 70)
    
    while step_count < 15 and not state["done"]:
        action = random.choice([0, 1, 2, 3])
        state = env.step(action)
        step_count += 1
        
        visible_count = len(state["map"]["destinations"])
        print(f"Step {step_count}: Pos={state['state']}, Visible destinations: {visible_count}, Reward={state['reward']:.1f}")
    
    print("\n✓ hard_partial test complete")
    return state


def main():
    """Run all tests."""
    print("\n" + "=" * 70)
    print("ADVANCED FEATURES TEST SUITE")
    print("=" * 70)
    
    try:
        # Test each advanced feature
        state1 = test_timed_medium()
        state2 = test_multi_agent()
        state3 = test_hard_partial()
        
        print("\n" + "=" * 70)
        print("ALL TESTS PASSED ✓")
        print("=" * 70)
        
    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
