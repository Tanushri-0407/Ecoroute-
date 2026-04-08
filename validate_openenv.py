#!/usr/bin/env python3
"""
OpenEnv Compliance Validator for EcoRoute
Checks all required files, API endpoints, and environment spec.
"""

import os
import sys
import json
import yaml
import subprocess
import requests
from pathlib import Path

# ANSI colors
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
RESET = "\033[0m"

def check_file_exists(filepath, description):
    """Check if a required file exists"""
    if os.path.exists(filepath):
        print(f"{GREEN}✓ {description} exists: {filepath}{RESET}")
        return True
    else:
        print(f"{RED}✗ Missing {description}: {filepath}{RESET}")
        return False

def validate_openenv_yaml():
    """Validate openenv.yaml structure"""
    yaml_path = "openenv.yaml"
    if not os.path.exists(yaml_path):
        return False
    
    try:
        with open(yaml_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Required top-level keys
        required_keys = ["name", "version", "description", "environment", "action_space", "observation_space", "tasks"]
        for key in required_keys:
            if key not in config:
                print(f"{RED}✗ Missing '{key}' in openenv.yaml{RESET}")
                return False
        
        # Check action_space
        action_space = config.get("action_space", {})
        if action_space.get("type") not in ["categorical", "discrete"]:
            print(f"{RED}✗ action_space.type must be 'categorical' or 'discrete' (found: {action_space.get('type')}){RESET}")
            return False
        
        if "actions" not in action_space:
            print(f"{RED}✗ action_space missing 'actions' list{RESET}")
            return False
        
        # Check observation_space
        obs_space = config.get("observation_space", {})
        expected_obs = ["battery", "location", "electricity_price", "packages_delivered", "current_target", "step_count"]
        for field in expected_obs:
            if field not in obs_space:
                print(f"{RED}✗ observation_space missing '{field}'{RESET}")
                return False
        
        # Check tasks (minimum 3)
        tasks = config.get("tasks", [])
        if len(tasks) < 3:
            print(f"{RED}✗ Need at least 3 tasks (found {len(tasks)}){RESET}")
            return False
        
        difficulty_levels = [t.get("difficulty") for t in tasks]
        if "easy" not in difficulty_levels or "medium" not in difficulty_levels or "hard" not in difficulty_levels:
            print(f"{RED}✗ Tasks must include easy, medium, hard difficulties{RESET}")
            return False
        
        print(f"{GREEN}✓ openenv.yaml is valid{RESET}")
        return True
    except Exception as e:
        print(f"{RED}✗ Error parsing openenv.yaml: {e}{RESET}")
        return False

def validate_environment_py():
    """Check environment.py for required classes and methods"""
    env_path = "environment.py"
    if not os.path.exists(env_path):
        return False
    
    try:
        with open(env_path, 'r') as f:
            content = f.read()
        
        # Check for required classes
        if "class Observation" not in content:
            print(f"{RED}✗ Missing Observation class in environment.py{RESET}")
            return False
        if "class Action" not in content:
            print(f"{RED}✗ Missing Action class in environment.py{RESET}")
            return False
        if "class Reward" not in content:
            print(f"{RED}✗ Missing Reward class in environment.py{RESET}")
            return False
        if "class DeliveryEnv" not in content:
            print(f"{RED}✗ Missing DeliveryEnv class in environment.py{RESET}")
            return False
        
        # Check required methods
        if "def reset(self)" not in content:
            print(f"{RED}✗ Missing reset() method{RESET}")
            return False
        if "def step(self" not in content:
            print(f"{RED}✗ Missing step() method{RESET}")
            return False
        if "def state(self)" not in content:
            print(f"{RED}✗ Missing state() method{RESET}")
            return False
        
        # Check that step returns Reward object
        if "return self.get_observation(), reward_obj, done" not in content:
            print(f"{YELLOW}⚠ Warning: step() may not be returning Reward object (check return statement){RESET}")
        
        print(f"{GREEN}✓ environment.py has required classes and methods{RESET}")
        return True
    except Exception as e:
        print(f"{RED}✗ Error checking environment.py: {e}{RESET}")
        return False

def validate_app_py():
    """Check app.py for FastAPI endpoints"""
    app_path = "app.py"
    if not os.path.exists(app_path):
        print(f"{YELLOW}⚠ app.py not found (required for HF Space deployment){RESET}")
        return False
    
    try:
        with open(app_path, 'r') as f:
            content = f.read()
        
        # Check for FastAPI
        if "from fastapi import FastAPI" not in content:
            print(f"{RED}✗ app.py missing FastAPI import{RESET}")
            return False
        
        # Check endpoints
        endpoints = ["@app.post(\"/reset\")", "@app.post(\"/step\")", "@app.get(\"/state\")"]
        for endpoint in endpoints:
            if endpoint not in content:
                print(f"{RED}✗ Missing endpoint {endpoint} in app.py{RESET}")
                return False
        
        print(f"{GREEN}✓ app.py has required FastAPI endpoints{RESET}")
        return True
    except Exception as e:
        print(f"{RED}✗ Error checking app.py: {e}{RESET}")
        return False

def validate_dockerfile():
    """Check Dockerfile exists and has basic structure"""
    docker_path = "Dockerfile"
    if not os.path.exists(docker_path):
        print(f"{RED}✗ Dockerfile missing{RESET}")
        return False
    
    try:
        with open(docker_path, 'r') as f:
            content = f.read()
        
        if "FROM python" not in content:
            print(f"{RED}✗ Dockerfile should start with FROM python{RESET}")
            return False
        if "COPY" not in content:
            print(f"{RED}✗ Dockerfile missing COPY instructions{RESET}")
            return False
        if "CMD" not in content:
            print(f"{RED}✗ Dockerfile missing CMD instruction{RESET}")
            return False
        
        print(f"{GREEN}✓ Dockerfile exists and has basic structure{RESET}")
        return True
    except Exception as e:
        print(f"{RED}✗ Error checking Dockerfile: {e}{RESET}")
        return False

def validate_inference_log_format():
    """Quick check that inference.py produces correct log format (dry run mock)"""
    inf_path = "inference.py"
    if not os.path.exists(inf_path):
        print(f"{YELLOW}⚠ inference.py not found (baseline script required){RESET}")
        return False
    
    try:
        with open(inf_path, 'r') as f:
            content = f.read()
        
        # Check for required log functions
        if "def log_start" not in content:
            print(f"{RED}✗ inference.py missing log_start function{RESET}")
            return False
        if "def log_step" not in content:
            print(f"{RED}✗ inference.py missing log_step function{RESET}")
            return False
        if "def log_end" not in content:
            print(f"{RED}✗ inference.py missing log_end function{RESET}")
            return False
        
        # Check that log format matches spec
        if "[START]" not in content or "[STEP]" not in content or "[END]" not in content:
            print(f"{RED}✗ inference.py log format doesn't match required [START]/[STEP]/[END]{RESET}")
            return False
        
        print(f"{GREEN}✓ inference.py has required log functions{RESET}")
        return True
    except Exception as e:
        print(f"{RED}✗ Error checking inference.py: {e}{RESET}")
        return False

def validate_requirements():
    """Check requirements.txt has necessary packages"""
    req_path = "requirements.txt"
    if not os.path.exists(req_path):
        print(f"{YELLOW}⚠ requirements.txt not found{RESET}")
        return False
    
    try:
        with open(req_path, 'r') as f:
            content = f.read()
        
        required_packages = ["fastapi", "uvicorn", "pydantic", "openai"]
        missing = [pkg for pkg in required_packages if pkg not in content.lower()]
        
        if missing:
            print(f"{YELLOW}⚠ Missing recommended packages in requirements.txt: {missing}{RESET}")
        else:
            print(f"{GREEN}✓ requirements.txt has essential packages{RESET}")
        return True
    except Exception as e:
        print(f"{RED}✗ Error checking requirements.txt: {e}{RESET}")
        return False

def validate_readme():
    """Check README.md exists and has required sections"""
    readme_path = "README.md"
    if not os.path.exists(readme_path):
        print(f"{RED}✗ README.md missing{RESET}")
        return False
    
    try:
        with open(readme_path, 'r') as f:
            content = f.read()
        
        required_sections = ["action", "observation", "reward", "task", "setup"]
        missing = [sec for sec in required_sections if sec not in content.lower()]
        
        if missing:
            print(f"{YELLOW}⚠ README.md missing sections: {missing}{RESET}")
        else:
            print(f"{GREEN}✓ README.md has key sections{RESET}")
        return True
    except Exception as e:
        print(f"{RED}✗ Error checking README.md: {e}{RESET}")
        return False

def run_docker_build_test():
    """Attempt to build Docker image (optional, may take time)"""
    print("\nTesting Docker build (this may take a minute)...")
    try:
        result = subprocess.run(
            ["docker", "build", "-t", "ecoroute-test", "."],
            capture_output=True,
            text=True,
            timeout=120
        )
        if result.returncode == 0:
            print(f"{GREEN}✓ Docker build successful{RESET}")
            return True
        else:
            print(f"{RED}✗ Docker build failed{RESET}")
            print(result.stderr[:500])
            return False
    except FileNotFoundError:
        print(f"{YELLOW}⚠ Docker not installed – skipping Docker build test{RESET}")
        return True
    except subprocess.TimeoutExpired:
        print(f"{YELLOW}⚠ Docker build timed out{RESET}")
        return False

def main():
    print(f"\n{'='*60}")
    print(" OpenEnv Compliance Validator - EcoRoute")
    print(f"{'='*60}\n")
    
    results = []
    
    # Run all checks
    results.append(("openenv.yaml", validate_openenv_yaml()))
    results.append(("environment.py", validate_environment_py()))
    results.append(("app.py", validate_app_py()))
    results.append(("Dockerfile", validate_dockerfile()))
    results.append(("inference.py log format", validate_inference_log_format()))
    results.append(("requirements.txt", validate_requirements()))
    results.append(("README.md", validate_readme()))
    
    # Optional Docker build test (comment out if slow)
    # results.append(("Docker build", run_docker_build_test()))
    
    print(f"\n{'='*60}")
    print(" Summary")
    print(f"{'='*60}")
    
    passed = sum(1 for _, status in results if status)
    total = len(results)
    
    for name, status in results:
        status_str = f"{GREEN}PASS{RESET}" if status else f"{RED}FAIL{RESET}"
        print(f"{status_str} - {name}")
    
    print(f"\nTotal: {passed}/{total} checks passed")
    
    if passed == total:
        print(f"\n{GREEN}✅ All checks passed! Your environment is ready for submission.{RESET}")
        sys.exit(0)
    else:
        print(f"\n{RED}❌ Some checks failed. Please fix the issues above before submitting.{RESET}")
        sys.exit(1)

if __name__ == "__main__":
    main()
