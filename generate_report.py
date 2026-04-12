#!/usr/bin/env python3
"""
Performance Report Generator for SQL Optimizer
==============================================
Parses agent_interactions.log and generates a summary of agent performance.
"""

import re
import os
from collections import defaultdict
from app import TASKS

LOG_FILE = "agent_interactions.log"

def parse_logs():
    if not os.path.exists(LOG_FILE):
        print(f"Error: {LOG_FILE} not found. Run the environment and an agent first.")
        return None

    stats = defaultdict(lambda: {
        "attempts": 0,
        "scores": [],
        "errors": 0,
        "steps": 0,
        "success": False
    })

    # Regex patterns to match log lines defined in app.py
    query_pattern = re.compile(r"AGENT_QUERY \| Task: (?P<task_id>\w+) \| Step: (?P<step>\d+) \| Score: (?P<score>[\d.]+) \| Query: (?P<query>.*)")
    error_pattern = re.compile(r"QUERY_ERROR \| Task: (?P<task_id>\w+) \| Error: (?P<error>.*) \| Query: (?P<query>.*)")
    reset_pattern = re.compile(r"SESSION_RESET \| Task: (?P<task_id>\w+)")

    with open(LOG_FILE, "r") as f:
        for line in f:
            # Parse Queries
            query_match = query_pattern.search(line)
            if query_match:
                tid = query_match.group("task_id").strip()
                score = float(query_match.group("score"))
                stats[tid]["scores"].append(score)
                stats[tid]["steps"] = max(stats[tid]["steps"], int(query_match.group("step")))
                if score >= 0.95:
                    stats[tid]["success"] = True
                continue

            # Parse Errors
            error_match = error_pattern.search(line)
            if error_match:
                tid = error_match.group("task_id").strip()
                stats[tid]["errors"] += 1
                continue
            
            # Parse Resets (Attempts)
            reset_match = reset_pattern.search(line)
            if reset_match:
                tid = reset_match.group("task_id").strip()
                stats[tid]["attempts"] += 1

    return stats

def generate_report(stats):
    if not stats:
        return

    print("\n" + "="*80)
    print(" " * 25 + "SQL AGENT PERFORMANCE REPORT")
    print("="*80)
    print(f"{'TASK ID':<10} | {'DIFFICULTY':<10} | {'SUCCESS':<8} | {'BEST SCORE':<10} | {'STEPS':<6} | {'ERRORS':<6}")
    print("-" * 80)

    total_tasks = len(stats)
    total_success = 0
    total_errors = 0
    
    # Sort by task ID numeric suffix
    sorted_tids = sorted(stats.keys(), key=lambda x: int(x.split('_')[1]) if '_' in x else 0)

    for tid in sorted_tids:
        data = stats[tid]
        task_meta = TASKS.get(tid, {})
        difficulty = task_meta.get("difficulty", "Unknown")
        best_score = max(data["scores"]) if data["scores"] else 0.0
        success_str = "YES" if data["success"] else "NO"
        
        if data["success"]:
            total_success += 1
        total_errors += data["errors"]

        print(f"{tid:<10} | {difficulty:<10} | {success_str:<8} | {best_score:>9.2f}  | {data['steps']:<6} | {data['errors']:<6}")

    print("-" * 80)
    
    # Summary Stats
    success_rate = (total_success / total_tasks * 100) if total_tasks > 0 else 0
    
    print(f"\nOVERALL SUMMARY:")
    print(f"  Total Tasks Attempted: {total_tasks}")
    print(f"  Total Successes:       {total_success}")
    print(f"  Success Rate:          {success_rate:.1f}%")
    print(f"  Total SQL Errors:      {total_errors}")
    
    if total_errors > 0:
        print(f"  Avg Errors per Task:   {total_errors/total_tasks:.2f}")
    
    print("\n" + "="*80)
    print("Report generated from agent_interactions.log")
    print("="*80 + "\n")

if __name__ == "__main__":
    log_stats = parse_logs()
    if log_stats:
        generate_report(log_stats)