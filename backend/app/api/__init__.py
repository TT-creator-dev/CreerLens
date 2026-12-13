from __future__ import annotations

from fastapi import APIRouter

from app.api.routers import analyses, applications, auth, jobs, resumes, system

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(resumes.router)
api_router.include_router(jobs.router)
api_router.include_router(applications.router)
api_router.include_router(analyses.router)
api_router.include_router(system.router)

__all__ = ["api_router"]