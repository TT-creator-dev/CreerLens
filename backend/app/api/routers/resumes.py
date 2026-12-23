from __future__ import annotations

import hashlib
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.db import get_db
from app.models import Resume, User
from app.schemas import ResumeOut
from app.services import pipeline
from app.services.resume_parser import (
    ResumeParseError,
    extract_text_from_bytes,
    validate_upload,
)

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeOut:
    filename = file.filename or "resume"
    content = await file.read()
    try:
        validate_upload(filename, len(content), settings.max_upload_mb)
    except ResumeParseError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    suffix = Path(filename).suffix.lower()
    stored_path = ""
    if settings.storage == "local":
        # 可选：额外落一份磁盘副本；默认 storage=db，原件直接进数据库
        stored = settings.storage_path / f"{uuid.uuid4().hex}{suffix}"
        stored.write_bytes(content)
        stored_path = str(stored)

    try:
        raw_text = extract_text_from_bytes(content, suffix)
    except ResumeParseError as exc:
        if stored_path:
            Path(stored_path).unlink(missing_ok=True)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    resume = Resume(
        user_id=user.id,
        filename=filename,
        mime=file.content_type or "",
        size_bytes=len(content),
        storage_path=stored_path,
        file_content=content,
        raw_text=raw_text,
        text_hash=hashlib.sha256(raw_text.encode("utf-8")).hexdigest(),
        parse_status="pending",
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    try:
        pipeline.extract_profile(db, resume)
    except Exception as exc:  # 结构化失败不阻塞上传：保留原文，用户可重试
        resume.parse_status = "failed"
        resume.parse_error = str(exc)[:500]
        db.commit()
        db.refresh(resume)
    return ResumeOut.model_validate(resume)


@router.get("", response_model=list[ResumeOut])
def list_resumes(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[ResumeOut]:
    rows = db.scalars(
        select(Resume).where(Resume.user_id == user.id).order_by(Resume.id.desc())
    ).all()
    return [ResumeOut.model_validate(r) for r in rows]


@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume(
    resume_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ResumeOut:
    resume = db.get(Resume, resume_id)
    if not resume or (resume.user_id != user.id and user.role != "hr"):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "简历不存在")
    return ResumeOut.model_validate(resume)


@router.post("/{resume_id}/reparse", response_model=ResumeOut)
def reparse_resume(
    resume_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ResumeOut:
    resume = db.get(Resume, resume_id)
    if not resume or resume.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "简历不存在")
    try:
        pipeline.extract_profile(db, resume, force=True)
    except Exception as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"结构化失败：{exc}") from exc
    db.refresh(resume)
    return ResumeOut.model_validate(resume)


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(
    resume_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> None:
    resume = db.get(Resume, resume_id)
    if not resume or resume.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "简历不存在")
    if resume.storage_path:
        Path(resume.storage_path).unlink(missing_ok=True)
    db.delete(resume)
    db.commit()