#!/usr/bin/env python3
"""
Simple server launcher for SQL Query Optimizer
Usage: python serve.py
Opens at http://localhost:7860
"""
import os
import sys
import webbrowser
import time
import threading

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app

def open_browser():
    time.sleep(2)
    webbrowser.open('http://localhost:7860')

if __name__ == "__main__":
    print("=" * 50)
    print("  SQL Query Optimizer - Starting Server")
    print("=" * 50)
    print()
    print("  Open http://localhost:7860 in your browser")
    print("  (NOT in an iframe - open in new tab!)")
    print()
    
    # Open browser automatically
    threading.Thread(target=open_browser, daemon=True).start()
    
    # Run server
    app.run(host='0.0.0.0', port=7860, debug=False)