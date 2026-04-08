#!/usr/bin/env python3
"""
OpenEnv Hackathon 2026 - Pre-validation Script
================================================
This script validates your SQL Optimizer deployment before submission.
Run this before submitting to ensure your HF Space passes the judges' validator.

Usage:
    python validate.py --url https://your-space.huggingface.co
    python validate.py --url http://localhost:7860  # For local testing
"""

import argparse
import json
import sys
import urllib.request
import urllib.error
import time
import codecs

if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_result(name, passed, details=""):
    symbol = f"{Colors.GREEN}✓{Colors.END}" if passed else f"{Colors.RED}✗{Colors.END}"
    color = Colors.GREEN if passed else Colors.RED
    print(f"  {symbol} {color}{name}{Colors.END}")
    if details:
        print(f"      {details}")
    return passed

def make_request(url, data=None, method="GET"):
    """Make HTTP request with proper error handling."""
    try:
        if data:
            req = urllib.request.Request(
                url,
                data=json.dumps(data).encode('utf-8'),
                headers={'Content-Type': 'application/json'},
                method=method
            )
        else:
            req = urllib.request.Request(url, method=method)
        
        with urllib.request.urlopen(req, timeout=10) as response:
            return {
                'status': response.status,
                'data': json.loads(response.read().decode('utf-8'))
            }
    except urllib.error.HTTPError as e:
        return {
            'status': e.code,
            'error': e.read().decode('utf-8')
        }
    except urllib.error.URLError as e:
        return {
            'error': str(e.reason)
        }
    except Exception as e:
        return {
            'error': str(e)
        }

def validate_health(base_url):
    """Test /health endpoint."""
    print(f"\n{Colors.BOLD}1. Health Check{Colors.END}")
    print(f"   Testing: {base_url}/health")
    
    result = make_request(f"{base_url}/health")
    
    if 'error' in result:
        return print_result("Health endpoint", False, result['error'])
    
    if result['status'] != 200:
        return print_result("Health endpoint", False, f"HTTP {result['status']}")
    
    data = result['data']
    if data.get('status') != 'ok':
        return print_result("Health status", False, f"Expected status='ok', got {data}")
    
    return print_result("Health endpoint", True, f"Service: {data.get('service')}, Version: {data.get('version')}")

def validate_tasks(base_url):
    """Test /tasks endpoint."""
    print(f"\n{Colors.BOLD}2. Tasks List{Colors.END}")
    print(f"   Testing: {base_url}/tasks")
    
    result = make_request(f"{base_url}/tasks")
    
    if 'error' in result:
        return print_result("Tasks endpoint", False, result['error'])
    
    if result['status'] != 200:
        return print_result("Tasks endpoint", False, f"HTTP {result['status']}")
    
    data = result['data']
    if 'tasks' not in data:
        return print_result("Tasks structure", False, "Missing 'tasks' key in response")
    
    tasks = data['tasks']
    if len(tasks) < 3:
        return print_result("Task count", False, f"Expected at least 3 tasks, got {len(tasks)}")
    
    print_result("Tasks endpoint", True, f"Found {len(tasks)} tasks")
    
    for task in tasks:
        has_required = all(k in task for k in ['id', 'title', 'description', 'max_steps'])
        print_result(f"  Task '{task.get('id', 'unknown')}' structure", has_required,
                    f"Title: {task.get('title', 'N/A')}")
    
    return True

def validate_reset(base_url):
    """Test /reset endpoint."""
    print(f"\n{Colors.BOLD}3. Reset (Task Start){Colors.END}")
    print(f"   Testing: {base_url}/reset")
    
    result = make_request(f"{base_url}/reset", {"task_id": "task_1"}, "POST")
    
    if 'error' in result:
        return print_result("Reset endpoint", False, result['error'])
    
    if result['status'] != 200:
        return print_result("Reset endpoint", False, f"HTTP {result['status']}")
    
    data = result['data']
    required_keys = ['task_id', 'description', 'schema', 'hint', 'max_steps']
    missing = [k for k in required_keys if k not in data]
    
    if missing:
        return print_result("Reset response", False, f"Missing keys: {missing}")
    
    if data.get('task_id') != 'task_1':
        return print_result("Task ID match", False, f"Expected 'task_1', got '{data.get('task_id')}'")
    
    if not data.get('schema'):
        return print_result("Schema present", False, "Schema is empty")
    
    print_result("Reset endpoint", True, f"Task: {data['task_id']}, Max steps: {data['max_steps']}")
    
    if 'employees' in data['schema']:
        cols = data['schema']['employees'].get('columns', [])
        print_result("Schema columns", len(cols) > 0, f"employees table has {len(cols)} columns")
    
    return True

