from fastapi import FastAPI
from src.auth_routes import router as auth_router

app = FastAPI(title="Feature Factory Demo")
app.include_router(auth_router)

@app.get("/health")
async def health():
    return {"status": "ok"}
