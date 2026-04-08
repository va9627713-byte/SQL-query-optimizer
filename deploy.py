#!/usr/bin/env python3
"""
Deploy script for HuggingFace Spaces
=====================================
This script helps you deploy the SQL Optimizer to HuggingFace Spaces.

Usage:
    python deploy.py --username YOUR_USERNAME --space-name YOUR_SPACE_NAME
"""

import argparse
import subprocess
import os

def main():
    parser = argparse.ArgumentParser(description="Deploy SQL Optimizer to HuggingFace Spaces")
    parser.add_argument('--username', required=True, help="Your HuggingFace username")
    parser.add_argument('--space-name', required=True, help="Name for your Space")
    args = parser.parse_args()
    
    repo_url = f"https://huggingface.co/spaces/{args.username}/{args.space_name}"
    
    print("\n" + "=" * 60)
    print("  SQL OPTIMIZER - DEPLOYMENT SCRIPT")
    print("=" * 60)
    
    print("\n1. Initializing git repository...")
    if not os.path.exists('.git'):
        subprocess.run(['git', 'init'], check=True)
        subprocess.run(['git', 'lfs', 'install'], check=False)
    
    print("\n2. Adding files...")
    subprocess.run(['git', 'add', '.'], check=True)
    
    print("\n3. Committing...")
    subprocess.run(['git', 'commit', '-m', 'SQL Optimizer - OpenEnv Hackathon 2026'], check=True)
    
    print("\n4. Setting remote...")
    try:
        subprocess.run(['git', 'remote', 'add', 'origin', f'https://huggingface.co/spaces/{args.username}/{args.space_name}'], check=True)
    except:
        subprocess.run(['git', 'remote', 'set-url', 'origin', f'https://huggingface.co/spaces/{args.username}/{args.space_name}'], check=True)
    
    print("\n5. Pushing to HuggingFace...")
    print(f"   URL: {repo_url}")
    subprocess.run(['git', 'push', '--set-upstream', 'origin', 'main', '-f'], check=True)
    
    print("\n" + "=" * 60)
    print("  DEPLOYMENT COMPLETE!")
    print("=" * 60)
    print(f"\n   Your Space is live at: {repo_url}")
    print("\n   Next steps:")
    print("   1. Wait 2-3 minutes for the Space to build")
    print("   2. Test with: python validate.py --url " + repo_url)
    print("   3. Submit the URL to the hackathon!")
    print("\n   Good luck with your submission!\n")

if __name__ == "__main__":
    main()
