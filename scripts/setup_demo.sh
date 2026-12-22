#!/bin/bash
set -euo pipefail

# Create worktree
git worktree add ../demo-feature-factory -b demo/feature-factory
cd ../demo-feature-factory

# Scaffold FastAPI project
mkdir -p src tests
cat > requirements.txt << 'REQEOF'
fastapi==0.115.0
uvicorn==0.32.0
pytest==8.3.0
pytest-asyncio==0.23.0
python-jose==3.3.0
passlib==1.7.4
bcrypt==4.2.0
httpx==0.27.0
REQEOF

cat > src/main.py << 'PYEOF'
from fastapi import FastAPI
app = FastAPI(title="Feature Factory Demo")

@app.get("/health")
async def health():
    return {"status": "ok"}
PYEOF

cat > tests/test_main.py << 'PYEOF'
import pytest
from httpx import AsyncClient
from src.main import app

@pytest.mark.asyncio
async def test_health():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        resp = await ac.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
PYEOF

cat > README_DEMO.md << 'MDEOF'
# Feature Factory Demo

This demo showcases the superpowers suite workflow delivering a complete
authentication feature in <4 hours.

## Quickstart
```bash
./scripts/setup_demo.sh
cd ../demo-feature-factory
pip install -r requirements.txt
uvicorn src.main:app --reload
```
MDEOF
