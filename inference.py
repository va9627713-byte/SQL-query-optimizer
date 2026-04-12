#!/usr/bin/env python3
"""
SQL Optimizer Inference Script - OpenEnv Hackathon 2026
======================================================
Required: inference.py in root directory
Uses OpenAI Client for LLM calls

Environment Variables:
- API_BASE_URL: API endpoint (default: https://api.openai.com/v1)
- MODEL_NAME: Model identifier (default: gpt-4o-mini)
- HF_TOKEN: Hugging Face API token (REQUIRED)
- HOST: Server host (default: localhost)
- PORT: Server port (default: 7860)
"""

import os
import sys
import json
import time
import requests
from typing import Optional, Dict, Any, List, Tuple

API_BASE_URL = os.getenv("API_BASE_URL", "https://api.openai.com/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4o-mini")
HF_TOKEN = os.getenv("HF_TOKEN")
HOST = os.getenv("HOST", "localhost")
PORT = os.getenv("PORT", "7860")

BENCHMARK_NAME = "sql-optimizer"
BASE_URL = f"http://{HOST}:{PORT}"

if HF_TOKEN is None:
    raise ValueError("HF_TOKEN environment variable is required")

try:
    from openai import OpenAI
    client = OpenAI(
        base_url=API_BASE_URL,
        api_key=HF_TOKEN
    )
except ImportError:
    print("[END] success=false steps=0 rewards=null error=openai_client_not_found")
    sys.exit(1)

def log(msg: str, level: str = "INFO") -> None:
    """Print formatted log message."""
    print(f"[{level}] {msg}")

def run_inference(prompt: str, max_retries: int = 3) -> str:
    """Send prompt to LLM and return response with retry logic."""
    last_error = None
    
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {"role": "system", "content": """You are a SQL expert. Write ONLY the SQL query to solve the given task.
Return ONLY the SQL query with no explanations, no markdown, no code blocks.
The query must be a valid SELECT statement that retrieves the requested data."""},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.0,
                max_tokens=500,
                stop=None
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            last_error = str(e)
            log(f"Attempt {attempt + 1} failed: {last_error}", "WARN")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)
    
    return f"ERROR: {last_error}"

def call_reset(task_id: str) -> dict:
    """Call environment reset endpoint."""
    try:
        resp = requests.post(
            f"{BASE_URL}/reset",
            json={"task_id": task_id},
            timeout=15
        )
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.RequestException as e:
        return {"error": f"Reset failed: {str(e)}"}

def call_step(sql_query: str) -> dict:
    """Call environment step endpoint."""
    try:
        resp = requests.post(
            f"{BASE_URL}/step",
            json={"sql_query": sql_query},
            timeout=15
        )
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.RequestException as e:
        return {"error": f"Step failed: {str(e)}"}

def call_state() -> dict:
    """Get current environment state."""
    try:
        resp = requests.get(f"{BASE_URL}/state", timeout=5)
        return resp.json()
    except:
        return {}

def close_env() -> None:
    """Close/reset the environment."""
    try:
        requests.post(f"{BASE_URL}/api/reset-db", timeout=5)
    except:
        pass

def extract_sql(response: str) -> str:
    """Extract SQL query from LLM response, handling various formats."""
    if not response:
        return ""
    
    sql = response.strip()
    
    if sql.startswith("```sql"):
        sql = sql[6:]
    elif sql.startswith("```sql\n"):
        sql = sql[8:]
    elif sql.startswith("```"):
        sql = sql[3:]
    
    if sql.endswith("```"):
        sql = sql[:-3]
    
    sql = sql.strip()
    
    sql = sql.replace("```", "")
    
    return sql

def validate_sql(sql: str) -> bool:
    """Basic SQL validation."""
    if not sql:
        return False
    sql_upper = sql.upper()
    return "SELECT" in sql_upper and len(sql) > 10

def build_prompt(task_id: str, task: dict, schema: dict, hint: str = "", feedback: str = "") -> str:
    """Build comprehensive prompt for SQL task."""
    schema_lines = []
    for table, cols in schema.items():
        col_names = ", ".join([c["name"] for c in cols])
        schema_lines.append(f"  - {table}: {col_names}")
    
    prompt = f"""Database Schema (tables and columns):
{chr(10).join(schema_lines)}

Task: {task['description']}

Requirements:
- Write a SELECT query that returns the exact data requested
- Use proper table joins if needed
- Include appropriate WHERE conditions
- Use GROUP BY with aggregates if needed
- Only use SELECT statements (no INSERT, UPDATE, DELETE)"""

    if hint:
        prompt += f"\nHint: {hint}"
    
    if feedback:
        prompt += f"\n\nPrevious attempt feedback:\n{feedback}\nImprove your query based on this feedback."
    
    prompt += "\n\nReturn ONLY the SQL query."
    
    return prompt

