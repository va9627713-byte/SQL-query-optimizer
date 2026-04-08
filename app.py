"""
SQL Query Optimizer - OpenEnv Hackathon 2026
============================================
OpenEnv Spec Compliant Implementation with Pydantic models.
Real-world SQL optimization tasks for AI agents.
"""

from flask import Flask, render_template, request, jsonify
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Dict, Optional, Any
from enum import Enum
import sqlite3
import time
import threading
import os
import json
import logging

app = Flask(__name__)
LOCK = threading.Lock()

# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler("agent_interactions.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

MAX_ERRORS_ALLOWED = 3 # Maximum SQL execution errors allowed per task before automatic failure

@app.route('/favicon.ico')
def favicon():
    # Return no content for favicon requests when no icon file is present.
    return '', 204

# ============================================================================
# PYDANTIC MODELS - OpenEnv Specification
# ============================================================================

class Observation(BaseModel):
    """Typed observation returned after each step."""
    task_id: str = ""
    description: str = ""
    db_schema: Dict[str, Any] = Field(default_factory=dict, alias="schema")
    hint: Optional[str] = None
    columns: List[str] = []
    rows: List[Dict[str, Any]] = []
    row_count: int = 0
    elapsed_ms: float = 0.0
    feedback: str = ""
    
    model_config = ConfigDict(populate_by_name=True)

class Action(BaseModel):
    """Typed action submitted by the agent."""
    sql_query: str = Field(..., description="SQL SELECT query to execute")

class Reward(BaseModel):
    """Typed reward object with detailed feedback."""
    score: float = Field(..., ge=0.0, le=1.0)
    criteria: List[Dict[str, Any]] = []
    feedback: str = ""
    incremental: bool = True

class State(BaseModel):
    """Current state of the environment."""
    task_id: Optional[str] = None
    step_count: int = 0
    total_reward: float = 0.0
    max_steps: int = 5
    done: bool = False
    last_query: str = ""

class TaskInfo(BaseModel):
    """Task metadata."""
    id: str
    title: str
    description: str
    difficulty: str
    max_steps: int
    criteria: List[Dict[str, Any]]

# ============================================================================
# SESSION MANAGEMENT
# ============================================================================

class Session:
    def __init__(self):
        self.task_id: Optional[str] = None
        self.step_count: int = 0
        self.total_reward: float = 0.0
        self.max_steps: int = 5
        self.done: bool = False
        self.db_conn = None
        self.last_query: str = ""
        self.last_result = None
        self.last_score: float = 0.0
        self.hint_level: int = 0
        self.error_count: int = 0 # New: Track SQL execution errors

session = Session()

