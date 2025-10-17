"""
API v1 routes
"""

from fastapi import APIRouter
from .endpoints import health, chat_sessions, scraper, vectorization, widget_api_keys, enrichment, chunking, widget_embed, onboarding, auth, tenant_sites, pipeline

api_router = APIRouter()

# Include endpoint routes
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(onboarding.router, prefix="/onboarding", tags=["onboarding"])
api_router.include_router(tenant_sites.router, prefix="/tenant-sites", tags=["tenant-sites"])
api_router.include_router(chat_sessions.router, prefix="/chat/sessions", tags=["chat"])

api_router.include_router(scraper.router, prefix="/scraper", tags=["scraper"])
api_router.include_router(vectorization.router, prefix="/vectorization", tags=["vectorization"])
api_router.include_router(widget_api_keys.router, prefix="/widget-api-keys", tags=["widget"])
api_router.include_router(enrichment.router, prefix="/enrichment", tags=["enrichment"])
api_router.include_router(chunking.router, prefix="/chunking", tags=["chunking"])
api_router.include_router(widget_embed.router, prefix="/widget", tags=["widget"])
api_router.include_router(pipeline.router, prefix="/pipeline", tags=["pipeline"])