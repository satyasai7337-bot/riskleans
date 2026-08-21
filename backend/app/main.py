from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import dashboard, review, transactions
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(title="AI Risk Manager", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(transactions.router)
app.include_router(review.router)
app.include_router(dashboard.router)


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok", "llm_provider": settings.llm_provider}
