from contextlib import asynccontextmanager
from fastapi import FastAPI
from src.auth_routes import router as auth_router
from src.database import init_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app = FastAPI(title="Feature Factory Demo", lifespan=lifespan)
app.include_router(auth_router)

@app.get("/health")
async def health():
    return {"status": "ok"}
