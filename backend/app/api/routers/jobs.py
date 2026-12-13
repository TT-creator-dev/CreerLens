from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_hr
from app.core.db import get_db
from app.models import Job, User
from app.schemas import JobIn, JobOut
from app.seed.loader import seed_jobs  # noqa: F401  （对外保留种子入口）

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("", response_model=list[JobOut])
def list_jobs(
    q: str | None = Query(default=None, description="按标题/部门/地点模糊搜索"),
    limit: int = Query(default=50, le=200),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[JobOut]:
    stmt = select(Job)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(Job.title.like(like), Job.dept.like(like), Job.location.like(like)))
    rows = db.scalars(stmt.order_by(Job.is_seed.desc(), Job.id.desc()).limit(limit)).all()
    return [JobOut.model_validate(j) for j in rows]


@router.get("/{job_id}", response_model=JobOut)
def get_job(
    job_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> JobOut:
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "岗位不存在")
    return JobOut.model_validate(job)


@router.post("", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobIn, user: User = Depends(require_hr), db: Session = Depends(get_db)
) -> JobOut:
    job = Job(
        title=payload.title,
        dept=payload.dept,
        level=payload.level,
        location=payload.location,
        salary_range=payload.salary_range,
        description=payload.description,
        requirements_json=[r.model_dump() for r in payload.requirements],
        weights_json=payload.weights,
        owner_id=user.id,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return JobOut.model_validate(job)