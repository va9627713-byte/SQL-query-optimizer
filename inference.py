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
"""

import os
import sys
import json
import requests

API_BASE_URL = os.getenv("API_BASE_URL", "https://api.openai.com/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4o-mini")
HF_TOKEN = os.getenv("HF_TOKEN")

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

BENCHMARK_NAME = "sql-optimizer"

def run_inference(prompt: str) -> str:
    """Send prompt to LLM and return response."""
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "You are a SQL expert. Write only the SQL query, nothing else. No explanations, no markdown."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.0,
            max_tokens=300
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"ERROR: {str(e)}"

def call_reset(task_id: str) -> dict:
    """Call environment reset endpoint."""
    try:
        resp = requests.post(
            f"http://localhost:7860/reset",
            json={"task_id": task_id},
            timeout=10
        )
        return resp.json()
    except Exception as e:
        return {"error": str(e)}

def call_step(sql_query: str) -> dict:
    """Call environment step endpoint."""
    try:
        resp = requests.post(
            f"http://localhost:7860/step",
            json={"sql_query": sql_query},
            timeout=10
        )
        return resp.json()
    except Exception as e:
        return {"error": str(e)}

def close_env():
    """Close the environment."""
    try:
        requests.post(f"http://localhost:7860/api/reset-db", timeout=5)
    except:
        pass

def extract_sql(response: str) -> str:
    """Extract SQL query from LLM response."""
    sql = response.strip()
    if sql.startswith("```sql"):
        sql = sql[6:]
    if sql.startswith("```"):
        sql = sql[3:]
    if sql.endswith("```"):
        sql = sql[:-3]
    return sql.strip()

def build_prompt(task_id: str, task: dict, schema: dict, hint: str = "") -> str:
    """Build prompt for SQL task."""
    schema_str = json.dumps(schema, indent=2)
    
    prompt = f"""Database Schema:
{schema_str}

Task: {task['description']}
"""
    if hint:
        prompt += f"\nHint: {hint}"
    prompt += "\n\nWrite a SQL query to complete this task. Return ONLY the SQL query."
    return prompt

def run_task(task_id: str, task: dict) -> tuple:
    """Run a single task and return (success, steps, rewards_list)."""
    rewards = []
    steps_count = 0
    
    reset_result = call_reset(task_id)
    if "error" in reset_result:
        print(f"[END] success=false steps=0 rewards=null error={reset_result['error']}")
        return False, 0, []
    
    observation = reset_result.get("observation", {})
    schema = observation.get("schema", {})
    hint = observation.get("hint", "")
    
    print(f"[START] task={task_id} env={BENCHMARK_NAME} model={MODEL_NAME}")
    
    max_steps = task.get("max_steps", 5)
    prompt = build_prompt(task_id, task, schema, hint)
    
    try:
        for step_num in range(1, max_steps + 1):
            llm_response = run_inference(prompt)
            
            if llm_response.startswith("ERROR:"):
                print(f"[STEP] step={step_num} action=null reward=0.00 done=true error={llm_response}")
                rewards.append(0.0)
                break
            
            sql_query = extract_sql(llm_response)
            
            step_result = call_step(sql_query)
            
            if "error" in step_result:
                print(f"[STEP] step={step_num} action={sql_query} reward=0.00 done=true error={step_result['error']}")
                rewards.append(0.0)
                break
            
            reward = step_result.get("reward", 0.0)
            done = step_result.get("done", False)
            info = step_result.get("info", {})
            
            rewards.append(round(reward, 2))
            print(f"[STEP] step={step_num} action={sql_query} reward={reward:.2f} done={'true' if done else 'false'} error=null")
            
            if done or reward >= 0.95:
                break
            
            criteria = info.get("criteria_results", [])
            if criteria:
                passed = [c["label"] for c in criteria if c.get("passed")]
                failed = [c["label"] for c in criteria if not c.get("passed")]
                
                feedback = f"\nPrevious attempt feedback:\n"
                if passed:
                    feedback += f"- Passed: {', '.join(passed)}\n"
                if failed:
                    feedback += f"- Failed: {', '.join(failed)}\n"
                
                prompt = build_prompt(task_id, task, schema, "") + feedback + "\nImprove your SQL query."
    
    except Exception as e:
        print(f"[STEP] step={step_num} action=null reward=0.00 done=true error={str(e)}")
        rewards.append(0.0)
    
    finally:
        close_env()
    
    success = any(r >= 0.95 for r in rewards)
    rewards_str = ",".join(str(r) for r in rewards) if rewards else "null"
    print(f"[END] success={'true' if success else 'false'} steps={len(rewards)} rewards={rewards_str}")
    
    return success, len(rewards), rewards

def main():
    """Main inference loop."""
    tasks = [
        ("task_1", {"description": "Find all employees in the Engineering department with salary over 80000.", "max_steps": 3}),
        ("task_2", {"description": "Show customer names with their order totals for completed orders.", "max_steps": 3}),
        ("task_3", {"description": "Find the top 5 highest paid employees.", "max_steps": 3}),
        ("task_4", {"description": "Count employees in each department.", "max_steps": 3}),
        ("task_5", {"description": "Find orders from customers in North or West regions.", "max_steps": 4}),
        ("task_6", {"description": "Find employees hired between 2021 and 2022.", "max_steps": 4}),
        ("task_7", {"description": "Find customers whose names start with 'Tech' or contain 'Corp'.", "max_steps": 4}),
        ("task_8", {"description": "Calculate average salary by department.", "max_steps": 4}),
        ("task_9", {"description": "Find departments with more than 2 employees.", "max_steps": 5}),
        ("task_10", {"description": "Find employees earning above average salary.", "max_steps": 5}),
        ("task_11", {"description": "Show all customers and their orders, including customers with no orders.", "max_steps": 5}),
        ("task_12", {"description": "Show order details with customer name and product names.", "max_steps": 6}),
        ("task_13", {"description": "Use CTE to find employees whose salary is above their department average.", "max_steps": 7}),
        ("task_14", {"description": "List all unique departments.", "max_steps": 2}),
        ("task_15", {"description": "Categorize employees as High, Medium, or Low earners based on salary.", "max_steps": 6}),
        ("task_16", {"description": "Find the highest and lowest order amounts.", "max_steps": 3}),
        ("task_17", {"description": "Combine names of employees and customers into one list.", "max_steps": 4}),
        ("task_18", {"description": "Find orders placed in October 2023.", "max_steps": 5}),
        ("task_19", {"description": "Show all customers with their orders, using 'No Orders' for customers without orders.", "max_steps": 6}),
        ("task_20", {"description": "Find the top 3 product categories by revenue, including order count.", "max_steps": 8}),
    ]
    
    print(f"# SQL Optimizer Inference - Model: {MODEL_NAME}")
    print(f"# API: {API_BASE_URL}")
    print()
    
    total_success = 0
    total_steps = 0
    
    for task_id, task in tasks:
        success, steps, rewards = run_task(task_id, task)
        if success:
            total_success += 1
        total_steps += steps
    
    print()
    print(f"# Summary: {total_success}/20 tasks completed successfully")
    print(f"# Total steps: {total_steps}")

if __name__ == "__main__":
    main()