def create_db():
    """Create fresh in-memory database with comprehensive business data."""
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE employees (
            id INTEGER PRIMARY KEY, 
            name TEXT, 
            department TEXT, 
            salary REAL, 
            hire_date TEXT
        );
        CREATE TABLE customers (
            id INTEGER PRIMARY KEY, 
            name TEXT, 
            region TEXT, 
            signup_date TEXT
        );
        CREATE TABLE orders (
            id INTEGER PRIMARY KEY, 
            customer_id INTEGER, 
            total_amount REAL, 
            status TEXT, 
            date TEXT,
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        );
        CREATE TABLE products (
            id INTEGER PRIMARY KEY, 
            name TEXT, 
            category TEXT, 
            price REAL, 
            stock INTEGER
        );
        CREATE TABLE order_items (
            id INTEGER PRIMARY KEY, 
            order_id INTEGER, 
            product_id INTEGER, 
            quantity INTEGER,
            FOREIGN KEY (order_id) REFERENCES orders(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        );
        CREATE TABLE departments (
            id INTEGER PRIMARY KEY,
            name TEXT,
            budget REAL,
            location TEXT
        );
        
        INSERT INTO employees VALUES
            (1, 'Alice Vane', 'Engineering', 95000, '2022-01-15'),
            (2, 'Bob Smith', 'Marketing', 75000, '2021-06-20'),
            (3, 'Charlie Day', 'Engineering', 110000, '2020-03-10'),
            (4, 'Diana Prince', 'Engineering', 82000, '2022-05-01'),
            (5, 'Eve Online', 'Sales', 60000, '2023-01-10'),
            (6, 'Frank Castle', 'Engineering', 78000, '2021-09-12'),
            (7, 'Grace Lee', 'Marketing', 68000, '2022-02-28'),
            (8, 'Henry Ford', 'Sales', 72000, '2020-11-05'),
            (9, 'Iris West', 'HR', 65000, '2021-04-15'),
            (10, 'Jack Ryan', 'Finance', 85000, '2020-08-20'),
            (11, 'Kate Perry', 'Engineering', 92000, '2021-11-01'),
            (12, 'Leo Messi', 'Sales', 55000, '2022-03-10'),
            (13, 'Maria Garcia', 'Marketing', 70000, '2021-07-22'),
            (14, 'Nathan Drake', 'IT', 88000, '2020-12-05'),
            (15, 'Olivia Pope', 'HR', 72000, '2022-01-18');

        INSERT INTO customers VALUES
            (1, 'TechCorp', 'North', '2023-01-01'),
            (2, 'CyberDyne', 'West', '2023-02-15'),
            (3, 'OmniConsumer', 'North', '2023-03-20'),
            (4, 'GlobalTech', 'East', '2023-04-10'),
            (5, 'DataSystems', 'South', '2023-05-05'),
            (6, 'MegaCorp', 'North', '2023-01-15'),
            (7, 'NanoTech', 'West', '2023-06-20'),
            (8, 'PicoSoft', 'East', '2023-02-28'),
            (9, 'GigaByte', 'South', '2023-03-15'),
            (10, 'TeraSoft', 'North', '2023-04-25');

        INSERT INTO orders VALUES
            (1, 1, 1500.00, 'Completed', '2023-10-01'),
            (2, 2, 850.00, 'Pending', '2023-10-05'),
            (3, 3, 2200.00, 'Completed', '2023-10-10'),
            (4, 1, 300.00, 'Completed', '2023-10-12'),
            (5, 4, 1800.00, 'Completed', '2023-10-15'),
            (6, 5, 950.00, 'Pending', '2023-10-18'),
            (7, 2, 2100.00, 'Completed', '2023-10-20'),
            (8, 3, 750.00, 'Cancelled', '2023-10-22'),
            (9, 6, 3200.00, 'Completed', '2023-10-25'),
            (10, 7, 450.00, 'Pending', '2023-10-28'),
            (11, 8, 1800.00, 'Completed', '2023-11-01'),
            (12, 9, 900.00, 'Completed', '2023-11-05'),
            (13, 10, 1500.00, 'Pending', '2023-11-08'),
            (14, 1, 2500.00, 'Completed', '2023-11-10'),
            (15, 2, 1200.00, 'Completed', '2023-11-12');

        INSERT INTO products VALUES
            (1, 'Neural Processor', 'Hardware', 450.00, 50),
            (2, 'Quantum Link', 'Networking', 1200.00, 10),
            (3, 'Logic Core', 'Hardware', 300.00, 100),
            (4, 'Data Stream', 'Software', 150.00, 200),
            (5, 'Cloud Node', 'Infrastructure', 800.00, 25),
            (6, 'AI Chip', 'Hardware', 2000.00, 15),
            (7, 'Security Suite', 'Software', 500.00, 75),
            (8, 'Network Hub', 'Networking', 350.00, 40),
            (9, 'Server Blade', 'Infrastructure', 1500.00, 20),
            (10, 'Dev Tools', 'Software', 250.00, 150);

        INSERT INTO order_items VALUES
            (1, 1, 1, 2), (2, 1, 3, 2),
            (3, 3, 2, 1), (4, 4, 3, 1),
            (5, 5, 1, 3), (6, 5, 4, 2),
            (7, 7, 2, 1), (8, 7, 5, 2),
            (9, 3, 3, 4), (10, 1, 4, 1),
            (11, 9, 6, 2), (12, 9, 7, 3),
            (13, 11, 8, 2), (14, 11, 9, 1),
            (15, 12, 10, 4), (16, 14, 1, 1),
            (17, 14, 2, 2), (18, 15, 3, 3),
            (19, 2, 5, 1), (20, 10, 7, 2);

        INSERT INTO departments VALUES
            (1, 'Engineering', 500000, 'Building A'),
            (2, 'Marketing', 200000, 'Building B'),
            (3, 'Sales', 300000, 'Building C'),
            (4, 'HR', 150000, 'Building A'),
            (5, 'Finance', 180000, 'Building B'),
            (6, 'IT', 250000, 'Building C');
    """)
    return conn

# ============================================================================
# TASKS - Real-World SQL Optimization Scenarios
# ============================================================================

TASKS = {
    "task_1": {
        "id": "task_1",
        "title": "Basic SELECT with WHERE",
        "description": "Find all employees in the Engineering department with salary over 80000.",
        "difficulty": "Easy",
        "max_steps": 3,
        "category": "filtering",
        "real_world_context": "HR filtering for bonus eligibility",
        "hint": "Use WHERE clause with department and salary conditions",
        "criteria": [
            {"label": "Filter Engineering", "points": 0.4},
            {"label": "Salary > 80000", "points": 0.6}
        ],
        "answer": "SELECT name, salary FROM employees WHERE department = 'Engineering' AND salary > 80000;"
    },
    "task_2": {
        "id": "task_2",
        "title": "Simple JOIN",
        "description": "Show customer names with their order totals for completed orders.",
        "difficulty": "Easy",
        "max_steps": 3,
        "category": "joins",
        "real_world_context": "Basic sales reporting",
        "hint": "JOIN customers and orders tables, filter by status",
        "criteria": [
            {"label": "JOIN customers/orders", "points": 0.4},
            {"label": "Filter Completed", "points": 0.3},
            {"label": "SUM total", "points": 0.3}
        ],
        "answer": "SELECT c.name, SUM(o.total_amount) as total FROM customers c JOIN orders o ON c.id = o.customer_id WHERE o.status = 'Completed' GROUP BY c.name;"
    },
    "task_3": {
        "id": "task_3",
        "title": "ORDER BY and LIMIT",
        "description": "Find the top 5 highest paid employees.",
        "difficulty": "Easy",
        "max_steps": 3,
        "category": "sorting",
        "real_world_context": "Salary benchmarking",
        "hint": "Use ORDER BY with DESC and LIMIT 5",
        "criteria": [
            {"label": "ORDER BY salary DESC", "points": 0.5},
            {"label": "LIMIT 5", "points": 0.5}
        ],
        "answer": "SELECT name, department, salary FROM employees ORDER BY salary DESC LIMIT 5;"
    },
    "task_4": {
        "id": "task_4",
        "title": "COUNT and GROUP BY",
        "description": "Count employees in each department.",
        "difficulty": "Easy",
        "max_steps": 3,
        "category": "aggregation",
        "real_world_context": "Headcount reporting",
        "hint": "Use COUNT(*) and GROUP BY department",
        "criteria": [
            {"label": "COUNT(*)", "points": 0.4},
            {"label": "GROUP BY department", "points": 0.6}
        ],
        "answer": "SELECT department, COUNT(*) as employee_count FROM employees GROUP BY department;"
    },
    "task_5": {
        "id": "task_5",
        "title": "IN Operator",
        "description": "Find orders from customers in North or West regions.",
        "difficulty": "Medium",
        "max_steps": 4,
        "category": "filtering",
        "real_world_context": "Regional sales analysis",
        "hint": "Use IN operator with ('North', 'West')",
        "criteria": [
            {"label": "JOIN", "points": 0.3},
            {"label": "IN operator", "points": 0.4},
            {"label": "Correct regions", "points": 0.3}
        ],
        "answer": "SELECT o.id, o.total_amount, c.name, c.region FROM orders o JOIN customers c ON o.customer_id = c.id WHERE c.region IN ('North', 'West');"
    },
    "task_6": {
        "id": "task_6",
        "title": "BETWEEN Operator",
        "description": "Find employees hired between 2021 and 2022.",
        "difficulty": "Medium",
        "max_steps": 4,
        "category": "filtering",
        "real_world_context": "Tenure analysis",
        "hint": "Use BETWEEN with date range",
        "criteria": [
            {"label": "BETWEEN keyword", "points": 0.4},
            {"label": "Correct years", "points": 0.6}
        ],
        "answer": "SELECT name, hire_date, department FROM employees WHERE hire_date BETWEEN '2021-01-01' AND '2022-12-31';"
    },
    "task_7": {
        "id": "task_7",
        "title": "LIKE Pattern Matching",
        "description": "Find customers whose names start with 'Tech' or contain 'Corp'.",
        "difficulty": "Medium",
        "max_steps": 4,
        "category": "filtering",
        "real_world_context": "Customer search",
        "hint": "Use LIKE with 'Tech%' and '%Corp%' patterns",
        "criteria": [
            {"label": "LIKE operator", "points": 0.5},
            {"label": "Pattern match", "points": 0.5}
        ],
        "answer": "SELECT name, region FROM customers WHERE name LIKE 'Tech%' OR name LIKE '%Corp%';"
    },
    "task_8": {
        "id": "task_8",
        "title": "AVG Aggregation",
        "description": "Calculate average salary by department.",
        "difficulty": "Medium",
        "max_steps": 4,
        "category": "aggregation",
        "real_world_context": "Compensation analysis",
        "hint": "Use AVG() function with GROUP BY",
        "criteria": [
            {"label": "AVG(salary)", "points": 0.4},
            {"label": "GROUP BY", "points": 0.4},
            {"label": "Department", "points": 0.2}
        ],
        "answer": "SELECT department, AVG(salary) as avg_salary FROM employees GROUP BY department;"
    },
    "task_9": {
        "id": "task_9",
        "title": "HAVING Clause",
        "description": "Find departments with more than 2 employees.",
        "difficulty": "Medium",
        "max_steps": 5,
        "category": "filtering",
        "real_world_context": "Team size analysis",
        "hint": "Use HAVING with COUNT(*) > 2",
        "criteria": [
            {"label": "GROUP BY", "points": 0.3},
            {"label": "COUNT(*)", "points": 0.3},
            {"label": "HAVING clause", "points": 0.4}
        ],
        "answer": "SELECT department, COUNT(*) as emp_count FROM employees GROUP BY department HAVING COUNT(*) > 2;"
    },
    "task_10": {
        "id": "task_10",
        "title": "Subquery in WHERE",
        "description": "Find employees earning above average salary.",
        "difficulty": "Hard",
        "max_steps": 5,
        "category": "subquery",
        "real_world_context": "Outlier detection",
        "hint": "Use subquery with (SELECT AVG(salary) FROM employees)",
        "criteria": [
            {"label": "Subquery", "points": 0.4},
            {"label": "AVG comparison", "points": 0.3},
            {"label": "Correct logic", "points": 0.3}
        ],
        "answer": "SELECT name, salary FROM employees WHERE salary > (SELECT AVG(salary) FROM employees);"
    },
    "task_11": {
        "id": "task_11",
        "title": "LEFT JOIN",
        "description": "Show all customers and their orders, including customers with no orders.",
        "difficulty": "Hard",
        "max_steps": 5,
        "category": "joins",
        "real_world_context": "Customer activity report",
        "hint": "Use LEFT JOIN to include all customers",
        "criteria": [
            {"label": "LEFT JOIN", "points": 0.5},
            {"label": "Correct tables", "points": 0.5}
        ],
        "answer": "SELECT c.name, o.id, o.total_amount FROM customers c LEFT JOIN orders o ON c.id = o.customer_id;"
    },
    "task_12": {
        "id": "task_12",
        "title": "Multiple JOINs",
        "description": "Show order details with customer name and product names.",
        "difficulty": "Hard",
        "max_steps": 6,
        "category": "joins",
        "real_world_context": "Order fulfillment tracking",
        "hint": "Chain JOINs: orders -> customers -> order_items -> products",
        "criteria": [
            {"label": "Multiple JOINs", "points": 0.4},
            {"label": "Correct table chain", "points": 0.4},
            {"label": "Meaningful output", "points": 0.2}
        ],
        "answer": "SELECT o.id, c.name as customer, p.name as product, oi.quantity, p.price FROM orders o JOIN customers c ON o.customer_id = c.id JOIN order_items oi ON o.id = oi.order_id JOIN products p ON oi.product_id = p.id;"
    },
    "task_13": {
        "id": "task_13",
        "title": "CTE (Common Table Expression)",
        "description": "Use CTE to find employees whose salary is above their department average.",
        "difficulty": "Expert",
        "max_steps": 7,
        "category": "cte",
        "real_world_context": "Performance benchmarking",
        "hint": "Use WITH clause to create CTE for department averages",
        "criteria": [
            {"label": "CTE defined", "points": 0.3},
            {"label": "JOIN with CTE", "points": 0.3},
            {"label": "Comparison logic", "points": 0.4}
        ],
        "answer": "WITH dept_avg AS (SELECT department, AVG(salary) as avg_sal FROM employees GROUP BY department) SELECT e.name, e.salary, e.department, d.avg_sal FROM employees e JOIN dept_avg d ON e.department = d.department WHERE e.salary > d.avg_sal;"
    },
    "task_14": {
        "id": "task_14",
        "title": "DISTINCT",
        "description": "List all unique departments.",
        "difficulty": "Easy",
        "max_steps": 2,
        "category": "filtering",
        "real_world_context": "Data exploration",
        "hint": "Use DISTINCT keyword",
        "criteria": [
            {"label": "DISTINCT keyword", "points": 1.0}
        ],
        "answer": "SELECT DISTINCT department FROM employees;"
    },
    "task_15": {
        "id": "task_15",
        "title": "CASE Statement",
        "description": "Categorize employees as High, Medium, or Low earners based on salary.",
        "difficulty": "Expert",
        "max_steps": 6,
        "category": "conditional",
        "real_world_context": "Salary banding",
        "hint": "Use CASE WHEN THEN ELSE END pattern",
        "criteria": [
            {"label": "CASE statement", "points": 0.5},
            {"label": "WHEN clauses", "points": 0.3},
            {"label": "ELSE clause", "points": 0.2}
        ],
        "answer": "SELECT name, salary, CASE WHEN salary > 90000 THEN 'High' WHEN salary > 70000 THEN 'Medium' ELSE 'Low' END as salary_band FROM employees;"
    },
    "task_16": {
        "id": "task_16",
        "title": "MAX and MIN",
        "description": "Find the highest and lowest order amounts.",
        "difficulty": "Easy",
        "max_steps": 3,
        "category": "aggregation",
        "real_world_context": "Order range analysis",
        "hint": "Use MAX() and MIN() functions on total_amount",
        "criteria": [
            {"label": "MAX function", "points": 0.35},
            {"label": "MIN function", "points": 0.35},
            {"label": "Correct table", "points": 0.3}
        ],
        "answer": "SELECT MAX(total_amount) as max_order, MIN(total_amount) as min_order FROM orders;"
    },
    "task_17": {
        "id": "task_17",
        "title": "UNION",
        "description": "Combine names of employees and customers into one list.",
        "difficulty": "Medium",
        "max_steps": 4,
        "category": "set_operations",
        "real_world_context": "Contact list merging",
        "hint": "Use UNION to combine results from two SELECT statements",
        "criteria": [
            {"label": "UNION keyword", "points": 0.5},
            {"label": "Both tables", "points": 0.5}
        ],
        "answer": "SELECT name FROM employees UNION SELECT name FROM customers;"
    },
    "task_18": {
        "id": "task_18",
        "title": "DATE Functions",
        "description": "Find orders placed in the last 30 days of October 2023.",
        "difficulty": "Medium",
        "max_steps": 5,
        "category": "date_functions",
        "real_world_context": "Recent sales analysis",
        "hint": "Filter by date range within October 2023",
        "criteria": [
            {"label": "Date filtering", "points": 0.6},
            {"label": "October 2023", "points": 0.4}
        ],
        "answer": "SELECT id, date, total_amount FROM orders WHERE date >= '2023-10-01' AND date <= '2023-10-31' ORDER BY date;"
    },
    "task_19": {
        "id": "task_19",
        "title": "COALESCE",
        "description": "Show all customers with their orders, using 'No Orders' for customers without orders.",
        "difficulty": "Hard",
        "max_steps": 6,
        "category": "functions",
        "real_world_context": "Customer order reporting",
        "hint": "Use COALESCE to handle NULL values",
        "criteria": [
            {"label": "LEFT JOIN", "points": 0.3},
            {"label": "COALESCE", "points": 0.4},
            {"label": "Correct fallback", "points": 0.3}
        ],
        "answer": "SELECT c.name, COALESCE(CAST(SUM(o.total_amount) AS TEXT), 'No Orders') as total FROM customers c LEFT JOIN orders o ON c.id = o.customer_id GROUP BY c.name;"
    },
    "task_20": {
        "id": "task_20",
        "title": "Complex Multi-Step Analysis",
        "description": "Find the top 3 product categories by revenue, including order count.",
        "difficulty": "Expert",
        "max_steps": 8,
        "category": "complex",
        "real_world_context": "Product performance analysis",
        "hint": "Join products, order_items, orders and aggregate by category",
        "criteria": [
            {"label": "Multiple JOINs", "points": 0.25},
            {"label": "GROUP BY category", "points": 0.25},
            {"label": "SUM revenue", "points": 0.25},
            {"label": "ORDER BY + LIMIT", "points": 0.25}
        ],
        "answer": "SELECT p.category, SUM(oi.quantity * p.price) as revenue, COUNT(DISTINCT o.id) as order_count FROM products p JOIN order_items oi ON p.id = oi.product_id JOIN orders o ON oi.order_id = o.id WHERE o.status = 'Completed' GROUP BY p.category ORDER BY revenue DESC LIMIT 3;"
    },
    "task_21": {
        "id": "task_21",
        "title": "EXISTS Operator",
        "description": "Find customers who have placed at least one order.",
        "difficulty": "Medium",
        "max_steps": 4,
        "category": "subquery",
        "complexity": "level_2",
        "real_world_context": "Active customer identification",
        "hint": "Use EXISTS with a subquery",
        "criteria": [
            {"label": "EXISTS keyword", "points": 0.5},
            {"label": "Subquery", "points": 0.3},
            {"label": "Correct logic", "points": 0.2}
        ],
        "answer": "SELECT name FROM customers c WHERE EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id);"
    },
    "task_22": {
        "id": "task_22",
        "title": "NOT IN Operator",
        "description": "Find products that have never been ordered.",
        "difficulty": "Medium",
        "max_steps": 4,
        "category": "filtering",
        "complexity": "level_2",
        "real_world_context": "Inventory gap analysis",
        "hint": "Use NOT IN with subquery",
        "criteria": [
            {"label": "NOT IN", "points": 0.5},
            {"label": "Subquery", "points": 0.3},
            {"label": "Correct tables", "points": 0.2}
        ],
        "answer": "SELECT name FROM products WHERE id NOT IN (SELECT DISTINCT product_id FROM order_items);"
    },
    "task_23": {
        "id": "task_23",
        "title": "COUNT DISTINCT",
        "description": "Count the number of distinct product categories sold.",
        "difficulty": "Easy",
        "max_steps": 3,
        "category": "aggregation",
        "complexity": "level_1",
        "real_world_context": "Product diversity analysis",
        "hint": "Use COUNT(DISTINCT column)",
        "criteria": [
            {"label": "COUNT DISTINCT", "points": 0.6},
            {"label": "Correct column", "points": 0.4}
        ],
        "answer": "SELECT COUNT(DISTINCT category) as num_categories FROM products;"
    },
    "task_24": {
        "id": "task_24",
        "title": "String Concatenation",
        "description": "Create a full name column combining first and last names from employee data.",
        "difficulty": "Easy",
        "max_steps": 3,
        "category": "functions",
        "complexity": "level_1",
        "real_world_context": "Data formatting for reports",
        "hint": "Use || or CONCAT() to join strings",
        "criteria": [
            {"label": "String function", "points": 0.5},
            {"label": "Two columns", "points": 0.5}
        ],
        "answer": "SELECT name || ' - ' || department as employee_info FROM employees;"
    },
    "task_25": {
        "id": "task_25",
        "title": "NULL Handling with IFNULL",
        "description": "Show all products with their stock level, replacing NULL with 0.",
        "difficulty": "Easy",
        "max_steps": 3,
        "category": "functions",
        "complexity": "level_1",
        "real_world_context": "Inventory display",
        "hint": "Use IFNULL() or COALESCE()",
        "criteria": [
            {"label": "NULL handling", "points": 0.6},
            {"label": "Correct table", "points": 0.4}
        ],
        "answer": "SELECT name, IFNULL(stock, 0) as stock_level FROM products;"
    },
    "task_26": {
        "id": "task_26",
        "title": "Year/Month Extraction",
        "description": "Extract the year from order dates and count orders per year.",
        "difficulty": "Medium",
        "max_steps": 4,
        "category": "date_functions",
        "complexity": "level_2",
        "real_world_context": "Annual sales trends",
        "hint": "Use strftime('%Y', date) or SUBSTR",
        "criteria": [
            {"label": "Date extraction", "points": 0.4},
            {"label": "GROUP BY year", "points": 0.3},
            {"label": "COUNT", "points": 0.3}
        ],
        "answer": "SELECT strftime('%Y', date) as year, COUNT(*) as order_count FROM orders GROUP BY year;"
    },
    "task_27": {
        "id": "task_27",
        "title": "Multiple Conditions with AND/OR",
        "description": "Find employees in Engineering or Marketing with salary above 70000.",
        "difficulty": "Easy",
        "max_steps": 3,
        "category": "filtering",
        "complexity": "level_1",
        "real_world_context": "Department salary audit",
        "hint": "Combine AND with OR, use parentheses",
        "criteria": [
            {"label": "Salary filter", "points": 0.4},
            {"label": "Department filter", "points": 0.3},
            {"label": "OR condition", "points": 0.3}
        ],
        "answer": "SELECT name, department, salary FROM employees WHERE salary > 70000 AND (department = 'Engineering' OR department = 'Marketing');"
    },
    "task_28": {
        "id": "task_28",
        "title": "Nested Subquery",
        "description": "Find departments whose average salary is above the overall average.",
        "difficulty": "Hard",
        "max_steps": 6,
        "category": "subquery",
        "complexity": "level_3",
        "real_world_context": "Compensation benchmarking",
        "hint": "Use nested subqueries for both calculations",
        "criteria": [
            {"label": "Nested subquery", "points": 0.4},
            {"label": "HAVING clause", "points": 0.3},
            {"label": "Comparison", "points": 0.3}
        ],
        "answer": "SELECT department, AVG(salary) as avg_sal FROM employees GROUP BY department HAVING AVG(salary) > (SELECT AVG(salary) FROM employees);"
    },
    "task_29": {
        "id": "task_29",
        "title": "Self JOIN",
        "description": "Find pairs of employees in the same department.",
        "difficulty": "Hard",
        "max_steps": 5,
        "category": "joins",
        "complexity": "level_3",
        "real_world_context": "Team collaboration analysis",
        "hint": "JOIN employees table to itself with different aliases",
        "criteria": [
            {"label": "Self JOIN", "points": 0.4},
            {"label": "Different aliases", "points": 0.3},
            {"label": "Same department filter", "points": 0.3}
        ],
        "answer": "SELECT e1.name as emp1, e2.name as emp2, e1.department FROM employees e1 JOIN employees e2 ON e1.department = e2.department WHERE e1.id < e2.id;"
    },
    "task_30": {
        "id": "task_30",
        "title": "Ranking with ROW_NUMBER",
        "description": "Rank employees by salary within each department.",
        "difficulty": "Expert",
        "max_steps": 7,
        "category": "window_functions",
        "complexity": "level_4",
        "real_world_context": "Salary band positioning",
        "hint": "Use ROW_NUMBER() OVER (PARTITION BY department ORDER BY salary DESC)",
        "criteria": [
            {"label": "ROW_NUMBER", "points": 0.3},
            {"label": "PARTITION BY", "points": 0.3},
            {"label": "ORDER BY", "points": 0.2},
            {"label": "OVER clause", "points": 0.2}
        ],
        "answer": "SELECT name, department, salary, ROW_NUMBER() OVER (PARTITION BY department ORDER BY salary DESC) as rank FROM employees;"
    },
    "task_31": {
        "id": "task_31",
        "title": "LIMIT with OFFSET",
        "description": "Get employees 6-10 when sorted by salary.",
        "difficulty": "Intermediate",
        "max_steps": 4,
        "category": "pagination",
        "real_world_context": "User pagination in employee list",
        "hint": "Use OFFSET to skip the first 5 rows before limiting to 5",
        "criteria": [
            {"label": "LIMIT clause", "points": 0.3},
            {"label": "OFFSET clause", "points": 0.3},
            {"label": "ORDER BY", "points": 0.2},
            {"label": "Correct values", "points": 0.2}
        ],
        "answer": "SELECT name, salary FROM employees ORDER BY salary DESC LIMIT 5 OFFSET 5;"
    },
    "task_32": {
        "id": "task_32",
        "title": "RIGHT JOIN",
        "description": "Show all products and their order quantities.",
        "difficulty": "Intermediate",
        "max_steps": 5,
        "category": "joins",
        "real_world_context": "Inventory report including unsold products",
        "hint": "RIGHT JOIN keeps all rows from the right table (products)",
        "criteria": [
            {"label": "RIGHT JOIN syntax", "points": 0.4},
            {"label": "Products table", "points": 0.3},
            {"label": "ON clause", "points": 0.3}
        ],
        "answer": "SELECT p.name, o.quantity FROM products p RIGHT JOIN order_items o ON p.id = o.product_id;"
    },
    "task_33": {
        "id": "task_33",
        "title": "UNION ALL",
        "description": "Combine completed and pending orders with status.",
        "difficulty": "Intermediate",
        "max_steps": 5,
        "category": "set_operations",
        "real_world_context": "Report combining multiple query results",
        "hint": "Use UNION ALL to keep duplicates from both queries",
        "criteria": [
            {"label": "UNION ALL", "points": 0.3},
            {"label": "Two SELECT statements", "points": 0.35},
            {"label": "Status labels", "points": 0.35}
        ],
        "answer": "SELECT id, total_amount, 'Completed' as status FROM orders WHERE status = 'Completed' UNION ALL SELECT id, total_amount, 'Pending' FROM orders WHERE status = 'Pending';"
    },
    "task_34": {
        "id": "task_34",
        "title": "RANK Window Function",
        "description": "Rank employees by salary within each department.",
        "difficulty": "Advanced",
        "max_steps": 5,
        "category": "window_functions",
        "real_world_context": "Salary rankings for compensation analysis",
        "hint": "Use RANK() with PARTITION BY department and ORDER BY salary DESC",
        "criteria": [
            {"label": "RANK function", "points": 0.3},
            {"label": "PARTITION BY", "points": 0.3},
            {"label": "ORDER BY", "points": 0.25},
            {"label": "OVER clause", "points": 0.15}
        ],
        "answer": "SELECT name, department, salary, RANK() OVER (PARTITION BY department ORDER BY salary DESC) as rank FROM employees;"
    },
    "task_35": {
        "id": "task_35",
        "title": "DENSE_RANK Window Function",
        "description": "Rank employees by salary without gaps.",
        "difficulty": "Advanced",
        "max_steps": 5,
        "category": "window_functions",
        "real_world_context": "Ranking without skip gaps",
        "hint": "DENSE_RANK() is like RANK() but without skipping rank numbers",
        "criteria": [
            {"label": "DENSE_RANK function", "points": 0.35},
            {"label": "PARTITION BY", "points": 0.3},
            {"label": "ORDER BY", "points": 0.2},
            {"label": "OVER clause", "points": 0.15}
        ],
        "answer": "SELECT name, department, salary, DENSE_RANK() OVER (PARTITION BY department ORDER BY salary DESC) as rank FROM employees;"
    },
    "task_36": {
        "id": "task_36",
        "title": "INSERT Data",
        "description": "Insert a new employee named John Doe in HR.",
        "difficulty": "Easy",
        "max_steps": 4,
        "category": "data_modification",
        "real_world_context": "Adding new employee records",
        "hint": "Use INSERT INTO with column names and VALUES",
        "criteria": [
            {"label": "INSERT INTO", "points": 0.3},
            {"label": "VALUES clause", "points": 0.35},
            {"label": "Correct values", "points": 0.35}
        ],
        "answer": "INSERT INTO employees (name, department, salary) VALUES ('John Doe', 'HR', 75000);"
    },
    "task_37": {
        "id": "task_37",
        "title": "UPDATE Data",
        "description": "Increase salary of all Sales employees by 5%.",
        "difficulty": "Easy",
        "max_steps": 4,
        "category": "data_modification",
        "real_world_context": "Mass salary adjustments",
        "hint": "Use UPDATE with SET and multiply salary by 1.05",
        "criteria": [
            {"label": "UPDATE keyword", "points": 0.25},
            {"label": "SET clause", "points": 0.25},
            {"label": "WHERE clause", "points": 0.3},
            {"label": "Multiplication by 1.05", "points": 0.2}
        ],
        "answer": "UPDATE employees SET salary = salary * 1.05 WHERE department = 'Sales';"
    },
    "task_38": {
        "id": "task_38",
        "title": "DELETE Data",
        "description": "Delete all pending orders over 30 days old.",
        "difficulty": "Easy",
        "max_steps": 4,
        "category": "data_modification",
        "real_world_context": "Cleaning up expired records",
        "hint": "Use DELETE FROM with WHERE for both date and status",
        "criteria": [
            {"label": "DELETE FROM", "points": 0.3},
            {"label": "WHERE clause", "points": 0.35},
            {"label": "Date logic", "points": 0.35}
        ],
        "answer": "DELETE FROM orders WHERE status = 'Pending' AND date < datetime('now', '-30 days');"
    },
    "task_39": {
        "id": "task_39",
        "title": "LAG Window Function",
        "description": "Show each employee's salary and previous employee's salary.",
        "difficulty": "Advanced",
        "max_steps": 5,
        "category": "window_functions",
        "real_world_context": "Row-to-row comparisons",
        "hint": "LAG() accesses the previous row's value in ordered sequence",
        "criteria": [
            {"label": "LAG function", "points": 0.35},
            {"label": "OVER clause", "points": 0.25},
            {"label": "PARTITION BY", "points": 0.25},
            {"label": "ORDER BY", "points": 0.15}
        ],
        "answer": "SELECT name, salary, LAG(salary) OVER (PARTITION BY department ORDER BY salary) as prev_salary FROM employees;"
    },
    "task_40": {
        "id": "task_40",
        "title": "LEAD Window Function",
        "description": "Show next employee's salary in department order.",
        "difficulty": "Advanced",
        "max_steps": 5,
        "category": "window_functions",
        "real_world_context": "Forward-looking comparisons",
        "hint": "LEAD() is like LAG() but looks ahead to the next row",
        "criteria": [
            {"label": "LEAD function", "points": 0.35},
            {"label": "OVER clause", "points": 0.25},
            {"label": "PARTITION BY", "points": 0.25},
            {"label": "ORDER BY", "points": 0.15}
        ],
        "answer": "SELECT name, salary, LEAD(salary) OVER (PARTITION BY department ORDER BY salary) as next_salary FROM employees;"
    },
    "task_41": {
        "id": "task_41",
        "title": "CROSS JOIN",
        "description": "Create all combinations of regions and categories.",
        "difficulty": "Intermediate",
        "max_steps": 4,
        "category": "joins",
        "real_world_context": "Market analysis matrix generation",
        "hint": "CROSS JOIN creates Cartesian product - every row matches every row",
        "criteria": [
            {"label": "CROSS JOIN", "points": 0.4},
            {"label": "No ON clause", "points": 0.3},
            {"label": "DISTINCT", "points": 0.3}
        ],
        "answer": "SELECT DISTINCT c.region, p.category FROM customers c CROSS JOIN products p;"
    },
    "task_42": {
        "id": "task_42",
        "title": "Running Total with SUM",
        "description": "Show running total of order amounts per customer.",
        "difficulty": "Advanced",
        "max_steps": 6,
        "category": "window_functions",
        "real_world_context": "Customer lifetime value accumulation",
        "hint": "Use SUM() OVER with ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW",
        "criteria": [
            {"label": "SUM window function", "points": 0.25},
            {"label": "PARTITION BY", "points": 0.25},
            {"label": "ORDER BY", "points": 0.25},
            {"label": "ROWS clause", "points": 0.25}
        ],
        "answer": "SELECT customer_id, date, total_amount, SUM(total_amount) OVER (PARTITION BY customer_id ORDER BY date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) as running_total FROM orders ORDER BY customer_id, date;"
    },
    "task_43": {
        "id": "task_43",
        "title": "HAVING with Multiple Conditions",
        "description": "Find categories with 2+ products AND avg price over 100.",
        "difficulty": "Intermediate",
        "max_steps": 5,
        "category": "aggregation",
        "real_world_context": "Premium product category analysis",
        "hint": "HAVING filters groups with multiple aggregate conditions using AND",
        "criteria": [
            {"label": "HAVING clause", "points": 0.3},
            {"label": "Multiple conditions", "points": 0.3},
            {"label": "COUNT > 2", "points": 0.2},
            {"label": "AVG > 100", "points": 0.2}
        ],
        "answer": "SELECT category, COUNT(*) as product_count, AVG(price) as avg_price FROM products GROUP BY category HAVING COUNT(*) > 2 AND AVG(price) > 100;"
    },
    "task_44": {
        "id": "task_44",
        "title": "NTILE Window Function",
        "description": "Divide employees into 4 salary quartiles.",
        "difficulty": "Advanced",
        "max_steps": 5,
        "category": "window_functions",
        "real_world_context": "Compensation quartile analysis",
        "hint": "NTILE(4) divides rows into 4 equal groups",
        "criteria": [
            {"label": "NTILE function", "points": 0.4},
            {"label": "Quartiles (4)", "points": 0.35},
            {"label": "ORDER BY", "points": 0.25}
        ],
        "answer": "SELECT name, salary, NTILE(4) OVER (ORDER BY salary) as quartile FROM employees;"
    },
    "task_45": {
        "id": "task_45",
        "title": "Multiple Aggregates",
        "description": "Show count, revenue, and avg price by product category.",
        "difficulty": "Intermediate",
        "max_steps": 5,
        "category": "aggregation",
        "real_world_context": "Product category performance dashboard",
        "hint": "Use COUNT, SUM, and AVG together in GROUP BY",
        "criteria": [
            {"label": "Multiple aggregates", "points": 0.3},
            {"label": "GROUP BY", "points": 0.3},
            {"label": "Correct functions", "points": 0.25},
            {"label": "JOIN logic", "points": 0.15}
        ],
        "answer": "SELECT p.category, COUNT(p.id) as product_count, SUM(oi.quantity * p.price) as total_revenue, AVG(p.price) as avg_price FROM products p LEFT JOIN order_items oi ON p.id = oi.product_id GROUP BY p.category;"
    },
    "task_46": {
        "id": "task_46",
        "title": "Date Functions with Windows",
        "description": "Rank employees hired in each year.",
        "difficulty": "Advanced",
        "max_steps": 6,
        "category": "date_functions",
        "real_world_context": "Cohort analysis",
        "hint": "Extract year from hire_date and use ROW_NUMBER() within year",
        "criteria": [
            {"label": "Date extraction", "points": 0.3},
            {"label": "Window function", "points": 0.3},
            {"label": "ORDER BY", "points": 0.25},
            {"label": "Hire date", "points": 0.15}
        ],
        "answer": "SELECT name, hire_date, strftime('%Y', hire_date) as year, ROW_NUMBER() OVER (PARTITION BY strftime('%Y', hire_date) ORDER BY hire_date) as rank_in_year FROM employees;"
    },
    "task_47": {
        "id": "task_47",
        "title": "CAST Type Conversion",
        "description": "Convert order totals to text with currency symbol.",
        "difficulty": "Easy",
        "max_steps": 4,
        "category": "formatting",
        "real_world_context": "Report formatting",
        "hint": "CAST to TEXT, then use || for concatenation",
        "criteria": [
            {"label": "CAST function", "points": 0.35},
            {"label": "AS TEXT", "points": 0.3},
            {"label": "Concatenation", "points": 0.2},
            {"label": "Currency symbol", "points": 0.15}
        ],
        "answer": "SELECT id, '$' || CAST(total_amount AS TEXT) as formatted_amount FROM orders;"
    },
    "task_48": {
        "id": "task_48",
        "title": "CASE with Categories",
        "description": "Categorize orders as Large (>1000), Medium (500-1000), Small (<500).",
        "difficulty": "Intermediate",
        "max_steps": 4,
        "category": "conditional_logic",
        "real_world_context": "Order size categorization",
        "hint": "Use nested CASE WHEN checking largest condition first",
        "criteria": [
            {"label": "CASE statement", "points": 0.25},
            {"label": "Multiple WHEN", "points": 0.3},
            {"label": "ELSE clause", "points": 0.25},
            {"label": "Correct thresholds", "points": 0.2}
        ],
        "answer": "SELECT id, total_amount, CASE WHEN total_amount > 1000 THEN 'Large' WHEN total_amount >= 500 THEN 'Medium' ELSE 'Small' END as order_size FROM orders;"
    },
    "task_49": {
        "id": "task_49",
        "title": "Subquery in HAVING",
        "description": "Find customers who spent more than average order value.",
        "difficulty": "Intermediate",
        "max_steps": 5,
        "category": "subqueries",
        "real_world_context": "Top customer identification",
        "hint": "Use subquery to calculate average and compare in HAVING",
        "criteria": [
            {"label": "Subquery used", "points": 0.3},
            {"label": "AVG calculation", "points": 0.3},
            {"label": "GROUP BY", "points": 0.25},
            {"label": "HAVING or comparison", "points": 0.15}
        ],
        "answer": "SELECT c.name, SUM(o.total_amount) as total_spent FROM customers c JOIN orders o ON c.id = o.customer_id GROUP BY c.name HAVING SUM(o.total_amount) > (SELECT AVG(total_amount) FROM orders);"
    },
    "task_50": {
        "id": "task_50",
        "title": "Complex Analytics Query",
        "description": "For each department: avg salary, salary range, count.",
        "difficulty": "Advanced",
        "max_steps": 6,
        "category": "analytics",
        "real_world_context": "Department salary analysis report",
        "hint": "Use multiple aggregates: AVG, MIN, MAX, COUNT with GROUP BY and ORDER BY",
        "criteria": [
            {"label": "Multiple aggregates", "points": 0.25},
            {"label": "GROUP BY", "points": 0.25},
            {"label": "ORDER BY", "points": 0.25},
            {"label": "Salary range logic", "points": 0.25}
        ],
        "answer": "SELECT department, COUNT(*) as emp_count, AVG(salary) as avg_salary, MIN(salary) as min_salary, MAX(salary) as max_salary, MAX(salary) - MIN(salary) as salary_range FROM employees GROUP BY department ORDER BY avg_salary DESC;"
    }
}

QUERY_SUGGESTIONS = {
    "basic_select": [
        "SELECT * FROM employees;",
        "SELECT name, salary FROM employees;",
        "SELECT id, name, department FROM employees WHERE department = 'Engineering';",
        "SELECT DISTINCT department FROM employees;",
        "SELECT * FROM customers WHERE region = 'North';",
        "SELECT name, region FROM customers ORDER BY name;",
    ],
    "filtering": [
        "SELECT * FROM employees WHERE salary > 80000;",
        "SELECT * FROM employees WHERE department = 'Sales' AND salary > 60000;",
        "SELECT * FROM orders WHERE status = 'Completed';",
        "SELECT * FROM employees WHERE hire_date > '2022-01-01';",
        "SELECT * FROM products WHERE price BETWEEN 100 AND 500;",
        "SELECT * FROM customers WHERE region IN ('North', 'West');",
    ],
    "joins": [
        "SELECT c.name, o.total_amount FROM customers c JOIN orders o ON c.id = o.customer_id;",
        "SELECT e.name, d.budget FROM employees e JOIN departments d ON e.department = d.name;",
        "SELECT o.id, c.name, o.total_amount FROM orders o LEFT JOIN customers c ON o.customer_id = c.id;",
        "SELECT p.name, oi.quantity FROM products p JOIN order_items oi ON p.id = oi.product_id;",
        "SELECT c.name, o.date, p.name FROM customers c JOIN orders o ON c.id = o.customer_id JOIN order_items oi ON o.id = oi.order_id JOIN products p ON oi.product_id = p.id;",
    ],
    "aggregation": [
        "SELECT COUNT(*) FROM employees;",
        "SELECT department, COUNT(*) FROM employees GROUP BY department;",
        "SELECT SUM(total_amount) FROM orders;",
        "SELECT AVG(salary) FROM employees;",
        "SELECT MAX(salary), MIN(salary) FROM employees;",
        "SELECT region, COUNT(*) FROM customers GROUP BY region;",
        "SELECT category, COUNT(*) FROM products GROUP BY category;",
        "SELECT status, SUM(total_amount) FROM orders GROUP BY status;",
    ],
    "having": [
        "SELECT department, COUNT(*) FROM employees GROUP BY department HAVING COUNT(*) > 2;",
        "SELECT region, SUM(total_amount) FROM customers c JOIN orders o ON c.id = o.customer_id GROUP BY region HAVING SUM(total_amount) > 5000;",
        "SELECT category, COUNT(*) FROM products GROUP BY category HAVING COUNT(*) > 5;",
    ],
    "subqueries": [
        "SELECT * FROM employees WHERE salary > (SELECT AVG(salary) FROM employees);",
        "SELECT name FROM customers WHERE id IN (SELECT customer_id FROM orders WHERE total_amount > 1000);",
        "SELECT * FROM products WHERE id NOT IN (SELECT product_id FROM order_items);",
        "SELECT name FROM customers WHERE EXISTS (SELECT 1 FROM orders WHERE customer_id = customers.id);",
    ],
    "order_limit": [
        "SELECT * FROM employees ORDER BY salary DESC LIMIT 5;",
        "SELECT * FROM products ORDER BY price ASC LIMIT 10;",
        "SELECT name, salary FROM employees ORDER BY salary DESC LIMIT 3;",
        "SELECT * FROM orders ORDER BY date DESC LIMIT 10;",
    ],
    "string_functions": [
        "SELECT UPPER(name) FROM employees;",
        "SELECT LOWER(email) FROM customers;",
        "SELECT name || ' - ' || department FROM employees;",
        "SELECT SUBSTR(name, 1, 3) FROM employees;",
        "SELECT LENGTH(name) FROM customers;",
        "SELECT TRIM(name) FROM employees;",
    ],
    "date_functions": [
        "SELECT DATE('now') as today;",
        "SELECT strftime('%Y', date) as year FROM orders;",
        "SELECT strftime('%m', date) as month FROM orders;",
        "SELECT * FROM orders WHERE date BETWEEN '2023-10-01' AND '2023-10-31';",
        "SELECT name, hire_date, strftime('%Y', hire_date) as hire_year FROM employees;",
    ],
    "null_handling": [
        "SELECT COALESCE(total_amount, 0) FROM orders;",
        "SELECT IFNULL(stock, 0) FROM products;",
        "SELECT name, COALESCE(CAST(total_amount AS TEXT), 'N/A') FROM customers c LEFT JOIN orders o ON c.id = o.customer_id;",
    ],
    "case_statements": [
        "SELECT name, salary, CASE WHEN salary > 90000 THEN 'High' WHEN salary > 70000 THEN 'Medium' ELSE 'Low' END as tier FROM employees;",
        "SELECT name, CASE WHEN price > 500 THEN 'Premium' WHEN price > 200 THEN 'Standard' ELSE 'Budget' END as category FROM products;",
        "SELECT name, CASE WHEN total_amount > 2000 THEN 'VIP' WHEN total_amount > 1000 THEN 'Regular' ELSE 'Basic' END as customer_type FROM customers c JOIN orders o ON c.id = o.customer_id;",
    ],
    "cte_and_with": [
        "WITH high_earners AS (SELECT * FROM employees WHERE salary > 85000) SELECT * FROM high_earners;",
        "WITH dept_stats AS (SELECT department, AVG(salary) as avg_sal FROM employees GROUP BY department) SELECT * FROM dept_stats ORDER BY avg_sal DESC;",
        "WITH customer_totals AS (SELECT customer_id, SUM(total_amount) as total FROM orders GROUP BY customer_id) SELECT c.name, ct.total FROM customers c JOIN customer_totals ct ON c.id = ct.customer_id;",
    ],
    "union_intersect": [
        "SELECT name FROM employees UNION SELECT name FROM customers;",
        "SELECT department FROM employees WHERE salary > 80000 UNION ALL SELECT department FROM employees WHERE department = 'Sales';",
    ],
    "complex_queries": [
        "SELECT p.category, SUM(oi.quantity * p.price) as revenue FROM products p JOIN order_items oi ON p.id = oi.product_id JOIN orders o ON oi.order_id = o.id WHERE o.status = 'Completed' GROUP BY p.category ORDER BY revenue DESC LIMIT 3;",
        "WITH monthly_sales AS (SELECT strftime('%Y-%m', date) as month, SUM(total_amount) as sales FROM orders GROUP BY month) SELECT * FROM monthly_sales ORDER BY month DESC;",
        "SELECT c.region, COUNT(DISTINCT c.id) as customers, SUM(o.total_amount) as revenue FROM customers c LEFT JOIN orders o ON c.id = o.customer_id GROUP BY c.region ORDER BY revenue DESC;",
        "SELECT e.name, e.department, d.budget, COUNT(o.id) as order_count FROM employees e LEFT JOIN orders o ON e.id = o.customer_id JOIN departments d ON e.department = d.name GROUP BY e.id, e.name, e.department, d.budget;",
        "SELECT p.name, SUM(oi.quantity) as total_sold, CASE WHEN SUM(oi.quantity) > 10 THEN 'Fast Moving' ELSE 'Slow Moving' END as status FROM products p JOIN order_items oi ON p.id = oi.product_id GROUP BY p.id, p.name ORDER BY total_sold DESC;",
    ]
}

RANDOM_QUERY_TEMPLATES = [
    ("basic", "SELECT * FROM {table} WHERE {column} {operator} {value};", ["employees", "customers", "products"], ["salary", "price", "total_amount"], [">", "<", "="], [50000, 100, 500]),
    ("order_by", "SELECT * FROM {table} ORDER BY {column} {direction};", ["employees", "products", "orders"], ["salary", "price", "date", "name"], ["ASC", "DESC"], []),
    ("count_group", "SELECT {column}, COUNT(*) FROM {table} GROUP BY {column};", ["employees", "customers", "orders"], ["department", "region", "status"], [], []),
    ("join_simple", "SELECT * FROM {table1} t1 JOIN {table2} t2 ON t1.{fk} = t2.id;", ["customers", "products"], ["orders", "order_items"], ["customer_id", "product_id"], []),
    ("filter_aggregation", "SELECT {column}, {func}({column2}) FROM {table} WHERE {column3} {op} {val} GROUP BY {column};", 
     ["department", "region", "category"], ["COUNT", "SUM", "AVG"], ["salary", "price", "total_amount"], ["employees", "customers", "orders"], [">", "<", "="], [50000, 100, 1000]),
]

COMPLEXITY_LEVELS = {
    "level_1": {
        "name": "Beginner",
        "description": "Simple SELECT, basic WHERE, ORDER BY, LIMIT",
        "sql_concepts": ["SELECT", "WHERE", "ORDER BY", "LIMIT"],
        "estimated_difficulty": 1
    },
    "level_2": {
        "name": "Intermediate",
        "description": "JOINs, GROUP BY, HAVING, basic functions",
        "sql_concepts": ["INNER JOIN", "LEFT JOIN", "GROUP BY", "HAVING", "COUNT", "SUM", "AVG"],
        "estimated_difficulty": 2
    },
    "level_3": {
        "name": "Advanced",
        "description": "Subqueries, CTEs, complex aggregations",
        "sql_concepts": ["Subquery", "IN", "EXISTS", "CTE", "WITH", "CASE"],
        "estimated_difficulty": 3
    },
    "level_4": {
        "name": "Expert",
        "description": "Window functions, nested queries, complex analysis",
        "sql_concepts": ["ROW_NUMBER", "RANK", "OVER", "PARTITION BY", "Nested subqueries"],
        "estimated_difficulty": 4
    }
}

def generate_random_query(difficulty="level_1", table=None):
    """Generate a random valid SQL query for AI training."""
    import random
    import datetime
    
    table = table or random.choice(["employees", "customers", "products", "orders"])
    
    if difficulty == "level_1":
        queries = [
            f"SELECT * FROM {table} LIMIT {random.randint(5, 20)};",
            f"SELECT name, * FROM {table} ORDER BY id LIMIT 10;",
            f"SELECT * FROM {table} WHERE id > {random.randint(1, 10)};",
            f"SELECT COUNT(*) FROM {table};",
            f"SELECT DISTINCT department FROM employees;" if table == "employees" else f"SELECT DISTINCT region FROM {table};",
        ]
        return random.choice(queries)
    
    elif difficulty == "level_2":
        queries = [
            "SELECT department, COUNT(*) FROM employees GROUP BY department;",
            "SELECT region, SUM(total_amount) FROM customers c JOIN orders o ON c.id = o.customer_id GROUP BY region;",
            "SELECT category, AVG(price) FROM products GROUP BY category;",
            "SELECT status, COUNT(*) FROM orders GROUP BY status HAVING COUNT(*) > 2;",
            f"SELECT * FROM {table} WHERE salary > {random.randint(50000, 90000)} ORDER BY salary DESC LIMIT 5;" if table == "employees" else f"SELECT * FROM products WHERE price > {random.randint(100, 500)};",
        ]
        return random.choice(queries)
    
    elif difficulty == "level_3":
        queries = [
            "SELECT * FROM employees WHERE salary > (SELECT AVG(salary) FROM employees);",
            "SELECT name FROM customers WHERE id IN (SELECT customer_id FROM orders WHERE total_amount > 1000);",
            "WITH dept_avg AS (SELECT department, AVG(salary) as avg_sal FROM employees GROUP BY department) SELECT * FROM dept_avg;",
            "SELECT name, CASE WHEN salary > 80000 THEN 'High' ELSE 'Standard' END as tier FROM employees;",
            "SELECT c.name, COUNT(o.id) as order_count FROM customers c LEFT JOIN orders o ON c.id = o.customer_id GROUP BY c.id;",
        ]
        return random.choice(queries)
    
    else:  # level_4
        queries = [
            "SELECT department, AVG(salary) as avg_sal FROM employees GROUP BY department HAVING AVG(salary) > (SELECT AVG(salary) FROM employees);",
            "WITH monthly AS (SELECT strftime('%Y-%m', date) as month, SUM(total_amount) as sales FROM orders GROUP BY month) SELECT * FROM monthly ORDER BY sales DESC LIMIT 3;",
            "SELECT p.category, SUM(oi.quantity * p.price) as revenue FROM products p JOIN order_items oi ON p.id = oi.product_id JOIN orders o ON oi.order_id = o.id WHERE o.status = 'Completed' GROUP BY p.category ORDER BY revenue DESC LIMIT 3;",
            "SELECT e1.name as emp1, e2.name as emp2, e1.department FROM employees e1 JOIN employees e2 ON e1.department = e2.department WHERE e1.id < e2.id LIMIT 10;",
            "SELECT name, department, salary, ROW_NUMBER() OVER (PARTITION BY department ORDER BY salary DESC) as rank FROM employees;",
        ]
        return random.choice(queries)

SCHEMA = {
    "employees": {
        "columns": [
            {"name": "id", "type": "INTEGER", "pk": True},
            {"name": "name", "type": "TEXT"},
            {"name": "department", "type": "TEXT"},
            {"name": "salary", "type": "REAL"},
            {"name": "hire_date", "type": "TEXT"}
        ]
    },
    "customers": {
        "columns": [
            {"name": "id", "type": "INTEGER", "pk": True},
            {"name": "name", "type": "TEXT"},
            {"name": "region", "type": "TEXT"},
            {"name": "signup_date", "type": "TEXT"}
        ]
    },
    "orders": {
        "columns": [
            {"name": "id", "type": "INTEGER", "pk": True},
            {"name": "customer_id", "type": "INTEGER", "fk": True},
            {"name": "total_amount", "type": "REAL"},
            {"name": "status", "type": "TEXT"},
            {"name": "date", "type": "TEXT"}
        ]
    },
    "products": {
        "columns": [
            {"name": "id", "type": "INTEGER", "pk": True},
            {"name": "name", "type": "TEXT"},
            {"name": "category", "type": "TEXT"},
            {"name": "price", "type": "REAL"},
            {"name": "stock", "type": "INTEGER"}
        ]
    },
    "order_items": {
        "columns": [
            {"name": "id", "type": "INTEGER", "pk": True},
            {"name": "order_id", "type": "INTEGER", "fk": True},
            {"name": "product_id", "type": "INTEGER", "fk": True},
            {"name": "quantity", "type": "INTEGER"}
        ]
    },
    "departments": {
        "columns": [
            {"name": "id", "type": "INTEGER", "pk": True},
            {"name": "name", "type": "TEXT"},
            {"name": "budget", "type": "REAL"},
            {"name": "location", "type": "TEXT"}
        ]
    }
}

# ============================================================================
# GRADING FUNCTION - Deterministic and Reproducible
# ============================================================================

def grade_query(task_id: str, query: str, results: List[Dict], elapsed_ms: float) -> Dict:
    """
    Programmatic grader with deterministic, reproducible scoring.
    Provides incremental feedback for partial progress.
    """
    q = query.lower().strip()
    criteria_results = []
    
    if task_id == "task_1":
        criteria_results = [
            {"label": "Filter Engineering department", "points": 0.4, "passed": "engineering" in q},
            {"label": "Salary > $80,000", "points": 0.6, "passed": "80000" in q or "> 80000" in q}
        ]
    elif task_id == "task_2":
        criteria_results = [
            {"label": "JOIN customers and orders", "points": 0.4, "passed": "join" in q and "customers" in q and "orders" in q},
            {"label": "Filter Completed orders", "points": 0.3, "passed": "completed" in q},
            {"label": "SUM total_amount", "points": 0.3, "passed": "sum(" in q and "total_amount" in q}
        ]
    elif task_id == "task_3":
        has_order = "order by" in q and "salary" in q and "desc" in q
        has_limit_5 = "limit5" in q.replace(" ", "") or "limit 5" in q
        criteria_results = [
            {"label": "ORDER BY salary DESC", "points": 0.5, "passed": has_order},
            {"label": "LIMIT 5", "points": 0.5, "passed": has_limit_5}
        ]
    elif task_id == "task_4":
        criteria_results = [
            {"label": "COUNT(*)", "points": 0.4, "passed": "count(" in q},
            {"label": "GROUP BY department", "points": 0.6, "passed": "group by" in q and "department" in q}
        ]
    elif task_id == "task_5":
        criteria_results = [
            {"label": "JOIN", "points": 0.3, "passed": "join" in q and "customers" in q and "orders" in q},
            {"label": "IN operator", "points": 0.4, "passed": "in (" in q},
            {"label": "Correct regions", "points": 0.3, "passed": ("north" in q and "west" in q)}
        ]
    elif task_id == "task_6":
        criteria_results = [
            {"label": "BETWEEN keyword", "points": 0.4, "passed": "between" in q},
            {"label": "Correct years", "points": 0.6, "passed": "2021" in q and "2022" in q}
        ]
    elif task_id == "task_7":
        criteria_results = [
            {"label": "LIKE operator", "points": 0.5, "passed": "like" in q},
            {"label": "Pattern match", "points": 0.5, "passed": ("tech%" in q or "'t%" in q) and ("%corp%" in q or "'%c%" in q)}
        ]
    elif task_id == "task_8":
        criteria_results = [
            {"label": "AVG(salary)", "points": 0.4, "passed": "avg(" in q and "salary" in q},
            {"label": "GROUP BY", "points": 0.4, "passed": "group by" in q},
            {"label": "Department", "points": 0.2, "passed": "department" in q}
        ]
    elif task_id == "task_9":
        criteria_results = [
            {"label": "GROUP BY", "points": 0.3, "passed": "group by" in q},
            {"label": "COUNT(*)", "points": 0.3, "passed": "count(" in q},
            {"label": "HAVING clause", "points": 0.4, "passed": "having" in q}
        ]
    elif task_id == "task_10":
        criteria_results = [
            {"label": "Subquery", "points": 0.4, "passed": "in (" in q or "(select" in q},
            {"label": "AVG comparison", "points": 0.3, "passed": "avg(" in q},
            {"label": "Correct logic", "points": 0.3, "passed": ">" in q}
        ]
    elif task_id == "task_11":
        criteria_results = [
            {"label": "LEFT JOIN", "points": 0.5, "passed": "left join" in q},
            {"label": "Correct tables", "points": 0.5, "passed": "customers" in q and "orders" in q}
        ]
    elif task_id == "task_12":
        criteria_results = [
            {"label": "Multiple JOINs", "points": 0.4, "passed": q.count("join") >= 2},
            {"label": "Correct table chain", "points": 0.4, "passed": all(t in q for t in ["customers", "orders", "order_items", "products"])},
            {"label": "Meaningful output", "points": 0.2, "passed": len(results) > 0}
        ]
    elif task_id == "task_13":
        criteria_results = [
            {"label": "CTE defined", "points": 0.3, "passed": "with " in q or "as (" in q},
            {"label": "JOIN with CTE", "points": 0.3, "passed": ("join" in q and ("dept_avg" in q or "cte" in q))},
            {"label": "Comparison logic", "points": 0.4, "passed": ">" in q and "salary" in q}
        ]
    elif task_id == "task_14":
        criteria_results = [
            {"label": "DISTINCT keyword", "points": 1.0, "passed": "distinct" in q}
        ]
    elif task_id == "task_15":
        criteria_results = [
            {"label": "CASE statement", "points": 0.5, "passed": "case" in q and "when" in q},
            {"label": "WHEN clauses", "points": 0.3, "passed": q.count("when") >= 2},
            {"label": "ELSE clause", "points": 0.2, "passed": "else" in q}
        ]
    elif task_id == "task_16":
        criteria_results = [
            {"label": "MAX function", "points": 0.35, "passed": "max(" in q},
            {"label": "MIN function", "points": 0.35, "passed": "min(" in q},
            {"label": "Correct table", "points": 0.3, "passed": "orders" in q}
        ]
    elif task_id == "task_17":
        criteria_results = [
            {"label": "UNION keyword", "points": 0.5, "passed": "union" in q},
            {"label": "Both tables", "points": 0.5, "passed": "employees" in q and "customers" in q}
        ]
    elif task_id == "task_18":
        criteria_results = [
            {"label": "Date filtering", "points": 0.6, "passed": "date" in q or "2023-10" in q},
            {"label": "October 2023", "points": 0.4, "passed": "2023" in q and "10" in q}
        ]
    elif task_id == "task_19":
        criteria_results = [
            {"label": "LEFT JOIN", "points": 0.3, "passed": "left join" in q},
            {"label": "COALESCE", "points": 0.4, "passed": "coalesce" in q},
            {"label": "Correct fallback", "points": 0.3, "passed": "no orders" in q or "'no" in q}
        ]
    elif task_id == "task_20":
        has_joins = q.count("join") >= 2
        criteria_results = [
            {"label": "Multiple JOINs", "points": 0.25, "passed": has_joins},
            {"label": "GROUP BY category", "points": 0.25, "passed": "group by" in q and "category" in q},
            {"label": "SUM revenue", "points": 0.25, "passed": "sum(" in q and "price" in q},
            {"label": "ORDER BY + LIMIT", "points": 0.25, "passed": "order by" in q and "limit 3" in q.replace(" ", "")}
        ]
    elif task_id == "task_21":
        criteria_results = [
            {"label": "EXISTS keyword", "points": 0.5, "passed": "exists" in q},
            {"label": "Subquery", "points": 0.3, "passed": "(select" in q or "( select" in q},
            {"label": "Correct tables", "points": 0.2, "passed": "customers" in q and "orders" in q}
        ]
    elif task_id == "task_22":
        criteria_results = [
            {"label": "NOT IN", "points": 0.5, "passed": "not in" in q},
            {"label": "Subquery", "points": 0.3, "passed": "(select" in q},
            {"label": "Correct tables", "points": 0.2, "passed": "products" in q and "order_items" in q}
        ]
    elif task_id == "task_23":
        criteria_results = [
            {"label": "COUNT DISTINCT", "points": 0.6, "passed": "count(distinct" in q},
            {"label": "Correct column", "points": 0.4, "passed": "category" in q}
        ]
    elif task_id == "task_24":
        criteria_results = [
            {"label": "String function", "points": 0.5, "passed": "||" in q or "concat" in q},
            {"label": "Two columns", "points": 0.5, "passed": "name" in q and "department" in q}
        ]
    elif task_id == "task_25":
        criteria_results = [
            {"label": "NULL handling", "points": 0.6, "passed": "ifnull" in q or "coalesce" in q},
            {"label": "Correct table", "points": 0.4, "passed": "products" in q}
        ]
    elif task_id == "task_26":
        criteria_results = [
            {"label": "Date extraction", "points": 0.4, "passed": "strftime" in q or "substr" in q or "date(" in q},
            {"label": "GROUP BY", "points": 0.3, "passed": "group by" in q},
            {"label": "COUNT", "points": 0.3, "passed": "count(" in q}
        ]
    elif task_id == "task_27":
        criteria_results = [
            {"label": "Salary filter", "points": 0.4, "passed": "salary" in q and ">" in q and "70000" in q},
            {"label": "Department filter", "points": 0.3, "passed": "engineering" in q and "marketing" in q},
            {"label": "OR condition", "points": 0.3, "passed": " or " in q}
        ]
    elif task_id == "task_28":
        criteria_results = [
            {"label": "Nested subquery", "points": 0.4, "passed": q.count("select") >= 2},
            {"label": "HAVING clause", "points": 0.3, "passed": "having" in q},
            {"label": "Comparison", "points": 0.3, "passed": ">" in q and "avg(" in q}
        ]
    elif task_id == "task_29":
        criteria_results = [
            {"label": "Self JOIN", "points": 0.4, "passed": q.count("employees") >= 2},
            {"label": "Different aliases", "points": 0.3, "passed": q.count(" as ") >= 2 or ("e1" in q and "e2" in q)},
            {"label": "Same department", "points": 0.3, "passed": "department" in q}
        ]
    elif task_id == "task_30":
        criteria_results = [
            {"label": "ROW_NUMBER", "points": 0.3, "passed": "row_number" in q},
            {"label": "PARTITION BY", "points": 0.3, "passed": "partition by" in q},
            {"label": "ORDER BY", "points": 0.2, "passed": "order by" in q and "salary" in q},
            {"label": "OVER clause", "points": 0.2, "passed": "over (" in q}
        ]
    elif task_id == "task_31":
        criteria_results = [
            {"label": "LIMIT", "points": 0.3, "passed": "limit" in q},
            {"label": "OFFSET", "points": 0.3, "passed": "offset" in q},
            {"label": "ORDER BY", "points": 0.25, "passed": "order by" in q},
            {"label": "Correct values (5, 5)", "points": 0.15, "passed": "limit 5" in q and "offset 5" in q}
        ]
    elif task_id == "task_32":
        criteria_results = [
            {"label": "RIGHT JOIN", "points": 0.4, "passed": "right join" in q},
            {"label": "Products referenced", "points": 0.3, "passed": "products" in q},
            {"label": "ON clause", "points": 0.3, "passed": "on " in q}
        ]
    elif task_id == "task_33":
        criteria_results = [
            {"label": "UNION ALL", "points": 0.4, "passed": "union all" in q},
            {"label": "Two SELECT statements", "points": 0.3, "passed": q.count("select") >= 2},
            {"label": "Status column", "points": 0.3, "passed": "'completed'" in q.lower() and "'pending'" in q.lower()}
        ]
    elif task_id == "task_34":
        criteria_results = [
            {"label": "RANK function", "points": 0.3, "passed": "rank()" in q},
            {"label": "PARTITION BY", "points": 0.3, "passed": "partition by" in q},
            {"label": "ORDER BY", "points": 0.25, "passed": "order by" in q},
            {"label": "OVER clause", "points": 0.15, "passed": "over (" in q}
        ]
    elif task_id == "task_35":
        criteria_results = [
            {"label": "DENSE_RANK function", "points": 0.35, "passed": "dense_rank()" in q},
            {"label": "PARTITION BY", "points": 0.3, "passed": "partition by" in q},
            {"label": "ORDER BY", "points": 0.2, "passed": "order by" in q},
            {"label": "OVER clause", "points": 0.15, "passed": "over (" in q}
        ]
    elif task_id == "task_36":
        criteria_results = [
            {"label": "INSERT INTO", "points": 0.3, "passed": "insert into" in q},
            {"label": "VALUES clause", "points": 0.35, "passed": "values" in q},
            {"label": "Correct employee", "points": 0.2, "passed": "john" in q.lower() or "john doe" in q.lower()},
            {"label": "HR department", "points": 0.15, "passed": "hr" in q.lower()}
        ]
    elif task_id == "task_37":
        criteria_results = [
            {"label": "UPDATE keyword", "points": 0.3, "passed": "update" in q},
            {"label": "SET clause", "points": 0.3, "passed": "set" in q},
            {"label": "WHERE clause", "points": 0.25, "passed": "where" in q and "sales" in q.lower()},
            {"label": "Multiply by 1.05", "points": 0.15, "passed": "1.05" in q or "* 1.05" in q}
        ]
    elif task_id == "task_38":
        criteria_results = [
            {"label": "DELETE FROM", "points": 0.3, "passed": "delete from" in q},
            {"label": "WHERE clause", "points": 0.35, "passed": "where" in q},
            {"label": "Status check", "points": 0.2, "passed": "pending" in q.lower()},
            {"label": "Date comparison", "points": 0.15, "passed": "date" in q.lower()}
        ]
    elif task_id == "task_39":
        criteria_results = [
            {"label": "LAG function", "points": 0.35, "passed": "lag(" in q},
            {"label": "OVER clause", "points": 0.25, "passed": "over (" in q},
            {"label": "PARTITION BY", "points": 0.25, "passed": "partition by" in q},
            {"label": "ORDER BY", "points": 0.15, "passed": "order by" in q}
        ]
    elif task_id == "task_40":
        criteria_results = [
            {"label": "LEAD function", "points": 0.35, "passed": "lead(" in q},
            {"label": "OVER clause", "points": 0.25, "passed": "over (" in q},
            {"label": "PARTITION BY", "points": 0.25, "passed": "partition by" in q},
            {"label": "ORDER BY", "points": 0.15, "passed": "order by" in q}
        ]
    elif task_id == "task_41":
        criteria_results = [
            {"label": "CROSS JOIN", "points": 0.4, "passed": "cross join" in q},
            {"label": "No ON clause", "points": 0.3, "passed": "cross join" in q and "on " not in q},
            {"label": "DISTINCT used", "points": 0.3, "passed": "distinct" in q}
        ]
    elif task_id == "task_42":
        criteria_results = [
            {"label": "SUM function", "points": 0.25, "passed": "sum(" in q},
            {"label": "Window function", "points": 0.25, "passed": "over (" in q},
            {"label": "PARTITION BY", "points": 0.25, "passed": "partition by" in q},
            {"label": "Running total logic", "points": 0.25, "passed": "order by" in q and ("rows between" in q or "unbounded" in q.lower())}
        ]
    elif task_id == "task_43":
        criteria_results = [
            {"label": "HAVING clause", "points": 0.3, "passed": "having" in q},
            {"label": "Multiple conditions", "points": 0.3, "passed": "and" in q},
            {"label": "COUNT > 2", "points": 0.2, "passed": "count(*) > 2" in q},
            {"label": "AVG > 100", "points": 0.2, "passed": "avg(price) > 100" in q}
        ]
    elif task_id == "task_44":
        criteria_results = [
            {"label": "NTILE function", "points": 0.4, "passed": "ntile(" in q},
            {"label": "Quartiles (4)", "points": 0.3, "passed": "ntile(4)" in q},
            {"label": "ORDER BY", "points": 0.3, "passed": "order by" in q}
        ]
    elif task_id == "task_45":
        criteria_results = [
            {"label": "Multiple aggregates", "points": 0.3, "passed": q.count("(") >= 4},
            {"label": "GROUP BY", "points": 0.3, "passed": "group by" in q},
            {"label": "COUNT, SUM, AVG", "points": 0.25, "passed": "count(" in q and "sum(" in q and "avg(" in q},
            {"label": "Correct joins", "points": 0.15, "passed": "join" in q}
        ]
    elif task_id == "task_46":
        criteria_results = [
            {"label": "Date extraction", "points": 0.3, "passed": "strftime" in q or "extract" in q.lower()},
            {"label": "Window function", "points": 0.3, "passed": "over (" in q},
            {"label": "ORDER BY", "points": 0.25, "passed": "order by" in q},
            {"label": "Hire date", "points": 0.15, "passed": "hire_date" in q}
        ]
    elif task_id == "task_47":
        criteria_results = [
            {"label": "CAST function", "points": 0.35, "passed": "cast(" in q},
            {"label": "AS TEXT", "points": 0.3, "passed": "as text" in q.lower()},
            {"label": "Concatenation (||)", "points": 0.2, "passed": "||" in q},
            {"label": "Currency symbol", "points": 0.15, "passed": "'$'" in q}
        ]
    elif task_id == "task_48":
        criteria_results = [
            {"label": "CASE statement", "points": 0.3, "passed": "case" in q},
            {"label": "Multiple WHEN", "points": 0.3, "passed": q.count("when") >= 3},
            {"label": "ELSE clause", "points": 0.25, "passed": "else" in q},
            {"label": "Correct thresholds", "points": 0.15, "passed": ("1000" in q and "500" in q) or ("> 1000" in q and "< 500" in q)}
        ]
    elif task_id == "task_49":
        criteria_results = [
            {"label": "Subquery used", "points": 0.3, "passed": "select" in q and q.count("select") >= 2},
            {"label": "AVG calculation", "points": 0.3, "passed": "avg(" in q},
            {"label": "GROUP BY", "points": 0.25, "passed": "group by" in q},
            {"label": "HAVING or comparison", "points": 0.15, "passed": "having" in q or ">" in q}
        ]
    elif task_id == "task_50":
        criteria_results = [
            {"label": "Multiple aggregates", "points": 0.25, "passed": q.count("(") >= 6},
            {"label": "GROUP BY", "points": 0.25, "passed": "group by" in q},
            {"label": "ORDER BY", "points": 0.25, "passed": "order by" in q},
            {"label": "Salary range logic", "points": 0.25, "passed": ("max(salary)" in q and "min(salary)" in q) or ("-" in q and "max" in q.lower() and "min" in q.lower())}
        ]
    else:
        criteria_results = [{"label": "Query executed", "points": 1.0, "passed": len(results) >= 0}]
    
    earned_points = sum(c["points"] for c in criteria_results if c["passed"])
    total_points = sum(c["points"] for c in criteria_results)
    score = earned_points / total_points if total_points > 0 else 0.0
    
    return {
        "score": score,
        "earned_points": earned_points,
        "total_points": total_points,
        "criteria": criteria_results,
        "elapsed_ms": elapsed_ms,
        "feedback": f"Progress: {earned_points:.0%} complete. {sum(1 for c in criteria_results if c['passed'])}/{len(criteria_results)} criteria met."
    }

# ============================================================================
# OPENENV SPEC ENDPOINTS
# ============================================================================

@app.route("/reset", methods=["POST"])
def reset():
    """
    Reset/start a new task session.
    Returns initial observation following OpenEnv spec.
    """
    data = request.get_json() or {}
    task_id = data.get("task_id", "task_1")
    
    if task_id not in TASKS:
        return jsonify({"error": f"Unknown task: {task_id}"}), 400
    
    task = TASKS[task_id]
    
    with LOCK:
        session.task_id = task_id
        session.step_count = 0
        session.total_reward = 0.0
        session.max_steps = task["max_steps"]
        session.done = False
        session.last_query = ""
        session.last_result = None
        session.last_score = 0.0
        session.hint_level = 0
        session.error_count = 0 # Reset error count for new session
        
        if session.db_conn:
            session.db_conn.close()
        session.db_conn = create_db()
    
    logger.info(f"SESSION_RESET | Task: {task_id}")
    
    return jsonify({
        "observation": {
            "task_id": task_id,
            "description": task["description"],
            "real_world_context": task.get("real_world_context", ""),
            "schema": SCHEMA,
            "hint": task["hint"],
            "criteria": task["criteria"],
            "columns": [],
            "rows": [],
            "row_count": 0,
            "elapsed_ms": 0.0
        },
        "info": {
            "task_id": task_id,
            "title": task["title"],
            "difficulty": task["difficulty"],
            "max_steps": task["max_steps"],
            "message": f"Session started for {task_id}. Use /step endpoint to submit SQL queries."
        }
    })

@app.route("/step", methods=["POST"])
def step():
    """
    Execute SQL query and return observation with reward.
    Following OpenEnv spec: step(action) -> (observation, reward, done, info)
    """
    data = request.get_json() or {}
    sql_query = data.get("sql_query", data.get("query", "")).strip()
    
    if not sql_query:
        return jsonify({"error": "sql_query is required"}), 400
    
    if session.task_id is None:
        return jsonify({"error": "No active session. Call /reset first."}), 400
    
    if session.done:
        return jsonify({
            "observation": {
                "task_id": session.task_id,
                "description": TASKS[session.task_id]["description"],
                "schema": SCHEMA,
                "columns": session.last_result["columns"] if session.last_result else [],
                "rows": session.last_result["rows"] if session.last_result else [],
                "row_count": len(session.last_result["rows"]) if session.last_result else 0
            },
            "reward": 0.0,
            "done": True,
            "info": {
                "message": "Task completed. Call /reset to start a new task.",
                "total_reward": session.total_reward,
                "steps": session.step_count
            }
        }), 200
    
    sql_lower = sql_query.lower()
    if not sql_lower.startswith("select"):
        return jsonify({
            "observation": {
                "task_id": session.task_id,
                "description": TASKS[session.task_id]["description"],
                "schema": SCHEMA,
                "columns": [],
                "rows": [],
                "row_count": 0,
                "feedback": "Only SELECT queries are permitted. Destructive actions are blocked."
            },
            "reward": 0.0,
            "done": False,
            "info": {
                "steps": session.step_count,
                "max_steps": session.max_steps,
                "message": "Invalid action: Only SELECT queries allowed."
            }
        }), 200
    
    start_time = time.time()
    try:
        with LOCK:
            cur = session.db_conn.cursor()
            cur.execute(sql_query)
            rows = cur.fetchall()
            columns = [desc[0] for desc in cur.description] if cur.description else []
            results = [dict(row) for row in rows]
            elapsed_ms = round((time.time() - start_time) * 1000, 2)
        
        grade = grade_query(session.task_id, sql_query, results, elapsed_ms)

        # Log agent interaction
        logger.info(
            f"AGENT_QUERY | Task: {session.task_id} | Step: {session.step_count + 1} | "
            f"Score: {grade['score']:.2f} | Query: {sql_query}"
        )
        
        session.step_count += 1
        session.total_reward = max(session.total_reward, grade["score"])
        session.last_query = sql_query
        session.last_result = {"columns": columns, "rows": results}
        session.last_score = grade["score"]
        
        session.done = session.step_count >= session.max_steps or grade["score"] >= 0.95
        
        return jsonify({
            "observation": {
                "task_id": session.task_id,
                "description": TASKS[session.task_id]["description"],
                "schema": SCHEMA,
                "columns": columns,
                "rows": results,
                "row_count": len(results),
                "elapsed_ms": elapsed_ms,
                "feedback": grade["feedback"]
            },
            "reward": grade["score"],
            "done": session.done,
            "info": {
                "steps": session.step_count,
                "max_steps": session.max_steps,
                "total_reward": session.total_reward,
                "criteria_results": grade["criteria"],
                "message": f"Step {session.step_count}/{session.max_steps} - Score: {grade['score']:.0%}"
            }
        })
        
    except Exception as e:
        session.error_count += 1 # Increment error count on SQL execution error
        
        feedback_message = f"SQL Error: {str(e)}. "
        if session.error_count >= MAX_ERRORS_ALLOWED:
            session.done = True # Mark task as done if too many errors
            feedback_message += f"Too many errors ({session.error_count}/{MAX_ERRORS_ALLOWED}). Task failed."
        else:
            feedback_message += f"You have made {session.error_count} errors. {MAX_ERRORS_ALLOWED - session.error_count} attempts remaining before task failure."
            
        logger.error(f"QUERY_ERROR | Task: {session.task_id} | Error: {str(e)} | Query: {sql_query} | ErrorCount: {session.error_count}")
        return jsonify({
            "observation": {
                "task_id": session.task_id,
                "description": TASKS[session.task_id]["description"],
                "schema": SCHEMA,
                "columns": [],
                "rows": [],
                "row_count": 0,
                "feedback": feedback_message # Updated feedback
            },
            "reward": 0.0,
            "done": session.done, # Use updated session.done
            "info": {
                "steps": session.step_count,
                "max_steps": session.max_steps,
                "message": feedback_message # Updated message
            }
        }), 200

@app.route("/state", methods=["GET"])
def state():
    """
    Return current environment state.
    """
    return jsonify({
        "task_id": session.task_id,
        "step_count": session.step_count,
        "total_reward": session.total_reward,
        "max_steps": session.max_steps,
        "done": session.done,
        "last_query": session.last_query,
        "last_score": session.last_score
    })

@app.route("/tasks", methods=["GET"])
def tasks():
    """
    List all available tasks with metadata.
    """
    return jsonify({
        "tasks": [
            {
                "id": tid,
                "title": t["title"],
                "description": t["description"],
                "difficulty": t["difficulty"],
                "max_steps": t["max_steps"],
                "real_world_context": t.get("real_world_context", "")
            }
            for tid, t in TASKS.items()
        ]
    })

@app.route("/health", methods=["GET"])
def health():
    """
    Health check endpoint.
    """
    return jsonify({
        "status": "ok",
        "service": "sql-optimizer",
        "version": "1.0.0",
        "openenv_compliant": True
    })

@app.route("/debug/tasks-count", methods=["GET"])
def debug_tasks_count():
    """Debug endpoint to check TASKS dictionary"""
    return jsonify({
        "tasks_count": len(TASKS),
        "task_ids": list(TASKS.keys())[:10],  # First 10 for brevity
        "first_task_title": TASKS.get("task_1", {}).get("title", "N/A"),
        "last_task_title": TASKS.get("task_50", {}).get("title", "N/A")
    })

@app.route("/validate", methods=["GET"])
def validate():
    """
    OpenEnv validation endpoint.
    Returns validation status for the environment.
    """
    return jsonify({
        "valid": True,
        "endpoints": ["/reset", "/step", "/state", "/tasks", "/health"],
        "tasks_count": len(TASKS),
        "schemas": list(SCHEMA.keys()),
        "message": "Environment is OpenEnv compliant."
    })

# ============================================================================
# WEB UI ENDPOINTS
# ============================================================================

@app.route("/")
def index():
    return render_template("index.html", tasks=TASKS, schema=SCHEMA)

@app.route("/api/hint/<tid>")
def get_hint(tid):
    task = TASKS.get(tid, {})
    hints = {
        "task_1": ["Use WHERE clause to filter.", "Add department = 'Engineering'.", "Add salary > 80000.", "Use ORDER BY hire_date."],
        "task_2": ["Join customers and orders.", "Use SUM(total_amount).", "Filter WHERE status = 'Completed'.", "GROUP BY region."],
        "task_3": ["Join products and order_items.", "Use explicit columns (no SELECT *).", "SUM quantity with GROUP BY.", "ORDER BY sold DESC LIMIT 3."],
        "task_4": ["Use a CTE (WITH clause).", "Calculate customer totals.", "Filter completed orders.", "ORDER BY total DESC LIMIT 2."]
    }
    return jsonify({"hint": task.get("hint", ""), "levels": hints.get(tid, ["Think about the requirements."])})

@app.route("/api/answer/<tid>")
def get_answer(tid):
    task = TASKS.get(tid, {})
    return jsonify({"answer": task.get("answer", "SELECT 1;")})

@app.route("/api/schema")
def get_schema():
    return jsonify(SCHEMA)

@app.route("/api/ai-solve/<tid>")
def ai_solve(tid):
    task = TASKS.get(tid, {})
    return jsonify({
        "task_id": tid,
        "task_title": task.get("title", ""),
        "query": task.get("answer", ""),
        "explanation": task.get("real_world_context", ""),
        "expected_score": 1.0
    })

@app.route("/api/stats")
def get_stats():
    try:
        with LOCK:
            cur = session.db_conn.cursor()
            cur.execute("SELECT SUM(total_amount) FROM orders WHERE status='Completed'")
            rev = cur.fetchone()[0] or 0
            cur.execute("SELECT COUNT(*) FROM orders WHERE status='Completed'")
            orders = cur.fetchone()[0] or 0
            return jsonify({"total_revenue": rev, "completed_orders": orders})
    except:
        return jsonify({"total_revenue": 0, "completed_orders": 0})

# ============================================================================
# AI-POWERED FEATURES - Unique Selling Points
# ============================================================================

@app.route("/api/explain-query", methods=["POST"])
def explain_query():
    """
    AI-powered query explanation.
    Explains what a SQL query does in plain English.
    """
    data = request.get_json() or {}
    query = data.get("query", "").strip().lower()
    
    explanations = []
    
    if "select" in query:
        explanations.append("This query RETRIEVES data from the database")
    
    if "join" in query:
        if "inner join" in query:
            explanations.append("INNER JOIN combines rows from multiple tables where there are matching values")
        elif "left join" in query:
            explanations.append("LEFT JOIN returns all rows from the left table and matched rows from the right")
        elif "right join" in query:
            explanations.append("RIGHT JOIN returns all rows from the right table and matched rows from the left")
    
    if "where" in query:
        explanations.append("WHERE clause FILTERS rows based on conditions")
        
    if "group by" in query:
        explanations.append("GROUP BY groups rows with the same values into summary rows")
        
    if "order by" in query:
        explanations.append("ORDER BY sorts the results by specified columns")
        if "desc" in query:
            explanations.append("DESC specifies descending (highest to lowest) order")
        if "asc" in query:
            explanations.append("ASC specifies ascending (lowest to highest) order")
            
    if "sum(" in query:
        explanations.append("SUM() calculates the total of a numeric column")
    if "count(" in query:
        explanations.append("COUNT() counts the number of rows")
    if "avg(" in query:
        explanations.append("AVG() calculates the average value of a column")
    if "max(" in query:
        explanations.append("MAX() finds the maximum value")
    if "min(" in query:
        explanations.append("MIN() finds the minimum value")
        
    if "limit" in query:
        explanations.append("LIMIT restricts the number of results returned")
        
    if "with" in query or "as (" in query:
        explanations.append("CTE (Common Table Expression) defines temporary named result sets")
        
    if "distinct" in query:
        explanations.append("DISTINCT removes duplicate values from results")
    
    if "having" in query:
        explanations.append("HAVING filters groups after GROUP BY aggregation")
    
    if not explanations:
        explanations.append("This query retrieves data based on the specified conditions")
    
    return jsonify({
        "query": data.get("query", ""),
        "explanation": explanations,
        "complexity": "Advanced" if len(explanations) > 3 else "Simple",
        "ai_powered": True
    })

@app.route("/api/analyze-error", methods=["POST"])
def analyze_error():
    """
    AI-powered SQL error analysis.
    Explains common SQL errors and how to fix them.
    """
    data = request.get_json() or {}
    error_msg = data.get("error", "").lower()
    
    error_solutions = []
    
    if "syntax error" in error_msg:
        error_solutions.append({
            "error": "SQL Syntax Error",
            "cause": "Incorrect SQL syntax - missing quotes, parentheses, or keywords",
            "solution": "Check for matching quotes around strings and parentheses",
            "example": "Use 'value' not \"value\" for strings"
        })
    
    if "no such table" in error_msg:
        error_solutions.append({
            "error": "Table Not Found",
            "cause": "The table name doesn't exist in the database",
            "solution": "Check spelling or use available tables: employees, customers, orders, products, order_items",
            "example": "FROM employees (not FROM employee)"
        })
    
    if "no such column" in error_msg:
        error_solutions.append({
            "error": "Column Not Found",
            "cause": "The column name doesn't exist in the specified table",
            "solution": "Verify column names match the schema",
            "example": "Check column name spelling in the table"
        })
    
    if "ambiguous" in error_msg:
        error_solutions.append({
            "error": "Ambiguous Column Name",
            "cause": "Column exists in multiple tables but not qualified with table name",
            "solution": "Use table alias or full table name: e.g., employees.name",
            "example": "SELECT employees.name FROM employees JOIN orders"
        })
    
    if "aggregate" in error_msg or "group by" in error_msg:
        error_solutions.append({
            "error": "Aggregate Error",
            "cause": "Columns not in GROUP BY clause are used with aggregate functions",
            "solution": "Either add column to GROUP BY or use aggregate function",
            "example": "SELECT name, SUM(amount) FROM sales GROUP BY name"
        })
    
    if not error_solutions:
        error_solutions.append({
            "error": "Unknown Error",
            "cause": "The error message was not recognized",
            "solution": "Review your SQL query for common issues",
            "example": "Ensure proper syntax and table/column names"
        })
    
    return jsonify({
        "error": data.get("error", ""),
        "analysis": error_solutions,
        "ai_powered": True
    })

@app.route("/api/suggest-queries", methods=["POST"])
def suggest_queries():
    """
    AI-powered query suggestions based on schema analysis.
    Suggests useful queries users might want to try.
    """
    data = request.get_json() or {}
    table = data.get("table", "")
    
    suggestions = {
        "employees": [
            {"query": "SELECT * FROM employees;", "description": "View all employees", "difficulty": "Beginner"},
            {"query": "SELECT department, COUNT(*) as count FROM employees GROUP BY department;", "description": "Count by department", "difficulty": "Beginner"},
            {"query": "SELECT * FROM employees WHERE salary > (SELECT AVG(salary) FROM employees);", "description": "Above-average earners", "difficulty": "Intermediate"},
            {"query": "SELECT department, AVG(salary) as avg_salary FROM employees GROUP BY department ORDER BY avg_salary DESC;", "description": "Avg salary ranking", "difficulty": "Intermediate"},
            {"query": "SELECT * FROM employees ORDER BY hire_date DESC LIMIT 5;", "description": "Recent hires", "difficulty": "Beginner"},
            {"query": "SELECT name, salary, CASE WHEN salary > 90000 THEN 'High' WHEN salary > 70000 THEN 'Medium' ELSE 'Low' END as band FROM employees;", "description": "Salary banding", "difficulty": "Advanced"},
            {"query": "SELECT department, MAX(salary) as max_sal, MIN(salary) as min_sal FROM employees GROUP BY department;", "description": "Salary range by dept", "difficulty": "Intermediate"},
            {"query": "SELECT * FROM employees WHERE name LIKE 'A%';", "description": "Names starting with A", "difficulty": "Beginner"},
            {"query": "WITH avg_sal AS (SELECT AVG(salary) as avg FROM employees) SELECT name, salary FROM employees e, avg_sal a WHERE e.salary > a.avg;", "description": "CTE above-average", "difficulty": "Advanced"},
            {"query": "SELECT department, SUM(salary) as total_payroll FROM employees GROUP BY department HAVING SUM(salary) > 300000;", "description": "High payroll depts", "difficulty": "Intermediate"}
        ],
        "customers": [
            {"query": "SELECT region, COUNT(*) as count FROM customers GROUP BY region;", "description": "Region distribution", "difficulty": "Beginner"},
            {"query": "SELECT * FROM customers WHERE region = 'North';", "description": "North region customers", "difficulty": "Beginner"},
            {"query": "SELECT c.name, SUM(o.total_amount) as total FROM customers c JOIN orders o ON c.id = o.customer_id GROUP BY c.name;", "description": "Customer value", "difficulty": "Intermediate"},
            {"query": "SELECT c.name, COUNT(o.id) as order_count FROM customers c LEFT JOIN orders o ON c.id = o.customer_id GROUP BY c.name;", "description": "Orders per customer", "difficulty": "Intermediate"},
            {"query": "SELECT region, COUNT(DISTINCT name) as unique_customers FROM customers GROUP BY region;", "description": "Unique customers by region", "difficulty": "Beginner"},
            {"query": "SELECT name, region FROM customers WHERE name LIKE '%Corp%' OR name LIKE '%Tech%';", "description": "Search patterns", "difficulty": "Beginner"},
            {"query": "WITH customer_stats AS (SELECT customer_id, SUM(total_amount) as total FROM orders GROUP BY customer_id) SELECT c.name, cs.total FROM customers c JOIN customer_stats cs ON c.id = cs.customer_id ORDER BY cs.total DESC LIMIT 5;", "description": "Top 5 by spend", "difficulty": "Advanced"},
            {"query": "SELECT c.name, COALESCE(SUM(o.total_amount), 0) as revenue FROM customers c LEFT JOIN orders o ON c.id = o.customer_id GROUP BY c.name;", "description": "All customers with revenue", "difficulty": "Intermediate"}
        ],
        "orders": [
            {"query": "SELECT status, COUNT(*) as count FROM orders GROUP BY status;", "description": "Order status breakdown", "difficulty": "Beginner"},
            {"query": "SELECT * FROM orders WHERE total_amount > (SELECT AVG(total_amount) FROM orders);", "description": "Above-average orders", "difficulty": "Intermediate"},
            {"query": "SELECT status, SUM(total_amount) as revenue FROM orders WHERE status = 'Completed' GROUP BY status;", "description": "Completed revenue", "difficulty": "Beginner"},
            {"query": "SELECT DATE(date) as day, COUNT(*) as orders FROM orders GROUP BY DATE(date) ORDER BY day;", "description": "Orders by day", "difficulty": "Intermediate"},
            {"query": "SELECT * FROM orders WHERE date BETWEEN '2023-10-01' AND '2023-10-31';", "description": "October orders", "difficulty": "Beginner"},
            {"query": "SELECT customer_id, COUNT(*) as order_count, SUM(total_amount) as total FROM orders GROUP BY customer_id HAVING COUNT(*) > 1;", "description": "Repeat customers", "difficulty": "Intermediate"},
            {"query": "WITH monthly AS (SELECT strftime('%Y-%m', date) as month, SUM(total_amount) as revenue FROM orders WHERE status = 'Completed' GROUP BY month) SELECT month, revenue, LAG(revenue) OVER (ORDER BY month) as prev FROM monthly;", "description": "Month-over-month", "difficulty": "Advanced"},
            {"query": "SELECT status, AVG(total_amount) as avg_order FROM orders GROUP BY status;", "description": "Avg by status", "difficulty": "Beginner"}
        ],
        "products": [
            {"query": "SELECT category, COUNT(*) as count FROM products GROUP BY category;", "description": "Products by category", "difficulty": "Beginner"},
            {"query": "SELECT * FROM products WHERE stock < 50 ORDER BY stock ASC;", "description": "Low stock items", "difficulty": "Beginner"},
            {"query": "SELECT category, AVG(price) as avg_price FROM products GROUP BY category;", "description": "Avg price by category", "difficulty": "Beginner"},
            {"query": "SELECT * FROM products WHERE price > (SELECT AVG(price) FROM products);", "description": "Above-avg priced", "difficulty": "Intermediate"},
            {"query": "SELECT name, price * stock as inventory_value FROM products ORDER BY inventory_value DESC;", "description": "Inventory value", "difficulty": "Intermediate"},
            {"query": "SELECT category, SUM(stock) as total_stock FROM products GROUP BY category ORDER BY total_stock DESC;", "description": "Stock by category", "difficulty": "Beginner"},
            {"query": "SELECT name, category, price FROM products WHERE price BETWEEN 100 AND 500 ORDER BY price;", "description": "Mid-range products", "difficulty": "Beginner"},
            {"query": "SELECT p.name, p.price, p.stock, CASE WHEN p.stock < 30 THEN 'Critical' WHEN p.stock < 50 THEN 'Low' ELSE 'OK' END as stock_status FROM products p;", "description": "Stock status", "difficulty": "Intermediate"}
        ],
        "order_items": [
            {"query": "SELECT product_id, SUM(quantity) as total_sold FROM order_items GROUP BY product_id ORDER BY total_sold DESC;", "description": "Best-selling products", "difficulty": "Beginner"},
            {"query": "SELECT oi.product_id, p.name, SUM(oi.quantity) as sold FROM order_items oi JOIN products p ON oi.product_id = p.id GROUP BY oi.product_id;", "description": "Sales with names", "difficulty": "Intermediate"},
            {"query": "SELECT order_id, SUM(quantity) as items FROM order_items GROUP BY order_id;", "description": "Items per order", "difficulty": "Beginner"},
            {"query": "SELECT p.category, SUM(oi.quantity) as total_sold FROM order_items oi JOIN products p ON oi.product_id = p.id GROUP BY p.category;", "description": "Sales by category", "difficulty": "Intermediate"},
            {"query": "SELECT product_id, AVG(quantity) as avg_quantity FROM order_items GROUP BY product_id HAVING AVG(quantity) > 2;", "description": "High-avg quantity", "difficulty": "Intermediate"},
            {"query": "WITH product_revenue AS (SELECT product_id, SUM(quantity * (SELECT price FROM products WHERE id = order_items.product_id)) as revenue FROM order_items GROUP BY product_id) SELECT product_id, revenue FROM product_revenue ORDER BY revenue DESC LIMIT 5;", "description": "Top revenue products", "difficulty": "Advanced"},
            {"query": "SELECT oi.order_id, COUNT(DISTINCT oi.product_id) as unique_products FROM order_items oi GROUP BY oi.order_id;", "description": "Products per order", "difficulty": "Beginner"}
        ],
        "complex": [
            {"query": "SELECT c.name, COUNT(o.id) as orders, SUM(o.total_amount) as revenue FROM customers c JOIN orders o ON c.id = o.customer_id WHERE o.status = 'Completed' GROUP BY c.id ORDER BY revenue DESC LIMIT 5;", "description": "Top customers", "difficulty": "Advanced"},
            {"query": "SELECT p.name, SUM(oi.quantity) as sold, SUM(oi.quantity * p.price) as revenue FROM products p JOIN order_items oi ON p.id = oi.product_id JOIN orders o ON oi.order_id = o.id WHERE o.status = 'Completed' GROUP BY p.id ORDER BY revenue DESC LIMIT 3;", "description": "Top products by revenue", "difficulty": "Advanced"},
            {"query": "SELECT e.department, AVG(e.salary) as avg_sal, COUNT(*) as headcount FROM employees e GROUP BY e.department HAVING AVG(e.salary) > (SELECT AVG(salary) FROM employees);", "description": "Above-avg paying depts", "difficulty": "Advanced"},
            {"query": "WITH monthly_revenue AS (SELECT strftime('%Y-%m', o.date) as month, c.region, SUM(o.total_amount) as revenue FROM orders o JOIN customers c ON o.customer_id = c.id WHERE o.status = 'Completed' GROUP BY month, c.region) SELECT month, region, revenue FROM monthly_revenue ORDER BY month, revenue DESC;", "description": "Revenue by region/month", "difficulty": "Advanced"},
            {"query": "SELECT c.region, COUNT(DISTINCT c.id) as customers, SUM(o.total_amount) as revenue FROM customers c JOIN orders o ON c.id = o.customer_id WHERE o.status = 'Completed' GROUP BY c.region ORDER BY revenue DESC;", "description": "Region performance", "difficulty": "Intermediate"}
        ]
    }
    
    if table and table in suggestions:
        return jsonify({
            "table": table,
            "suggestions": suggestions.get(table, []),
            "ai_powered": True
        })
    
    all_suggestions = []
    for table_sugs in suggestions.values():
        all_suggestions.extend(table_sugs)
    
    return jsonify({
        "table": "all",
        "suggestions": all_suggestions,
        "total_queries": len(all_suggestions),
        "ai_powered": True
    })

@app.route("/api/learning-path", methods=["GET"])
def learning_path():
    """
    AI-powered personalized learning recommendations.
    Suggests the best learning path based on difficulty progression.
    """
    return jsonify({
        "learning_path": [
            {
                "step": 1,
                "task_id": "task_1",
                "title": "Start with SQL Basics",
                "description": "Learn WHERE clauses, filtering, and simple SELECT statements",
                "concepts": ["SELECT", "WHERE", "ORDER BY", "comparison operators"],
                "difficulty": "Easy",
                "estimated_time": "10-15 minutes"
            },
            {
                "step": 2,
                "task_id": "task_2",
                "title": "Master JOINs and Aggregations",
                "description": "Combine tables and calculate totals with JOIN and GROUP BY",
                "concepts": ["JOIN", "INNER JOIN", "GROUP BY", "SUM", "COUNT"],
                "difficulty": "Medium",
                "estimated_time": "15-20 minutes",
                "prerequisite": "task_1"
            },
            {
                "step": 3,
                "task_id": "task_3",
                "title": "Advanced Filtering and Limits",
                "description": "Learn advanced filtering, explicit columns, and result limiting",
                "concepts": ["Explicit columns", "LIMIT", "ORDER BY DESC", "multi-table JOIN"],
                "difficulty": "Hard",
                "estimated_time": "20-25 minutes",
                "prerequisite": "task_2"
            },
            {
                "step": 4,
                "task_id": "task_4",
                "title": "Master CTEs and Subqueries",
                "description": "Write complex queries using Common Table Expressions",
                "concepts": ["WITH clause", "CTE", "subquery", "CASE statements"],
                "difficulty": "Expert",
                "estimated_time": "25-30 minutes",
                "prerequisite": "task_3"
            }
        ],
        "total_time": "70-90 minutes",
        "ai_powered": True
    })

@app.route("/api/optimize-query", methods=["POST"])
def optimize_query():
    """
    AI-powered query optimization suggestions.
    Suggests ways to improve query performance and readability.
    """
    data = request.get_json() or {}
    query = data.get("query", "").lower()
    
    suggestions = []
    
    if "select *" in query:
        suggestions.append({
            "issue": "Using SELECT *",
            "problem": "Selects all columns, which may include unnecessary data",
            "suggestion": "Specify only the columns you need",
            "example": "SELECT name, salary FROM employees"
        })
    
    if query.count("join") > 2:
        suggestions.append({
            "issue": "Multiple JOINs detected",
            "problem": "Complex joins can be slow and hard to debug",
            "suggestion": "Consider using CTEs to break down the query",
            "example": "WITH step1 AS (...) SELECT * FROM step1 JOIN step2"
        })
    
    if "or" in query and query.count("or") > 2:
        suggestions.append({
            "issue": "Multiple OR conditions",
            "problem": "OR conditions can be slow and hard to read",
            "suggestion": "Consider using IN() or UNION for better performance",
            "example": "WHERE status IN ('Completed', 'Pending')"
        })
    
    if not query.startswith("select"):
        suggestions.append({
            "issue": "Query doesn't start with SELECT",
            "problem": "Non-standard query structure",
            "suggestion": "Ensure proper SQL syntax",
            "example": "Start with SELECT column_name FROM table"
        })
    
    if "like '%" in query or 'like "%' in query:
        suggestions.append({
            "issue": "Leading wildcard in LIKE",
            "problem": "LIKE '%value' prevents index usage",
            "suggestion": "If possible, use prefix wildcards only: LIKE 'value%'",
            "example": "LIKE 'John%' (can use index) vs LIKE '%ohn%' (full scan)"
        })
    
    if suggestions:
        suggestions.append({
            "issue": "General Performance Tip",
            "problem": "-",
            "suggestion": "Always filter with WHERE before JOIN to reduce rows early",
            "example": "SELECT ... FROM big_table WHERE filter_condition JOIN ..."
        })
    else:
        suggestions.append({
            "issue": "Query looks good!",
            "problem": "No major optimization issues detected",
            "suggestion": "Your query follows SQL best practices",
            "example": "Continue writing clean, readable SQL"
        })
    
    return jsonify({
        "original_query": data.get("query", ""),
        "optimizations": suggestions,
        "ai_powered": True
    })

@app.route("/api/ai-tutor", methods=["POST"])
def ai_tutor():
    """
    Interactive AI SQL tutor.
    Provides conversational help for SQL learning.
    """
    data = request.get_json() or {}
    message = data.get("message", "").lower()
    
    responses = []
    
    # Keyword-based responses for SQL tutoring
    keywords = {
        "join": {
            "topic": "JOIN",
            "explanation": "JOIN combines rows from two or more tables based on a related column.",
            "types": [
                "INNER JOIN: Returns rows with matches in both tables",
                "LEFT JOIN: Returns all rows from left table + matches from right",
                "RIGHT JOIN: Returns all rows from right table + matches from left",
                "FULL JOIN: Returns all rows when there's a match in either table"
            ],
            "example": "SELECT * FROM customers c JOIN orders o ON c.id = o.customer_id"
        },
        "where": {
            "topic": "WHERE",
            "explanation": "WHERE filters rows based on conditions before grouping.",
            "tips": [
                "Use AND for multiple conditions that must ALL be true",
                "Use OR for conditions where ANY can be true",
                "Use NOT to negate a condition",
                "Comparison operators: =, <>, <, >, <=, >="
            ],
            "example": "WHERE salary > 50000 AND department = 'Engineering'"
        },
        "group by": {
            "topic": "GROUP BY",
            "explanation": "GROUP BY groups rows with the same values into summary rows.",
            "rules": [
                "All non-aggregated columns in SELECT must be in GROUP BY",
                "Use HAVING to filter groups (WHERE filters rows)",
                "Often used with: COUNT(), SUM(), AVG(), MIN(), MAX()"
            ],
            "example": "SELECT department, COUNT(*) FROM employees GROUP BY department"
        },
        "select": {
            "topic": "SELECT",
            "explanation": "SELECT retrieves data from the database.",
            "syntax": "SELECT column1, column2 FROM table_name WHERE condition",
            "tips": [
                "Use DISTINCT to remove duplicates",
                "Use aliases (AS) for readable column names",
                "Use * to select all columns (not recommended for production)"
            ]
        },
        "order by": {
            "topic": "ORDER BY",
            "explanation": "ORDER BY sorts the result set by one or more columns.",
            "options": [
                "ASC: Ascending order (default, A-Z, 1-9)",
                "DESC: Descending order (Z-A, 9-1)",
                "Can order by multiple columns: ORDER BY col1 ASC, col2 DESC"
            ],
            "example": "ORDER BY salary DESC, hire_date ASC"
        },
        "limit": {
            "topic": "LIMIT",
            "explanation": "LIMIT restricts the number of rows returned.",
            "usage": "LIMIT number or LIMIT offset, count",
            "example": "LIMIT 10 (first 10) or LIMIT 5, 10 (skip 5, take 10)"
        },
        "cte": {
            "topic": "Common Table Expression (CTE)",
            "explanation": "CTE (WITH clause) defines temporary named result sets.",
            "benefits": [
                "Makes complex queries more readable",
                "Can reference itself (recursive CTE)",
                "Breaks down multi-step calculations"
            ],
            "example": "WITH high_earners AS (SELECT * FROM employees WHERE salary > 80000) SELECT * FROM high_earners"
        },
        "subquery": {
            "topic": "Subquery",
            "explanation": "A subquery is a query nested inside another query.",
            "types": [
                "Scalar subquery: Returns single value",
                "Table subquery: Returns result set",
                "Correlated subquery: References outer query"
            ],
            "example": "SELECT * FROM employees WHERE salary > (SELECT AVG(salary) FROM employees)"
        },
        "aggregate": {
            "topic": "Aggregate Functions",
            "functions": [
                "COUNT(): Count rows",
                "SUM(): Add values",
                "AVG(): Calculate average",
                "MIN(): Find minimum",
                "MAX(): Find maximum"
            ],
            "example": "SELECT COUNT(*), SUM(salary), AVG(salary) FROM employees"
        }
    }
    
    for keyword, info in keywords.items():
        if keyword in message:
            responses.append(info)
            break
    
    if not responses:
        responses.append({
            "topic": "SQL General Help",
            "explanation": "SQL (Structured Query Language) is used to manage and manipulate databases.",
            "available_topics": list(keywords.keys()),
            "try_asking": "Try asking about: JOIN, WHERE, GROUP BY, SELECT, ORDER BY, LIMIT, CTE, subquery, or aggregate functions"
        })
    
    return jsonify({
        "message": data.get("message", ""),
        "tutor_response": responses,
        "ai_powered": True
    })

@app.route("/api/query-suggestions", methods=["GET"])
def get_query_suggestions():
    """
    Get categorized SQL query suggestions for AI training.
    Returns 50+ query examples across different SQL concepts.
    """
    category = request.args.get("category", "all")
    
    if category == "all":
        all_queries = []
        for cat_queries in QUERY_SUGGESTIONS.values():
            all_queries.extend(cat_queries)
        return jsonify({
            "total_queries": len(all_queries),
            "categories": list(QUERY_SUGGESTIONS.keys()),
            "queries_by_category": QUERY_SUGGESTIONS,
            "all_queries": all_queries
        })
    elif category in QUERY_SUGGESTIONS:
        return jsonify({
            "category": category,
            "queries": QUERY_SUGGESTIONS[category],
            "count": len(QUERY_SUGGESTIONS[category])
        })
    else:
        return jsonify({"error": f"Unknown category: {category}. Available: {list(QUERY_SUGGESTIONS.keys())}"}), 400

@app.route("/api/random-query", methods=["GET"])
def get_random_query():
    """
    Generate a random SQL query for AI training.
    Supports different difficulty levels.
    """
    difficulty = request.args.get("difficulty", "level_1")
    table = request.args.get("table", None)
    
    if difficulty not in COMPLEXITY_LEVELS:
        return jsonify({
            "error": f"Unknown difficulty: {difficulty}",
            "available_levels": list(COMPLEXITY_LEVELS.keys())
        }), 400
    
    query = generate_random_query(difficulty, table)
    complexity = COMPLEXITY_LEVELS[difficulty]
    
    return jsonify({
        "query": query,
        "difficulty": difficulty,
        "complexity_info": complexity,
        "table_used": table or "random",
        "ai_powered": False
    })

@app.route("/api/complexity-levels", methods=["GET"])
def get_complexity_levels():
    """
    Get all SQL complexity levels for training progression.
    """
    return jsonify({
        "complexity_levels": COMPLEXITY_LEVELS,
        "count": len(COMPLEXITY_LEVELS)
    })

@app.route("/api/training-generator", methods=["POST"])
def generate_training_queries():
    """
    Generate multiple random queries for AI training.
    Returns a batch of queries at specified difficulty levels.
    """
    data = request.json or {}
    count = min(data.get("count", 10), 50)
    difficulties = data.get("difficulties", ["level_1", "level_2", "level_3", "level_4"])
    
    queries = []
    for i in range(count):
        difficulty = difficulties[i % len(difficulties)]
        query = generate_random_query(difficulty)
        queries.append({
            "id": i + 1,
            "query": query,
            "difficulty": difficulty,
            "complexity": COMPLEXITY_LEVELS[difficulty]
        })
    
    return jsonify({
        "total_queries": len(queries),
        "queries": queries,
        "training_mode": True
    })

@app.route("/api/tasks-by-difficulty/<difficulty>", methods=["GET"])
def get_tasks_by_difficulty(difficulty):
    """
    Get all tasks filtered by difficulty level.
    """
    difficulty_map = {
        "easy": "Easy",
        "medium": "Medium", 
        "hard": "Hard",
        "expert": "Expert"
    }
    
    diff_name = difficulty_map.get(difficulty.lower())
    if not diff_name:
        return jsonify({
            "error": f"Unknown difficulty: {difficulty}",
            "available": list(difficulty_map.keys())
        }), 400
    
    tasks = [
        {k: v for k, v in task.items() if k != "answer"}
        for task_id, task in TASKS.items()
        if task.get("difficulty") == diff_name
    ]
    
    return jsonify({
        "difficulty": diff_name,
        "tasks": tasks,
        "count": len(tasks)
    })

@app.route("/api/training-stats", methods=["GET"])
def get_training_stats():
    """
    Get comprehensive training statistics.
    """
    tasks_by_difficulty = {}
    for task_id, task in TASKS.items():
        diff = task.get("difficulty", "Unknown")
        if diff not in tasks_by_difficulty:
            tasks_by_difficulty[diff] = []
        tasks_by_difficulty[diff].append(task_id)
    
    return jsonify({
        "total_tasks": len(TASKS),
        "total_query_suggestions": sum(len(q) for q in QUERY_SUGGESTIONS.values()),
        "complexity_levels": len(COMPLEXITY_LEVELS),
        "tasks_by_difficulty": {k: len(v) for k, v in tasks_by_difficulty.items()},
        "query_categories": len(QUERY_SUGGESTIONS),
        "schema_tables": len(SCHEMA),
        "training_ready": True
    })

if __name__ == "__main__":
    session.db_conn = create_db()
    port = int(os.environ.get("PORT", 7860))
    app.run(host="0.0.0.0", port=port, debug=False)
