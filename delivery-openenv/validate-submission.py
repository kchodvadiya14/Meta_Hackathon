#!/usr/bin/env python3
"""
Pre-submission Validation Script for Delivery OpenEnv

This script validates that your submission meets all the requirements for the competition.
Run this script before submitting to ensure everything is properly configured.

Usage:
    python validate-submission.py
"""

import os
import sys
import json
from pathlib import Path

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from env.tasks import TASKS
from env.grader import grade_easy, grade_medium, grade_hard
from schemas.models import TaskType


def print_header(text: str) -> None:
    """Print a formatted header."""
    print("\n" + "=" * 50)
    print(f"  {text}")
    print("=" * 50)


def print_pass(text: str) -> None:
    """Print a pass message."""
    print(f"✓ PASS: {text}")


def print_fail(text: str) -> None:
    """Print a fail message."""
    print(f"✗ FAIL: {text}")


def print_warn(text: str) -> None:
    """Print a warning message."""
    print(f"⚠ WARN: {text}")


def print_info(text: str) -> None:
    """Print an info message."""
    print(f"ℹ INFO: {text}")


def check_file_exists(path: str, description: str) -> bool:
    """Check if a file exists."""
    if os.path.isfile(path):
        print_pass(f"{description} exists at {path}")
        return True
    else:
        print_fail(f"{description} not found at {path}")
        return False


def check_environment_variables() -> bool:
    """Check that required environment variables are documented."""
    print_header("1. Environment Variables")
    
    all_ok = True
    
    required_vars = ["API_BASE_URL", "MODEL_NAME", "HF_TOKEN"]
    for var in required_vars:
        if os.getenv(var):
            print_pass(f"Environment variable {var} is set")
        else:
            print_warn(f"Environment variable {var} is not currently set (needed at runtime)")
    
    return True  # Just warnings, not failures


def check_inference_script() -> bool:
    """Check that inference.py exists and is properly structured."""
    print_header("2. Inference Script")
    
    all_ok = True
    
    # Check file exists
    if not check_file_exists("inference.py", "Root-level inference.py"):
        all_ok = False
    
    # Check file contents
    try:
        with open("inference.py", "r") as f:
            content = f.read()
        
        # Check for key imports
        checks = {
            "OpenAI client import": "from openai import OpenAI" in content or "import openai" in content,
            "[START] logging": "[START]" in content,
            "[STEP] logging": "[STEP]" in content,
            "[END] logging": "[END]" in content,
            "Environment variable checks": "HF_TOKEN" in content and "API_BASE_URL" in content and "MODEL_NAME" in content,
            "Task handling": "TASK_NAME" in content or "task_name" in content.lower(),
            "Max steps limit": "MAX_STEPS" in content,
        }
        
        for check_name, result in checks.items():
            if result:
                print_pass(f"inference.py contains {check_name}")
            else:
                print_fail(f"inference.py missing {check_name}")
                all_ok = False
    
    except Exception as e:
        print_fail(f"Error reading inference.py: {e}")
        all_ok = False
    
    return all_ok


def check_dockerfile() -> bool:
    """Check that Dockerfile exists and is valid."""
    print_header("3. Dockerfile")
    
    all_ok = True
    
    dockerfile_path = "backend/Dockerfile"
    if not check_file_exists(dockerfile_path, "Dockerfile"):
        return False
    
    # Check Dockerfile contents
    try:
        with open(dockerfile_path, "r") as f:
            content = f.read().upper()
        
        checks = {
            "Python base image": "PYTHON" in content or "FROM" in content,
            "requirements.txt copied": "REQUIREMENTS" in content,
            "Port exposed": "8000" in content or "EXPOSE" in content,
            "uvicorn command": "UVICORN" in content or "CMD" in content,
        }
        
        for check_name, result in checks.items():
            if result:
                print_pass(f"Dockerfile contains {check_name}")
            else:
                print_fail(f"Dockerfile missing {check_name}")
                all_ok = False
    
    except Exception as e:
        print_fail(f"Error reading Dockerfile: {e}")
        all_ok = False
    
    return all_ok


def check_openenv_yaml() -> bool:
    """Check that openenv.yaml exists and is valid."""
    print_header("4. OpenEnv Configuration (openenv.yaml)")
    
    yaml_path = "backend/openenv.yaml"
    if not check_file_exists(yaml_path, "openenv.yaml"):
        return False
    
    try:
        with open(yaml_path, "r") as f:
            content = f.read()
        
        checks = {
            "environment section": "environment:" in content,
            "api section": "api:" in content,
            "grid configuration": "width:" in content and "height:" in content,
        }
        
        for check_name, result in checks.items():
            if result:
                print_pass(f"openenv.yaml contains {check_name}")
            else:
                print_fail(f"openenv.yaml missing {check_name}")
                return False
    
    except Exception as e:
        print_fail(f"Error reading openenv.yaml: {e}")
        return False
    
    return True


