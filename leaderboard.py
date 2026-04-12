import sqlite3
import os

# Path to the persistent database initialized in app.py
DB_PATH = os.path.join(os.path.dirname(__file__), "user_data.db")

def get_leaderboard(category="global", limit=10):
    """Calculates rankings by aggregating best scores per user from the persistent DB."""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        
        # SQL Query logic:
        # 1. UserTaskBest: Find the highest score for each unique user/task combination.
        # 2. Aggregation: Sum these best scores to calculate XP and count tasks with score >= 0.95.
        query = """
            WITH UserTaskBest AS (
                SELECT user_id, task_id, MAX(score) as best_score
                FROM query_history
                GROUP BY user_id, task_id
            )
            SELECT 
                user_id as username, 
                CAST(SUM(best_score) * 100 AS INTEGER) as xp,
                COUNT(CASE WHEN best_score >= 0.95 THEN 1 END) as tasks
            FROM UserTaskBest
            GROUP BY user_id
            ORDER BY xp DESC, tasks DESC
            LIMIT ?
        """
        cur.execute(query, (limit,))
        rows = cur.fetchall()
        conn.close()
        
        return [
            {
                "rank": i + 1,
                "username": row["username"],
                "xp": row["xp"],
                "tasks": row["tasks"],
                "streak": 0  # Placeholder for future logic
            } for i, row in enumerate(rows)
        ]
    except Exception:
        return []

def get_stats_summary():
    """Aggregates global platform statistics."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(DISTINCT user_id), COUNT(*), AVG(score) FROM query_history")
        users, queries, avg_score = cur.fetchone()
        conn.close()
        return {
            "total_users": users or 0,
            "total_queries": queries or 0,
            "avg_accuracy": f"{int((avg_score or 0) * 100)}%"
        }
    except Exception:
        return {"total_users": 0, "total_queries": 0, "avg_accuracy": "0%"}