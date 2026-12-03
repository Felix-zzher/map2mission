from fastapi import FastAPI
from backend.api.missions import router as missions_router

app = FastAPI(title="Map2Mission")
app.include_router(missions_router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok"}