from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.config import get_settings
from .routes.dashboard import router as dashboard_router
from .routes.classification import router as classification_router
from .routes.discovery import router as discovery_router
from .routes.gmail import router as gmail_router
from .routes.health import router as health_router
from .routes.leads import router as leads_router
from .routes.outreach import router as outreach_router

settings = get_settings()
app = FastAPI(
    title="ExportIQ API",
    description="Buyer discovery and export outreach platform API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix=settings.api_v1_prefix)
app.include_router(leads_router, prefix=settings.api_v1_prefix)
app.include_router(dashboard_router, prefix=settings.api_v1_prefix)
app.include_router(discovery_router, prefix=settings.api_v1_prefix)
app.include_router(classification_router, prefix=settings.api_v1_prefix)
app.include_router(outreach_router, prefix=settings.api_v1_prefix)
app.include_router(gmail_router, prefix=settings.api_v1_prefix)
