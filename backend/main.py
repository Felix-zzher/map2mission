from fastapi import FastAPI
from backend.api.missions import router as missions_router
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Map2Mission")

# 允许前端跨域请求
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 比赛 Demo 阶段允许所有
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(missions_router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok"}