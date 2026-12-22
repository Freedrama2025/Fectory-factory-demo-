from fastapi import FastAPI
app = FastAPI(title="Feature Factory Demo")

@app.get("/health")
async def health():
    return {"status": "ok"}
