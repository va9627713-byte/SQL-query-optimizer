# 🚀 SQL Query Optimizer - Deployment Guide

## Quick Deploy to HuggingFace Spaces

### Prerequisites
1. HuggingFace account with write token
2. Token set as environment variable:
   - Windows: `set HF_TOKEN=your_token`
   - Mac/Linux: `export HF_TOKEN=your_token`

### Deploy (Windows)
```powershell
python deploy\hf_spaces\deploy.py
```

### Deploy (Mac/Linux)
```bash
chmod +x deploy/hf_spaces/deploy.sh
./deploy/hf_spaces/deploy.sh sql-optimizer your_username
```

---

## Manual Deployment

### Option 1: HuggingFace CLI
```bash
# Login
huggingface-cli login

# Create Space
huggingface-cli repo create sql-optimizer --type space

# Push files
git add .
git commit -m "Deploy"
git push
```

### Option 2: Docker
```bash
docker build -t sql-optimizer .
docker run -p 7860:7860 sql-optimizer
```

---

## OpenEnv Submission

### Files ready in `openenv_submission/`:
```
openenv_submission/
├── envs/
│   └── sql_optimizer/
│       ├── __init__.py    # Environment wrapper
│       ├── config.json    # Environment config
│       └── README.md      # Documentation
```

### To submit:
1. Fork https://github.com/meta-pytorch/OpenEnv
2. Copy `openenv_submission/envs/sql_optimizer/` to `envs/`
3. Create PR

---

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `HF_TOKEN` | HuggingFace API token | Yes (for deployment) |
| `OPENAI_API_KEY` | OpenAI for AI features | No |
| `ANTHROPIC_API_KEY` | Claude for AI features | No |
| `PORT` | Server port (default: 7860) | No |
| `MODEL_NAME` | LLM model (default: gpt-4o) | No |

---

## Features Ready for Production

- ✅ 50 SQL tasks with graders
- ✅ 9,550+ rows with dirty data
- ✅ Multi-turn conversation
- ✅ VES metrics
- ✅ MCP tools
- ✅ Public leaderboard
- ✅ RL training examples
- ✅ 100% OpenEnv compliance
- ✅ Docker deployment
- ✅ HuggingFace Spaces ready

---

## Support

- Issues: https://github.com/meta-pytorch/OpenEnv/issues
- Discord: https://discord.gg/openenv
- Docs: https://openenv.readthedocs.io