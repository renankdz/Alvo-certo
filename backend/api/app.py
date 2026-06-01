"""FastAPI application for the backend API."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes_admin import router as admin_router
from backend.api.routes_analytics import router as analytics_router
from backend.api.routes_auth import router as auth_router
from backend.api.routes_exports import router as exports_router
from backend.api.routes_leads import router as leads_router
from backend.api.routes_prospeccao import router as prospection_router
from backend.app.config import settings
from backend.security.logging_filter import configure_logging


configure_logging()


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/", include_in_schema=False)
    def root():
        return {
            "message": "Alvo Certo API esta ativa. Use /docs para a API interativa."
        }

    app.include_router(auth_router)
    app.include_router(prospection_router)
    app.include_router(leads_router)
    app.include_router(analytics_router)
    app.include_router(admin_router)
    app.include_router(exports_router)
    return app


app = create_app()
