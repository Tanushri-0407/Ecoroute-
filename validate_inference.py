#!/usr/bin/env python3
"""
Inference Validation Script for EcoRoute
Checks that inference.py runs correctly and produces proper log format.
"""

import subprocess
import sys
import re
import os

# ANSI colors for output
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
RESET = "\033[0m"

def run_inference():
    """Run inference.py and capture output"""
    try:
        # Ensure API keys are set (or use mock for validation)
        if not os.getenv("HF_TOKEN") and not os.getenv("API_KEY"):
            print(f"{YELLOW}Warning: No API_KEY or HF_TOKEN set. Using dummy key for validation.{RESET}")
            os.environ["API_KEY"] = "dummy_for_validation"
        
        result = subprocess.run(
            [sys.executable, "inference.py"],
            capture_output=True,
            text=True,
            timeout=120  # 2 minutes max
        )
        return result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired:
        return "", "Inference timed out after 120 seconds", -1
    except Exception as e:
        return "", str(e), -1

def validate_log_format(output):
    """Validate the structured log format"""
    lines = output.strip().split('\n')
    
    # Patterns
    start_pattern = r'\[START\] task=(easy|medium|hard) env=ecoroute model=.+'
    step_pattern = r'\[STEP\] step=\d+ action=\w+ reward=-?\d+\.\d+ done=(true|false) error=.+'
    end_pattern = r'\[END\] success=(true|false) steps=\d+ score=0\.\d{3} rewards=.+'
    
    tasks_found = []
    steps_per_task = {}
    current_task = None
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # Check START
        match = re.match(start_pattern, line)
        if match:
            current_task = match.group(1)
            tasks_found.append(current_task)
            steps_per_task[current_task] = 0
            print(f"{GREEN}✓ Found START for task: {current_task}{RESET}")
            continue
        
        # Check STEP
        if re.match(step_pattern, line):
            if current_task:
                steps_per_task[current_task] += 1
            print(f"{GREEN}✓ Valid STEP log{RESET}")
            continue
        
        # Check END
        match = re.match(end_pattern, line)
        if match:
            success = match.group(1)
            steps = match.group(2)
            score = match.group(3)
            print(f"{GREEN}✓ END: success={success}, steps={steps}, score={score}{RESET}")
            continue
        
        # If line doesn't match any pattern but isn't empty, it might be debug output
        if not re.match(r'^\[(START|STEP|END)\]', line):
            print(f"{YELLOW}  (debug output) {line[:80]}{RESET}")
    
    return tasks_found, steps_per_task

def validate_scores(output):
    """Extract and validate scores are between 0 and 1"""
    score_pattern = r'score=([0-9]+\.[0-9]+)'
    scores = re.findall(score_pattern, output)
    valid = True
    for score in scores:
        s = float(score)
        if 0 <= s <= 1:
            print(f"{GREEN}✓ Score {s} is in valid range [0,1]{RESET}")
        else:
            print(f"{RED}✗ Score {s} is outside [0,1] range{RESET}")
            valid = False
    return valid

def main():
    print(f"\n{'='*60}")
    print(" EcoRoute Inference Validation")
    print(f"{'='*60}\n")
    
    # Check if inference.py exists
    if not os.path.exists("inference.py"):
        print(f"{RED}✗ inference.py not found in current directory{RESET}")
        sys.exit(1)
    
    print("Running inference.py... (this may take a few minutes)\n")
    stdout, stderr, returncode = run_inference()
    
    if returncode != 0:
        print(f"{RED}✗ inference.py exited with error code {returncode}{RESET}")
        if stderr:
            print(f"{RED}Error output:{RESET}\n{stderr}")
        sys.exit(1)
    
    print(f"{GREEN}✓ inference.py completed successfully{RESET}\n")
    
    # Validate log format
    print("Validating log format...")
    tasks_found, steps_per_task = validate_log_format(stdout)
    
    # Check that all three tasks ran
    expected_tasks = ["easy", "medium", "hard"]
    missing = [t for t in expected_tasks if t not in tasks_found]
    if missing:
        print(f"{RED}✗ Missing tasks: {missing}{RESET}")
    else:
        print(f"{GREEN}✓ All three tasks (easy, medium, hard) executed{RESET}")
    
    # Check that each task had at least one step
    for task, steps in steps_per_task.items():
        if steps == 0:
            print(f"{RED}✗ Task {task} had zero STEP logs{RESET}")
        else:
            print(f"{GREEN}✓ Task {task} had {steps} steps{RESET}")
    
    # Validate scores
    print("\nValidating scores...")
    scores_valid = validate_scores(stdout)
    
    # Final summary
    print(f"\n{'='*60}")
    if missing or not scores_valid or returncode != 0:
        print(f"{RED}❌ INFERENCE VALIDATION FAILED{RESET}")
        print("Please fix the issues above before submitting.")
        sys.exit(1)
    else:
        print(f"{GREEN}✅ INFERENCE VALIDATION PASSED{RESET}")
        print("Your inference script produces the correct format and runs successfully.")
        sys.exit(0)

if __name__ == "__main__":
    main()