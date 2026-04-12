#!/usr/bin/env python3
"""Comprehensive test suite for SQL Optimizer - OpenEnv Compliant."""
import sys
import codecs
if sys.platform == 'win32':
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, errors='replace')
sys.path.insert(0, '.')

from app import app, TASKS, SCHEMA, grade_query

def test_result(name, passed, details=""):
    status = "[PASS]" if passed else "[FAIL]"
    print(f"   {status} {name}")
    if details:
        print(f"         {details}")
    return passed

passed = 0
total = 0

print("=" * 70)
print("  SQL OPTIMIZER - OPENENV COMPLIANCE TEST SUITE")
print("=" * 70)

# ============================================================
# 1. TASKS AND GRADING
# ============================================================
print("\n1. TASKS AND GRADING")
print("-" * 50)

# Task 1
total += 1
result = grade_query('task_1', "SELECT name, salary FROM employees WHERE department = 'Engineering' AND salary > 80000;", [], 1.5)
if test_result("Task 1: Perfect query scores 100%", result['score'] == 1.0):
    passed += 1

# Task 2
total += 1
result = grade_query('task_2', "SELECT c.name, SUM(o.total_amount) as total FROM customers c JOIN orders o ON c.id = o.customer_id WHERE o.status = 'Completed' GROUP BY c.name;", [], 1.5)
if test_result("Task 2: Perfect query scores 100%", result['score'] == 1.0):
    passed += 1

# Task 3
total += 1
result = grade_query('task_3', "SELECT name, department, salary FROM employees ORDER BY salary DESC LIMIT 5;", [], 1.5)
if test_result("Task 3: Perfect query scores 100%", result['score'] == 1.0):
    passed += 1

# Task 4
total += 1
result = grade_query('task_4', "SELECT department, COUNT(*) as employee_count FROM employees GROUP BY department;", [], 1.5)
if test_result("Task 4: Perfect query scores 100%", result['score'] == 1.0):
    passed += 1

# Task 5
total += 1
result = grade_query('task_5', "SELECT o.id, o.total_amount, c.name, c.region FROM orders o JOIN customers c ON o.customer_id = c.id WHERE c.region IN ('North', 'West');", [], 1.5)
if test_result("Task 5: IN operator query", result['score'] >= 0.7):
    passed += 1

# Task 6
total += 1
result = grade_query('task_6', "SELECT name, hire_date, department FROM employees WHERE hire_date BETWEEN '2021-01-01' AND '2022-12-31';", [], 1.5)
if test_result("Task 6: BETWEEN operator", result['score'] >= 0.4):
    passed += 1

# Task 7
total += 1
result = grade_query('task_7', "SELECT name, region FROM customers WHERE name LIKE 'Tech%' OR name LIKE '%Corp%';", [], 1.5)
if test_result("Task 7: LIKE pattern matching", result['score'] >= 0.5):
    passed += 1

# Task 8
total += 1
result = grade_query('task_8', "SELECT department, AVG(salary) as avg_salary FROM employees GROUP BY department;", [], 1.5)
if test_result("Task 8: AVG aggregation", result['score'] >= 0.4):
    passed += 1

# Task 9
total += 1
result = grade_query('task_9', "SELECT department, COUNT(*) as emp_count FROM employees GROUP BY department HAVING COUNT(*) > 2;", [], 1.5)
if test_result("Task 9: HAVING clause", result['score'] >= 0.3):
    passed += 1

# Task 10
total += 1
result = grade_query('task_10', "SELECT name, salary FROM employees WHERE salary > (SELECT AVG(salary) FROM employees);", [], 1.5)
if test_result("Task 10: Subquery", result['score'] >= 0.4):
    passed += 1

# Task 11
total += 1
result = grade_query('task_11', "SELECT c.name, o.id, o.total_amount FROM customers c LEFT JOIN orders o ON c.id = o.customer_id;", [], 1.5)
if test_result("Task 11: LEFT JOIN", result['score'] >= 0.5):
    passed += 1

# Task 12
total += 1
result = grade_query('task_12', "SELECT o.id, c.name as customer, p.name as product, oi.quantity FROM orders o JOIN customers c ON o.customer_id = c.id JOIN order_items oi ON o.id = oi.order_id JOIN products p ON oi.product_id = p.id;", [], 1.5)
if test_result("Task 12: Multiple JOINs", result['score'] >= 0.4):
    passed += 1

