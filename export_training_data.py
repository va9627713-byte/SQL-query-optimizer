#!/usr/bin/env python3
"""
Export SQL Optimizer tasks to JSONL for Supervised Fine-Tuning (SFT).
"""
import json
import os
from app import TASKS, SCHEMA

def export_sft_dataset(output_file="sql_training_data.jsonl"):
    dataset = []
    schema_context = json.dumps(SCHEMA)
    
    for task_id, task in TASKS.items():
        # OpenAI Messages format for gpt-4o-mini fine-tuning
        entry = {
            "messages": [
                {"role": "system", "content": f"You are a SQL expert. Given the following database schema, write a SQL query to solve the task.\n\nSchema: {schema_context}"},
                {"role": "user", "content": task["description"]},
                {"role": "assistant", "content": task["answer"]}
            ]
        }
        dataset.append(entry)

    with open(output_file, "w") as f:
        for item in dataset:
            f.write(json.dumps(item) + "\n")
            
    print(f"Successfully exported {len(dataset)} tasks to {output_file}")

if __name__ == "__main__":
    export_sft_dataset()