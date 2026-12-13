from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.db import get_db
from app.llm.client import describe_mode
from app.llm.prompts import prompt_versions
from app.services import pipeline

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    db.execute(text("SELECT 1"))
    return {"status": "ok", "app": settings.app_name, "env": settings.app_env}


@router.get("/llm")
def llm_info() -> dict:
    """前端用它在页面角标展示"由哪家模型驱动"，答辩时可直接投屏。"""
    return describe_mode() | {"prompts": prompt_versions()}


@router.get("/usage")
def usage(db: Session = Depends(get_db)) -> dict:
    return pipeline.usage_summary(db)