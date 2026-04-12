QUIZ_QUESTIONS = {
    "sql_basics": [
        {
            "question": "What does SQL stand for?",
            "options": ["Structured Query Language", "Simple Query Language", "Standard Query Language", "System Query Logic"],
            "answer_index": 0,
            "explanation": "SQL stands for Structured Query Language - a standard language for managing relational databases."
        },
        {
            "question": "Which SQL keyword is used to retrieve data from a database?",
            "options": ["INSERT", "SELECT", "UPDATE", "DELETE"],
            "answer_index": 1,
            "explanation": "SELECT is used to retrieve data. INSERT adds new data, UPDATE modifies existing data, and DELETE removes data."
        },
        {
            "question": "What does the WHERE clause do?",
            "options": ["Sorts results", "Filters rows", "Groups data", "Joins tables"],
            "answer_index": 1,
            "explanation": "WHERE filters rows based on specified conditions. It's used to narrow down results."
        },
        {
            "question": "Which function calculates the average value?",
            "options": ["SUM()", "COUNT()", "AVG()", "MAX()"],
            "answer_index": 2,
            "explanation": "AVG() calculates the average. SUM adds values, COUNT counts rows, MAX finds maximum."
        },
        {
            "question": "What does GROUP BY do?",
            "options": ["Filters rows", "Sorts data", "Groups rows for aggregation", "Joins tables"],
            "answer_index": 2,
            "explanation": "GROUP BY groups rows with the same values for aggregate functions like COUNT, SUM, AVG."
        },
        {
            "question": "Which JOIN returns only matching rows from both tables?",
            "options": ["LEFT JOIN", "RIGHT JOIN", "INNER JOIN", "FULL JOIN"],
            "answer_index": 2,
            "explanation": "INNER JOIN returns only rows with matches in both tables."
        },
        {
            "question": "What is the purpose of ORDER BY?",
            "options": ["Filter data", "Sort results", "Group data", "Join tables"],
            "answer_index": 1,
            "explanation": "ORDER BY sorts the result set by one or more columns, either ascending (ASC) or descending (DESC)."
        },
        {
            "question": "What does LIMIT do?",
            "options": ["Limits columns", "Limits rows returned", "Limits table size", "Limits permissions"],
            "answer_index": 1,
            "explanation": "LIMIT restricts the number of rows returned in the result set."
        },
        {
            "question": "Which operator is used for pattern matching?",
            "options": ["LIKE", "IN", "BETWEEN", "EXISTS"],
            "answer_index": 0,
            "explanation": "LIKE is used for pattern matching with wildcards (%) for any characters and (_) for single character."
        },
        {
            "question": "What does DISTINCT do?",
            "options": ["Limits results", "Removes duplicates", "Sorts results", "Joins tables"],
            "answer_index": 1,
            "explanation": "DISTINCT removes duplicate values from query results."
        }
    ],
    "intermediate": [
        {
            "question": "What is a subquery?",
            "options": ["A query inside another query", "A join operation", "A table alias", "A database view"],
            "answer_index": 0,
            "explanation": "A subquery is a query nested inside another query, often used in WHERE or FROM clauses."
        },
        {
            "question": "Which clause filters groups AFTER aggregation?",
            "options": ["WHERE", "HAVING", "GROUP BY", "ORDER BY"],
            "answer_index": 1,
            "explanation": "HAVING filters groups after GROUP BY aggregation. WHERE filters before grouping."
        },
        {
            "question": "What does COALESCE do?",
            "options": ["Joins tables", "Returns first non-NULL value", "Counts rows", "Groups data"],
            "answer_index": 1,
            "explanation": "COALESCE returns the first non-NULL value from a list of arguments."
        },
        {
            "question": "Which is used to create temporary named results?",
            "options": ["Subquery", "CTE", "View", "Trigger"],
            "answer_index": 1,
            "explanation": "CTE (Common Table Expression) creates temporary named result sets with the WITH clause."
        },
        {
            "question": "What is the difference between WHERE and HAVING?",
            "options": ["No difference", "WHERE filters before GROUP BY, HAVING after", "HAVING is faster", "WHERE cannot use aggregates"],
            "answer_index": 1,
            "explanation": "WHERE filters rows before grouping, HAVING filters groups after GROUP BY."
        },
        {
            "question": "Which JOIN includes all rows from the left table?",
            "options": ["INNER JOIN", "RIGHT JOIN", "LEFT JOIN", "CROSS JOIN"],
            "answer_index": 2,
            "explanation": "LEFT JOIN returns all rows from the left table and matched rows from the right table."
        },
        {
            "question": "What does COUNT(DISTINCT column) do?",
            "options": ["Counts all rows", "Counts unique non-null values", "Counts null values", "Counts duplicates"],
            "answer_index": 1,
            "explanation": "COUNT(DISTINCT column) counts the number of unique non-null values in the column."
        },
        {
            "question": "What is the purpose of AS keyword in SQL?",
            "options": ["Alias for tables/columns", "Assert condition", "Assign variable", "Aggregate sum"],
            "answer_index": 0,
            "explanation": "AS creates aliases for tables or columns to make results more readable."
        },
        {
            "question": "Which clause is used to combine results of multiple SELECT statements?",
            "options": ["JOIN", "UNION", "MERGE", "APPEND"],
            "answer_index": 1,
            "explanation": "UNION combines results of multiple SELECT statements, removing duplicates by default."
        },
        {
            "question": "What does BETWEEN operator do?",
            "options": ["Matches multiple values", "Matches a range (inclusive)", "Matches pattern", "Matches null"],
            "answer_index": 1,
            "explanation": "BETWEEN matches values within a range (inclusive), equivalent to >= AND <=."
        }
    ],
    "advanced": [
        {
            "question": "What does ROW_NUMBER() do?",
            "options": ["Counts rows", "Ranks rows with sequential numbers", "Finds maximum", "Groups data"],
            "answer_index": 1,
            "explanation": "ROW_NUMBER() assigns sequential numbers to rows in the result set."
        },
        {
            "question": "What is a correlated subquery?",
            "options": ["Independent subquery", "References outer query", "Nested join", "Complex join"],
            "answer_index": 1,
            "explanation": "A correlated subquery references the outer query and depends on it for its values."
        },
        {
            "question": "Which is NOT a window function?",
            "options": ["ROW_NUMBER()", "RANK()", "SUM()", "LEAD()"],
            "answer_index": 2,
            "explanation": "SUM() is an aggregate function, not a window function. Window functions operate over a set of rows."
        },
        {
            "question": "What does PARTITION BY do?",
            "options": ["Joins tables", "Divides result into groups", "Filters rows", "Limits results"],
            "answer_index": 1,
            "explanation": "PARTITION BY divides the result set into groups for window functions to operate on."
        },
        {
            "question": "What is the difference between RANK() and DENSE_RANK()?",
            "options": ["No difference", "RANK skips numbers", "DENSE_RANK skips numbers", "Different syntax"],
            "answer_index": 1,
            "explanation": "RANK() leaves gaps (1,2,2,4) while DENSE_RANK() doesn't (1,2,2,3)."
        },
        {
            "question": "What does LAG() function do?",
            "options": ["Gets next row value", "Gets previous row value", "Gets first row", "Gets last row"],
            "answer_index": 1,
            "explanation": "LAG() accesses data from the previous row in the result set."
        },
        {
            "question": "What is a recursive CTE?",
            "options": ["Simple CTE", "CTE that references itself", "Nested CTE", "Multiple CTEs"],
            "answer_index": 1,
            "explanation": "A recursive CTE references itself to iterate through hierarchical data."
        },
        {
            "question": "What does OVER() clause do?",
            "options": ["Creates temp table", "Defines window for functions", "Filters results", "Groups data"],
            "answer_index": 1,
            "explanation": "OVER() defines the window for window functions like ROW_NUMBER, RANK, etc."
        },
        {
            "question": "What is the purpose of EXCEPT?",
            "options": ["Combines results", "Finds common rows", "Returns rows in first query not in second", "Joins tables"],
            "answer_index": 2,
            "explanation": "EXCEPT returns rows from the first query that are not in the second query."
        },
        {
            "question": "What does CROSS JOIN produce?",
            "options": ["Matching rows", "Cartesian product of tables", "Filtered results", "Sorted results"],
            "answer_index": 1,
            "explanation": "CROSS JOIN produces Cartesian product - all combinations of rows from both tables."
        }
    ],
    "performance": [
        {
            "question": "What is an index used for?",
            "options": ["Store more data", "Speed up data retrieval", "Filter data", "Sort output"],
            "answer_index": 1,
            "explanation": "Indexes speed up data retrieval by creating data structures that make searching faster."
        },
        {
            "question": "Which JOIN is typically fastest?",
            "options": ["CROSS JOIN", "LEFT JOIN", "INNER JOIN with indexes", "FULL JOIN"],
            "answer_index": 2,
            "explanation": "INNER JOIN with proper indexes is typically fastest as it only returns matching rows."
        },
        {
            "question": "What is query optimization?",
            "options": ["Writing more queries", "Choosing best execution plan", "Adding more tables", "Using more functions"],
            "answer_index": 1,
            "explanation": "Query optimization involves selecting the most efficient way to execute a query."
        },
        {
            "question": "What is denormalization?",
            "options": ["Adding more normalization", "Reducing tables/adding redundancy", "Indexing", "Partitioning"],
            "answer_index": 1,
            "explanation": "Denormalization is the process of adding redundancy to improve read performance."
        },
        {
            "question": "What is covering index?",
            "options": ["Index on all columns", "Index that covers all query needs", "Primary index", "Composite index"],
            "answer_index": 1,
            "explanation": "A covering index includes all columns needed by a query, avoiding table lookups."
        }
    ]
}

def get_quiz_categories():
    return list(QUIZ_QUESTIONS.keys())

def get_quiz_question(category, question_index=None):
    import random
    questions = QUIZ_QUESTIONS.get(category, [])
    if not questions:
        return None
    if question_index is None:
        question_index = random.randint(0, len(questions) - 1)
    return questions[question_index] if question_index < len(questions) else None

def check_quiz_answer(category, question_index, answer_index):
    question = get_quiz_question(category, question_index)
    if not question:
        return {"correct": False, "error": "Question not found"}
    
    is_correct = answer_index == question["answer_index"]
    return {
        "correct": is_correct,
        "explanation": question["explanation"],
        "correct_answer": question["options"][question["answer_index"]]
    }