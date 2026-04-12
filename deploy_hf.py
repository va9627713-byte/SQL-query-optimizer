#!/usr/bin/env python3
"""
Deploy SQL Query Optimizer to HuggingFace Spaces
"""
import os
import subprocess
import sys

def run(cmd):
    print(f"Running: {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error: {result.stderr}")
        return False
    print(result.stdout)
    return True

def main():
    # Check HF_TOKEN
    hf_token = os.getenv("HF_TOKEN")
    if not hf_token:
        print("Error: HF_TOKEN environment variable not set")
        print("Set it with: $env:HF_TOKEN='your_token'")
        sys.exit(1)
    
    space_name = input("Enter HuggingFace Space name (e.g., sql-optimizer): ").strip()
    if not space_name:
        print("Space name is required")
        sys.exit(1)
    
    print("\n=== Deploying to HuggingFace Spaces ===\n")
    
    # Check if git is initialized
    if not os.path.exists(".git"):
        print("Initializing git...")
        run("git init")
        run("git add .")
        run('git commit -m "SQL Query Optimizer - OpenEnv Hackathon 2026"')
    
    # Create HF space
    print("\n1. Creating HuggingFace Space...")
    print(f"   Go to: https://huggingface.co/new-space")
    print(f"   Name: {space_name}")
    print(f"   SDK: Docker")
    print(f"   Then run: git remote add origin https://huggingface.co/spaces/YOUR_USERNAME/{space_name}")
    
    remote = input("\nEnter HF Space URL (or press Enter to skip): ").strip()
    if remote:
        run(f"git remote add origin {remote}")
        run("git branch -M main")
        run("git push -u origin main --force")
        print("\n✓ Deployed to HuggingFace Spaces!")
        print(f"   Your app will be live at: https://huggingface.co/spaces/{space_name}")
    else:
        print("\nTo deploy manually:")
        print(f"   git remote add origin https://huggingface.co/spaces/YOUR_USERNAME/{space_name}")
        print("   git push -u origin main")

if __name__ == "__main__":
    main()