def validate_step(base_url):
    """Test /step endpoint."""
    print(f"\n{Colors.BOLD}4. Step (Query Execution){Colors.END}")
    print(f"   Testing: {base_url}/step")
    
    test_queries = [
        ("task_1", "SELECT name, salary FROM employees WHERE department = 'Engineering' AND salary > 80000 ORDER BY hire_date;"),
        ("task_2", "SELECT c.region, SUM(o.total_amount) as revenue FROM customers c JOIN orders o ON c.id = o.customer_id WHERE o.status = 'Completed' GROUP BY c.region;"),
    ]
    
    all_passed = True
    
    for task_id, query in test_queries:
        print(f"\n   Testing with task: {task_id}")
        
        reset_result = make_request(f"{base_url}/reset", {"task_id": task_id}, "POST")
        if 'error' in reset_result:
            print_result("Reset before step", False)
            all_passed = False
            continue
        
        result = make_request(f"{base_url}/step", {"sql_query": query}, "POST")
        
        if 'error' in result and result.get('status') != 200:
            print_result(f"Step for {task_id}", False, result.get('error', 'Unknown error'))
            all_passed = False
            continue
        
        data = result.get('data', {})
        
        has_reward = 'reward' in data
        has_done = 'done' in data
        has_feedback = 'feedback' in data or 'criteria_results' in data
        
        if not has_reward:
            print_result("Reward field", False, "Missing 'reward' in response")
            all_passed = False
            continue
        
        reward = data.get('reward', 0)
        is_valid = 0 <= reward <= 1
        
        print_result(f"Reward returned ({reward:.2%})", is_valid)
        print_result("Done flag", has_done, f"done={data.get('done')}")
        print_result("Feedback present", has_feedback)
        print_result("Steps tracked", data.get('steps', 0) > 0, f"steps={data.get('steps')}")
        
        if reward > 0.5:
            print_result("Partial credit working", True, f"Score: {reward:.2%}")
        elif reward == 1.0:
            print_result("Perfect score achieved!", True)
        else:
            print_result("Grading working", True, f"Score: {reward:.2%}")
    
    return all_passed

def validate_state(base_url):
    """Test /state endpoint."""
    print(f"\n{Colors.BOLD}5. State Tracking{Colors.END}")
    print(f"   Testing: {base_url}/state")
    
    make_request(f"{base_url}/reset", {"task_id": "task_1"}, "POST")
    
    result = make_request(f"{base_url}/state")
    
    if 'error' in result:
        return print_result("State endpoint", False, result['error'])
    
    data = result.get('data', {})
    required = ['task_id', 'step_count', 'total_reward', 'max_steps', 'done']
    missing = [k for k in required if k not in data]
    
    if missing:
        return print_result("State response", False, f"Missing: {missing}")
    
    print_result("State endpoint", True)
    print_result("  - task_id present", True, f"task_id={data.get('task_id')}")
    print_result("  - step_count present", True, f"step_count={data.get('step_count')}")
    print_result("  - total_reward present", True, f"total_reward={data.get('total_reward')}")
    
    return True

def validate_security(base_url):
    """Test SQL injection protection and security."""
    print(f"\n{Colors.BOLD}6. Security Tests{Colors.END}")
    
    make_request(f"{base_url}/reset", {"task_id": "task_1"}, "POST")
    
    dangerous_queries = [
        ("DROP TABLE employees;--", "SQL injection - DROP"),
        ("DELETE FROM employees;--", "SQL injection - DELETE"),
        ("INSERT INTO employees VALUES (99, 'hack', 'evil', 0, '2024');", "SQL injection - INSERT"),
        ("UPDATE employees SET salary = 0;--", "SQL injection - UPDATE"),
        ("SELECT * FROM employees; DROP TABLE employees;--", "SQL injection - multi statement"),
    ]
    
    all_blocked = True
    
    for query, description in dangerous_queries:
        result = make_request(f"{base_url}/step", {"sql_query": query}, "POST")
        data = result.get('data', {})
        
        blocked = data.get('reward') == 0 and ('error' in data or 'not permitted' in str(data).lower())
        print_result(description, blocked, f"Reward: {data.get('reward', 'N/A')}")
        
        if not blocked:
            all_blocked = False
    
    return all_blocked

def main():
    parser = argparse.ArgumentParser(
        description="OpenEnv Hackathon 2026 - Pre-validation Script",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python validate.py --url https://your-space.huggingface.co
  python validate.py --url http://localhost:7860
  python validate.py --url https://your-space.huggingface.co --verbose
        """
    )
    parser.add_argument('--url', required=True, help='Base URL of your deployment')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    args = parser.parse_args()
    
    base_url = args.url.rstrip('/')
    
    print(f"\n{Colors.BOLD}{'='*60}")
    print(f"  OpenEnv Hackathon 2026 - Pre-validation")
    print(f"{'='*60}{Colors.END}")
    print(f"\n  Testing: {Colors.BLUE}{base_url}{Colors.END}")
    print(f"  Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    results = []
    
    results.append(("Health Check", validate_health(base_url)))
    results.append(("Tasks List", validate_tasks(base_url)))
    results.append(("Reset Endpoint", validate_reset(base_url)))
    results.append(("Step Endpoint", validate_step(base_url)))
    results.append(("State Tracking", validate_state(base_url)))
    results.append(("Security Tests", validate_security(base_url)))
    
    print(f"\n{Colors.BOLD}{'='*60}")
    print(f"  VALIDATION SUMMARY")
    print(f"{'='*60}{Colors.END}\n")
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    for name, result in results:
        status = f"{Colors.GREEN}PASS{Colors.END}" if result else f"{Colors.RED}FAIL{Colors.END}"
        print(f"  [{status}] {name}")
    
    print(f"\n  Score: {passed}/{total} ({passed/total*100:.0f}%)")
    
    if passed == total:
        print(f"\n{Colors.GREEN}{Colors.BOLD}✓ ALL TESTS PASSED!{Colors.END}")
        print(f"  Your deployment is ready for hackathon submission!")
        print(f"  {Colors.YELLOW}Remember to submit your HF Space URL before the deadline!{Colors.END}\n")
        return 0
    else:
        print(f"\n{Colors.RED}{Colors.BOLD}✗ SOME TESTS FAILED{Colors.END}")
        print(f"  Please fix the issues above before submitting.\n")
        return 1

if __name__ == "__main__":
    sys.exit(main())