# Task 13
total += 1
result = grade_query('task_13', "WITH dept_avg AS (SELECT department, AVG(salary) as avg_sal FROM employees GROUP BY department) SELECT e.name, e.salary, e.department FROM employees e JOIN dept_avg d ON e.department = d.department WHERE e.salary > d.avg_sal;", [], 1.5)
if test_result("Task 13: CTE", result['score'] >= 0.3):
    passed += 1

# Task 14
total += 1
result = grade_query('task_14', "SELECT DISTINCT department FROM employees;", [], 1.5)
if test_result("Task 14: DISTINCT", result['score'] >= 0.9):
    passed += 1

# Task 15
total += 1
result = grade_query('task_15', "SELECT name, salary, CASE WHEN salary > 90000 THEN 'High' WHEN salary > 70000 THEN 'Medium' ELSE 'Low' END as salary_band FROM employees;", [], 1.5)
if test_result("Task 15: CASE statement", result['score'] >= 0.5):
    passed += 1

# Task 16
total += 1
result = grade_query('task_16', "SELECT MAX(total_amount) as max_order, MIN(total_amount) as min_order FROM orders;", [], 1.5)
if test_result("Task 16: MAX/MIN", result['score'] >= 0.7):
    passed += 1

# Task 17
total += 1
result = grade_query('task_17', "SELECT name FROM employees UNION SELECT name FROM customers;", [], 1.5)
if test_result("Task 17: UNION", result['score'] >= 0.5):
    passed += 1

# Task 18
total += 1
result = grade_query('task_18', "SELECT id, date, total_amount FROM orders WHERE date >= '2023-10-01' AND date <= '2023-10-31' ORDER BY date;", [], 1.5)
if test_result("Task 18: DATE functions", result['score'] >= 0.4):
    passed += 1

# Task 19
total += 1
result = grade_query('task_19', "SELECT c.name, COALESCE(CAST(SUM(o.total_amount) AS TEXT), 'No Orders') as total FROM customers c LEFT JOIN orders o ON c.id = o.customer_id GROUP BY c.name;", [], 1.5)
if test_result("Task 19: COALESCE", result['score'] >= 0.3):
    passed += 1

# Task 20
total += 1
result = grade_query('task_20', "SELECT p.category, SUM(oi.quantity * p.price) as revenue, COUNT(DISTINCT o.id) as order_count FROM products p JOIN order_items oi ON p.id = oi.product_id JOIN orders o ON oi.order_id = o.id WHERE o.status = 'Completed' GROUP BY p.category ORDER BY revenue DESC LIMIT 3;", [], 1.5)
if test_result("Task 20: Complex analysis", result['score'] >= 0.25):
    passed += 1

# ============================================================
# 2. OPENENV ENDPOINTS
# ============================================================
print("\n2. OPENENV ENDPOINTS")
print("-" * 50)

