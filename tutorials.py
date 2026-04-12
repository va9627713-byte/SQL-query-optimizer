TUTORIALS = {
    "tutorial_1": {
        "title": "SQL Basics: SELECT & WHERE",
        "description": "Learn to filter data using WHERE conditions",
        "steps": [
            {
                "instruction": "Select all employees from the Engineering department",
                "hint": "Use WHERE department = 'Engineering'",
                "answer": "SELECT * FROM employees WHERE department = 'Engineering';",
                "explanation": "The WHERE clause filters rows based on conditions. Use = for exact match."
            },
            {
                "instruction": "Find employees with salary over 70000",
                "hint": "Use WHERE salary > 70000",
                "answer": "SELECT * FROM employees WHERE salary > 70000;",
                "explanation": "Use comparison operators: >, <, >=, <=, =, <>"
            },
            {
                "instruction": "Find employees in Engineering earning over 80000",
                "hint": "Combine conditions with AND",
                "answer": "SELECT * FROM employees WHERE department = 'Engineering' AND salary > 80000;",
                "explanation": "AND combines multiple conditions - ALL must be true. OR if ANY condition can be true."
            }
        ],
        "xp_reward": 100
    },
    "tutorial_2": {
        "title": "Joins: Connecting Tables",
        "description": "Learn to combine data from multiple tables",
        "steps": [
            {
                "instruction": "Join customers with their orders",
                "hint": "Use INNER JOIN on customer_id",
                "answer": "SELECT * FROM customers c JOIN orders o ON c.id = o.customer_id;",
                "explanation": "JOIN combines rows from two tables based on matching values."
            },
            {
                "instruction": "Show customer names with order totals",
                "hint": "Use SUM and GROUP BY",
                "answer": "SELECT c.name, SUM(o.total_amount) FROM customers c JOIN orders o ON c.id = o.customer_id GROUP BY c.name;",
                "explanation": "GROUP BY groups rows for aggregate functions like SUM, COUNT, AVG."
            }
        ],
        "xp_reward": 150
    },
    "tutorial_3": {
        "title": "Subqueries: Queries within Queries",
        "description": "Master the art of nested queries",
        "steps": [
            {
                "instruction": "Find employees earning above average",
                "hint": "Use (SELECT AVG(salary) FROM employees) as subquery",
                "answer": "SELECT * FROM employees WHERE salary > (SELECT AVG(salary) FROM employees);",
                "explanation": "Subqueries let you use the result of one query inside another."
            },
            {
                "instruction": "Find customers who have placed orders",
                "hint": "Use IN with subquery",
                "answer": "SELECT * FROM customers WHERE id IN (SELECT DISTINCT customer_id FROM orders);",
                "explanation": "IN checks if a value exists in a list or subquery result."
            }
        ],
        "xp_reward": 200
    },
    "tutorial_4": {
        "title": "Aggregation: GROUP BY & HAVING",
        "description": "Learn to group and summarize data",
        "steps": [
            {
                "instruction": "Count employees in each department",
                "hint": "Use GROUP BY department",
                "answer": "SELECT department, COUNT(*) as count FROM employees GROUP BY department;",
                "explanation": "GROUP BY groups rows so you can count, sum, or average within each group."
            },
            {
                "instruction": "Find departments with more than 2 employees",
                "hint": "Use HAVING COUNT(*) > 2",
                "answer": "SELECT department, COUNT(*) as count FROM employees GROUP BY department HAVING COUNT(*) > 2;",
                "explanation": "HAVING filters groups after aggregation. WHERE filters rows before grouping."
            },
            {
                "instruction": "Calculate average salary by department",
                "hint": "Use AVG(salary) with GROUP BY",
                "answer": "SELECT department, AVG(salary) as avg_salary FROM employees GROUP BY department;",
                "explanation": "AVG calculates the mean value within each group."
            }
        ],
        "xp_reward": 175
    },
    "tutorial_5": {
        "title": "String Functions: Manipulating Text",
        "description": "Learn to work with text data",
        "steps": [
            {
                "instruction": "Convert employee names to uppercase",
                "hint": "Use UPPER() function",
                "answer": "SELECT UPPER(name) as name FROM employees;",
                "explanation": "UPPER() converts all characters to uppercase. LOWER() does the opposite."
            },
            {
                "instruction": "Get first 3 characters of employee names",
                "hint": "Use SUBSTR() function",
                "answer": "SELECT SUBSTR(name, 1, 3) as prefix FROM employees;",
                "explanation": "SUBSTR(string, start, length) extracts part of a string."
            },
            {
                "instruction": "Combine name and department",
                "hint": "Use || operator",
                "answer": "SELECT name || ' - ' || department as info FROM employees;",
                "explanation": "The || operator concatenates strings together."
            }
        ],
        "xp_reward": 125
    },
    "tutorial_6": {
        "title": "Date Functions: Working with Dates",
        "description": "Learn to extract and manipulate date data",
        "steps": [
            {
                "instruction": "Extract year from order dates",
                "hint": "Use strftime('%Y', date)",
                "answer": "SELECT strftime('%Y', date) as year, * FROM orders;",
                "explanation": "strftime extracts parts of dates - %Y for year, %m for month, %d for day."
            },
            {
                "instruction": "Find orders from October 2023",
                "hint": "Use BETWEEN with date range",
                "answer": "SELECT * FROM orders WHERE date BETWEEN '2023-10-01' AND '2023-10-31';",
                "explanation": "BETWEEN finds values within a range (inclusive on both ends)."
            },
            {
                "instruction": "Get today's date",
                "hint": "Use DATE('now')",
                "answer": "SELECT DATE('now') as today;",
                "explanation": "DATE('now') returns the current date."
            }
        ],
        "xp_reward": 150
    },
    "tutorial_7": {
        "title": "CTEs: Common Table Expressions",
        "description": "Learn to create reusable query blocks",
        "steps": [
            {
                "instruction": "Use CTE to find above-average earners",
                "hint": "Use WITH clause to create CTE",
                "answer": "WITH avg_sal AS (SELECT AVG(salary) as avg FROM employees) SELECT * FROM employees e, avg_sal WHERE e.salary > avg_sal.avg;",
                "explanation": "CTEs (WITH clause) create temporary named result sets you can reference later."
            },
            {
                "instruction": "Create CTE for department stats",
                "hint": "Calculate COUNT and AVG in CTE",
                "answer": "WITH dept AS (SELECT department, COUNT(*) as cnt, AVG(salary) as avg FROM employees GROUP BY department) SELECT * FROM dept;",
                "explanation": "CTEs make complex queries more readable by breaking them into steps."
            }
        ],
        "xp_reward": 200
    },
    "tutorial_8": {
        "title": "CASE Statements: Conditional Logic",
        "description": "Learn to add logic to your queries",
        "steps": [
            {
                "instruction": "Categorize employees by salary level",
                "hint": "Use CASE WHEN THEN END",
                "answer": "SELECT name, salary, CASE WHEN salary > 80000 THEN 'High' WHEN salary > 50000 THEN 'Medium' ELSE 'Low' END as level FROM employees;",
                "explanation": "CASE lets you add conditional logic, like IF-THEN-ELSE in programming."
            },
            {
                "instruction": "Label orders by amount",
                "hint": "Use multiple WHEN conditions",
                "answer": "SELECT id, total_amount, CASE WHEN total_amount > 1000 THEN 'Large' WHEN total_amount > 500 THEN 'Medium' ELSE 'Small' END as size FROM orders;",
                "explanation": "WHEN conditions are checked in order - first match wins."
            }
        ],
        "xp_reward": 150
    },
    "tutorial_9": {
        "title": "NULL Handling: Dealing with Empty Data",
        "description": "Learn to handle missing values",
        "steps": [
            {
                "instruction": "Replace NULL order amounts with 0",
                "hint": "Use COALESCE or IFNULL",
                "answer": "SELECT COALESCE(total_amount, 0) FROM orders;",
                "explanation": "COALESCE returns first non-NULL value in the list."
            },
            {
                "instruction": "Find employees without a manager",
                "hint": "Use IS NULL",
                "answer": "SELECT * FROM employees WHERE manager_id IS NULL;",
                "explanation": "Use IS NULL (not = NULL) to check for NULL values."
            }
        ],
        "xp_reward": 100
    },
    "tutorial_10": {
        "title": "Window Functions: Advanced Analytics",
        "description": "Learn to analyze data across rows",
        "steps": [
            {
                "instruction": "Rank employees by salary",
                "hint": "Use ROW_NUMBER() OVER()",
                "answer": "SELECT name, salary, ROW_NUMBER() OVER (ORDER BY salary DESC) as rank FROM employees;",
                "explanation": "Window functions compute values across sets of rows without collapsing them."
            },
            {
                "instruction": "Get previous employee salary",
                "hint": "Use LAG() function",
                "answer": "SELECT name, salary, LAG(salary) OVER (ORDER BY salary) as prev_salary FROM employees;",
                "explanation": "LAG gets value from previous row, LEAD gets from next row."
            }
        ],
        "xp_reward": 250
    }
}

def get_tutorials():
    """Return all available tutorials."""
    return TUTORIALS

def get_tutorial(tutorial_id):
    """Get a specific tutorial by ID."""
    return TUTORIALS.get(tutorial_id)

def get_tutorial_progress(user_id):
    """Get user's tutorial progress."""
    # Would connect to database in production
    return {
        "completed": [],
        "current": None,
        "total_xp": 0
    }

def complete_tutorial_step(user_id, tutorial_id, step_index, answer):
    """Check if step is complete and award XP."""
    tutorial = TUTORIALS.get(tutorial_id)
    if not tutorial:
        return {"success": False, "error": "Tutorial not found"}
    
    step = tutorial["steps"][step_index]
    is_correct = answer.strip().lower() == step["answer"].strip().lower()
    
    return {
        "success": is_correct,
        "explanation": step["explanation"] if is_correct else "Try again!",
        "xp_earned": tutorial["xp_reward"] // len(tutorial["steps"]) if is_correct else 0,
        "is_last_step": step_index == len(tutorial["steps"]) - 1,
        "next_step": step_index + 1 if is_correct and step_index < len(tutorial["steps"]) - 1 else None
    }