def run_task(task_id: str, task: dict) -> Tuple[bool, int, List[float]]:
    """Run a single task and return (success, steps, rewards_list)."""
    rewards = []
    steps_count = 0
    last_sql = ""
    
    log(f"Starting task: {task_id}")
    
    reset_result = call_reset(task_id)
    if "error" in reset_result:
        print(f"[END] success=false steps=0 rewards=null error={reset_result['error']}")
        return False, 0, []
    
    observation = reset_result.get("observation", {})
    schema = observation.get("schema", {})
    hint = observation.get("hint", "")
    description = observation.get("description", task['description'])
    
    log(f"Task description: {description}")
    
    print(f"[START] task={task_id} env={BENCHMARK_NAME} model={MODEL_NAME}")
    
    max_steps = task.get("max_steps", 5)
    prompt = build_prompt(task_id, task, schema, hint)
    
    for step_num in range(1, max_steps + 1):
        log(f"Step {step_num}/{max_steps}")
        
        llm_response = run_inference(prompt)
        
        if llm_response.startswith("ERROR:"):
            log(f"LLM error: {llm_response}", "ERROR")
            print(f"[STEP] step={step_num} action=null reward=0.00 done=true error=llm_error")
            rewards.append(0.0)
            break
        
        sql_query = extract_sql(llm_response)
        
        if not validate_sql(sql_query):
            log(f"Invalid SQL: {sql_query[:50]}...", "WARN")
            print(f"[STEP] step={step_num} action=null reward=0.00 done=true error=invalid_sql")
            rewards.append(0.0)
            break
        
        last_sql = sql_query
        log(f"Executing: {sql_query[:80]}...")
        
        step_result = call_step(sql_query)
        
        if "error" in step_result:
            log(f"Step error: {step_result['error']}", "ERROR")
            print(f"[STEP] step={step_num} action={sql_query} reward=0.00 done=true error={step_result['error']}")
            rewards.append(0.0)
            break
        
        reward = step_result.get("reward", 0.0)
        done = step_result.get("done", False)
        info = step_result.get("info", {})
        
        rewards.append(round(reward, 2))
        log(f"Reward: {reward:.2f}, Done: {done}")
        print(f"[STEP] step={step_num} action={sql_query[:100]} reward={reward:.2f} done={'true' if done else 'false'} error=null")
        
        if done or reward >= 0.95:
            break
        
        criteria = info.get("criteria_results", [])
        if criteria:
            passed = [c["label"] for c in criteria if c.get("passed")]
            failed = [c["label"] for c in criteria if not c.get("passed")]
            
            if failed:
                feedback = f"Failed criteria: {', '.join(failed)}"
                if passed:
                    feedback += f". Passed: {', '.join(passed)}"
                prompt = build_prompt(task_id, task, schema, hint, feedback)
    
    close_env()
    
    success = any(r >= 0.95 for r in rewards)
    rewards_str = ",".join(str(r) for r in rewards) if rewards else "null"
    print(f"[END] success={'true' if success else 'false'} steps={len(rewards)} rewards=[{rewards_str}]")
    
    log(f"Task {task_id}: {'SUCCESS' if success else 'FAILED'}")
    
    return success, len(rewards), rewards

def load_tasks_from_api() -> Dict[str, Any]:
    """Load tasks from the environment API."""
    try:
        resp = requests.get(f"{BASE_URL}/tasks", timeout=10)
        return resp.json()
    except Exception as e:
        log(f"Failed to load tasks: {e}", "ERROR")
        return {}

def main():
    """Main inference loop."""
    log(f"SQL Optimizer Inference - Model: {MODEL_NAME}")
    log(f"API: {API_BASE_URL}")
    log(f"Target: {BASE_URL}")
    
    tasks_to_run = load_tasks_from_api()
    
    if not tasks_to_run:
        log("Using default task list", "WARN")
        tasks_to_run = {
            "task_1": {"description": "Find all employees in the Engineering department with salary over 80000.", "max_steps": 3},
            "task_2": {"description": "Show customer names with their order totals for completed orders.", "max_steps": 3},
            "task_3": {"description": "Find the top 5 highest paid employees.", "max_steps": 3},
            "task_4": {"description": "Count employees in each department.", "max_steps": 3},
            "task_5": {"description": "Find orders from customers in North or West regions.", "max_steps": 4},
        }
    
    tasks = list(tasks_to_run.items())[:20]
    
    print(f"\n# SQL Optimizer Inference")
    print(f"# Model: {MODEL_NAME}")
    print(f"# API: {API_BASE_URL}")
    print(f"# Tasks: {len(tasks)}\n")
    
    total_success = 0
    total_steps = 0
    results = []
    
    for i, (task_id, task) in enumerate(tasks, 1):
        print(f"\n--- Task {i}/{len(tasks)}: {task_id} ---")
        success, steps, rewards = run_task(task_id, task)
        results.append({"task": task_id, "success": success, "steps": steps, "rewards": rewards})
        if success:
            total_success += 1
        total_steps += steps
    
    print(f"\n# =========================================")
    print(f"# SUMMARY")
    print(f"# =========================================")
    print(f"# Total Tasks: {len(tasks)}")
    print(f"# Successful: {total_success}")
    print(f"# Success Rate: {total_success/len(tasks)*100:.1f}%")
    print(f"# Total Steps: {total_steps}")
    print(f"# Model: {MODEL_NAME}")
    print(f"# =========================================")

if __name__ == "__main__":
    main()