def check_typed_models() -> bool:
    """Check that schemas are properly typed."""
    print_header("5. Typed Models (Pydantic)")
    
    try:
        from schemas.models import (
            TaskMap, Metrics, EnvironmentSnapshot,
            ResetRequest, StepRequest, StateResponse,
        )
        
        # Check that these are BaseModel subclasses
        from pydantic import BaseModel
        
        models = {
            "TaskMap": TaskMap,
            "Metrics": Metrics,
            "EnvironmentSnapshot": EnvironmentSnapshot,
            "ResetRequest": ResetRequest,
            "StepRequest": StepRequest,
            "StateResponse": StateResponse,
        }
        
        for name, model_class in models.items():
            if issubclass(model_class, BaseModel):
                print_pass(f"{name} is a properly typed Pydantic BaseModel")
            else:
                print_fail(f"{name} is not a Pydantic BaseModel")
                return False
        
        return True
    
    except Exception as e:
        print_fail(f"Error importing models: {e}")
        return False


def check_api_endpoints() -> bool:
    """Check that API endpoints exist."""
    print_header("6. OpenEnv API Endpoints")
    
    try:
        with open("backend/api/routes.py", "r") as f:
            content = f.read()
        
        endpoints = {
            "/reset endpoint": '"/reset"' in content,
            "/step endpoint": '"/step"' in content,
            "/state endpoint": '"/state"' in content,
        }
        
        for endpoint_name, result in endpoints.items():
            if result:
                print_pass(f"API has {endpoint_name}")
            else:
                print_fail(f"API missing {endpoint_name}")
                return False
        
        return True
    
    except Exception as e:
        print_fail(f"Error checking API endpoints: {e}")
        return False


def check_tasks_and_graders() -> bool:
    """Check that 3+ tasks exist with proper graders."""
    print_header("7. Tasks and Graders")
    
    try:
        # Check tasks
        task_count = len(TASKS)
        if task_count >= 3:
            print_pass(f"Found {task_count} tasks (easy, medium, hard)")
        else:
            print_fail(f"Found only {task_count} tasks (need at least 3)")
            return False
        
        # Check graders
        graders = {
            "grade_easy": grade_easy,
            "grade_medium": grade_medium,
            "grade_hard": grade_hard,
        }
        
        for grader_name, grader_func in graders.items():
            # Test grader with sample inputs
            score_success = grader_func(5, True)  # 5 steps, reached goal
            score_fail = grader_func(100, False)  # 100 steps, didn't reach goal
            
            if 0.0 <= score_success <= 1.0 and 0.0 <= score_fail <= 1.0:
                print_pass(f"{grader_name} returns scores in [0.0, 1.0] range")
                print_info(f"  - Success score (5 steps): {score_success}")
                print_info(f"  - Failure score: {score_fail}")
            else:
                print_fail(f"{grader_name} returns scores outside [0.0, 1.0] range")
                return False
        
        return True
    
    except Exception as e:
        print_fail(f"Error checking tasks and graders: {e}")
        import traceback
        traceback.print_exc()
        return False


def check_requirements() -> bool:
    """Check that all requirements are specified."""
    print_header("8. Dependencies (requirements.txt)")
    
    try:
        with open("backend/requirements.txt", "r") as f:
            content = f.read().lower()
        
        required_packages = {
            "fastapi": "fastapi" in content,
            "uvicorn": "uvicorn" in content,
            "pydantic": "pydantic" in content,
            "openai": "openai" in content,
            "requests": "requests" in content,
        }
        
        all_ok = True
        for package, found in required_packages.items():
            if found:
                print_pass(f"requirements.txt includes {package}")
            else:
                print_fail(f"requirements.txt missing {package}")
                all_ok = False
        
        return all_ok
    
    except Exception as e:
        print_fail(f"Error reading requirements.txt: {e}")
        return False


def main() -> None:
    """Run all validation checks."""
    print("\n")
    print("╔══════════════════════════════════════════════════╗")
    print("║  OpenEnv Submission Validator                   ║")
    print("║  Delivery Environment                           ║")
    print("╚══════════════════════════════════════════════════╝")
    
    checks = [
        ("Environment Variables", check_environment_variables),
        ("Inference Script", check_inference_script),
        ("Dockerfile", check_dockerfile),
        ("OpenEnv Configuration", check_openenv_yaml),
        ("Typed Models", check_typed_models),
        ("API Endpoints", check_api_endpoints),
        ("Tasks and Graders", check_tasks_and_graders),
        ("Dependencies", check_requirements),
    ]
    
    results = []
    for check_name, check_func in checks:
        try:
            result = check_func()
            results.append((check_name, result))
        except Exception as e:
            print_fail(f"Unexpected error in {check_name}: {e}")
            results.append((check_name, False))
    
    # Print summary
    print_header("Validation Summary")
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for check_name, result in results:
        status = "✓" if result else "✗"
        print(f"{status} {check_name}")
    
    print(f"\nPassed: {passed}/{total}")
    
    if passed == total:
        print("\n✓ All checks passed! Your submission is ready.")
        sys.exit(0)
    else:
        print("\n✗ Some checks failed. Please fix the issues above.")
        sys.exit(1)


if __name__ == "__main__":
    main()