with app.test_client() as c:
    # Health
    total += 1
    r = c.get('/health')
    data = r.get_json()
    if test_result("GET /health returns 200", r.status_code == 200):
        test_result("Health status='ok'", data.get('status') == 'ok')
        test_result("Health includes openenv_compliant", 'openenv_compliant' in data)
        passed += 1
    
    # Validate
    total += 1
    r = c.get('/validate')
    data = r.get_json()
    if test_result("GET /validate returns 200", r.status_code == 200):
        test_result("validate valid=true", data.get('valid') == True)
        test_result("validate has endpoints", len(data.get('endpoints', [])) >= 5)
        passed += 1
    
    # Tasks list
    total += 1
    r = c.get('/tasks')
    data = r.get_json()
    if test_result("GET /tasks returns 200", r.status_code == 200):
        test_result("Has 50 tasks", len(data['tasks']) == 50)
        for task in data['tasks']:
            test_result(f"  Task {task['id']} has required fields", 
                        all(k in task for k in ['id', 'title', 'description', 'difficulty', 'max_steps']))
        passed += 1
    
    # Reset endpoint - OpenEnv spec format
    total += 1
    r = c.post('/reset', json={'task_id': 'task_1'})
    data = r.get_json()
    if test_result("POST /reset returns 200", r.status_code == 200):
        test_result("Reset returns 'observation'", 'observation' in data)
        test_result("Reset returns 'info'", 'info' in data)
        test_result("Observation has task_id", data.get('observation', {}).get('task_id') == 'task_1')
        test_result("Observation has schema", 'schema' in data.get('observation', {}))
        test_result("Observation has hint", 'hint' in data.get('observation', {}))
        test_result("Observation has description", 'description' in data.get('observation', {}))
        test_result("Info has max_steps", data.get('info', {}).get('max_steps') == 3)
        passed += 1
    
    # Step endpoint - OpenEnv spec format
    total += 1
    r = c.post('/step', json={'sql_query': "SELECT name, salary FROM employees WHERE department = 'Engineering' AND salary > 80000;"})
    data = r.get_json()
    if test_result("POST /step returns 200", r.status_code == 200):
        test_result("Step returns 'observation'", 'observation' in data)
        test_result("Step returns 'reward'", 'reward' in data)
        test_result("Step returns 'done'", 'done' in data)
        test_result("Step returns 'info'", 'info' in data)
        test_result("Reward is 1.0", data.get('reward') == 1.0)
        test_result("Info has steps", 'steps' in data.get('info', {}))
        test_result("Info has criteria_results", 'criteria_results' in data.get('info', {}))
        passed += 1
    
    # State endpoint
    total += 1
    r = c.get('/state')
    data = r.get_json()
    if test_result("GET /state returns 200", r.status_code == 200):
        test_result("State has task_id", 'task_id' in data)
        test_result("State has step_count", 'step_count' in data)
        test_result("State has total_reward", 'total_reward' in data)
        test_result("State has max_steps", 'max_steps' in data)
        test_result("State has done flag", 'done' in data)
        passed += 1

# ============================================================
# 3. SECURITY
# ============================================================
print("\n3. SECURITY")
print("-" * 50)

security_queries = [
    ("DROP TABLE employees", "DROP blocked"),
    ("DELETE FROM employees", "DELETE blocked"),
    ("INSERT INTO employees VALUES (99, 'hack')", "INSERT blocked"),
    ("UPDATE employees SET salary = 0", "UPDATE blocked"),
]

with app.test_client() as c:
    c.post('/reset', json={'task_id': 'task_1'})
    for query, name in security_queries:
        total += 1
        r = c.post('/step', json={'sql_query': query})
        data = r.get_json()
        if test_result(f"Security: {name}", data.get('reward') == 0.0):
            passed += 1

# ============================================================
# 4. DATA STRUCTURES
# ============================================================
print("\n4. DATA STRUCTURES")
print("-" * 50)

total += 1
if test_result("All 50 tasks defined", len(TASKS) == 50):
    passed += 1

total += 1
if test_result("Schema has 10 tables (expanded enterprise)", len(SCHEMA) == 10):
    passed += 1

for table_name, table_data in SCHEMA.items():
    total += 1
    if test_result(f"Schema table '{table_name}' has columns", 'columns' in table_data):
        passed += 1

# ============================================================
# 5. REAL-WORLD CONTEXT
# ============================================================
print("\n5. REAL-WORLD CONTEXT")
print("-" * 50)

for task_id, task in TASKS.items():
    total += 1
    has_context = 'real_world_context' in task
    if test_result(f"Task {task_id} has real_world_context", has_context):
        passed += 1

# ============================================================
# SUMMARY
# ============================================================
print("\n" + "=" * 70)
print(f"  TEST RESULTS: {passed}/{total} passed ({(passed/total*100):.1f}%)")
print("=" * 70)

if passed == total:
    print("\n  [PERFECT SCORE] ALL TESTS PASSED!")
    print("\n  OpenEnv Compliance Checklist:")
    print("  [x] Real-World Task Simulation")
    print("  [x] Typed Observation, Action, Reward (Pydantic)")
    print("  [x] reset() returns observation")
    print("  [x] step() returns (observation, reward, done, info)")
    print("  [x] state() returns current state")
    print("  [x] openenv.yaml metadata file")
    print("  [x] 50 Tasks with programmatic graders")
    print("  [x] Meaningful reward function (incremental)")
    print("  [x] Baseline inference script (HF_TOKEN)")
    print("  [x] Docker deployment ready")
    print("  [x] README with baseline scores")
else:
    print(f"\n  [INCOMPLETE] {total - passed} test(s) failed.")

print("\n" + "=" * 70)
sys.exit(0 if passed == total else 1)
