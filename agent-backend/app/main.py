from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.agent_routes import router as agent_router
from app.api.routes import router
from app.config import get_settings

settings = get_settings()

app = FastAPI(title="Vela Customer Demo Agent Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(agent_router)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
