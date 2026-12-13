from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.db import get_db
from app.models import Analysis, Application, Job, Resume, User
from app.schemas import ApplicationIn, ApplicationOut

router = APIRouter(prefix="/applications", tags=["applications"])


def _to_out(db: Session, app_row: Application) -> ApplicationOut:
    job = db.get(Job, app_row.job_id)
    latest = db.scalar(
        select(Analysis)
        .where(Analysis.application_id == app_row.id)
        .order_by(Analysis.id.desc())
        .limit(1)
    )
    out = ApplicationOut.model_validate(app_row)
    out.job_title = job.title if job else ""
    out.match_score = (latest.report_json or {}).get("score") if latest else None
    return out


@router.post("", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
def create_application(
    payload: ApplicationIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApplicationOut:
    job = db.get(Job, payload.job_id)
    if not job:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "岗位不存在")
    resume = db.get(Resume, payload.resume_id)
    if not resume or resume.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "简历不存在")

    exists = db.scalar(
        select(Application).where(
            Application.job_id == job.id,
            Application.resume_id == resume.id,
            Application.user_id == user.id,
        )
    )
    if exists:
        return _to_out(db, exists)

    row = Application(job_id=job.id, resume_id=resume.id, user_id=user.id)
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_out(db, row)


@router.get("", response_model=list[ApplicationOut])
def list_applications(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[ApplicationOut]:
    stmt = select(Application).order_by(Application.id.desc())
    if user.role != "hr":
        stmt = stmt.where(Application.user_id == user.id)
    rows = db.scalars(stmt.limit(200)).all()
    return [_to_out(db, r) for r in rows]


@router.get("/{application_id}", response_model=ApplicationOut)
def get_application(
    application_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ApplicationOut:
    row = db.get(Application, application_id)
    if not row or (row.user_id != user.id and user.role != "hr"):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "投递记录不存在")
    return _to_out(db, row)