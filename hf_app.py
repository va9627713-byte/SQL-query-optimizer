import os
import sys
import requests

# SQL Query Optimizer - HuggingFace Spaces App
# Redirects to the web interface

# When deployed to HF Spaces, serve the Flask app
if __name__ == "__main__":
    from app import app
    port = int(os.environ.get("PORT", 7860))
    app.run(host="0.0.0.0", port=port, debug=False)