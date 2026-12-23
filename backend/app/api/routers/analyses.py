from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.db import get_db
from app.llm.client import LLMError
from app.llm.structured import LLMContractError
from app.models import Analysis, Application, Plan, User
from app.schemas import (
    AnalysisOut,
    GapRequirementIn,
    GapRequirementOut,
    PlanIn,
    PlanOut,
)
from app.services import exporter, pipeline

router = APIRouter(tags=["analysis"])


def _get_application(db: Session, application_id: int, user: User) -> Application:
    row = db.get(Application, application_id)
    if not row or (row.user_id != user.id and user.role != "hr"):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "投递记录不存在")
    return row


def _get_analysis(db: Session, analysis_id: int, user: User) -> Analysis:
    analysis = db.get(Analysis, analysis_id)
    if not analysis:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "分析结果不存在")
    application = analysis.application
    if application.user_id != user.id and user.role != "hr":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "分析结果不存在")
    return analysis


def _run_or_error(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except LLMContractError as exc:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"模型输出未通过结构校验，已自动重试仍未成功：{exc}",
        ) from exc
    except LLMError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc


@router.post(
    "/applications/{application_id}/analyze",
    response_model=AnalysisOut,
    status_code=status.HTTP_201_CREATED,
)
def analyze(
    application_id: int,
    force: bool = Query(default=False, description="true = 跳过缓存重新分析"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisOut:
    application = _get_application(db, application_id, user)
    analysis = _run_or_error(pipeline.run_match, db, application, force=force)
    return AnalysisOut.model_validate(analysis)


@router.get("/analyses", response_model=list[AnalysisOut])
def list_analyses(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[AnalysisOut]:
    stmt = select(Analysis).order_by(Analysis.id.desc())
    if user.role != "hr":
        stmt = stmt.join(Application, Analysis.application_id == Application.id).where(
            Application.user_id == user.id
        )
    rows = db.scalars(stmt.limit(100)).all()
    return [AnalysisOut.model_validate(r) for r in rows]


@router.get("/analyses/{analysis_id}", response_model=AnalysisOut)
def get_analysis(
    analysis_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> AnalysisOut:
    return AnalysisOut.model_validate(_get_analysis(db, analysis_id, user))


@router.post(
    "/analyses/{analysis_id}/plan", response_model=PlanOut, status_code=status.HTTP_201_CREATED
)
def create_plan(
    analysis_id: int,
    payload: PlanIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlanOut:
    analysis = _get_analysis(db, analysis_id, user)
    plan = _run_or_error(pipeline.build_plan, db, analysis, payload.model_dump())
    return PlanOut.model_validate(plan)


@router.post(
    "/analyses/{analysis_id}/gap-requirement", response_model=GapRequirementOut
)
def gap_requirement(
    analysis_id: int,
    payload: GapRequirementIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GapRequirementOut:
    analysis = _get_analysis(db, analysis_id, user)
    gaps = (analysis.report_json or {}).get("missing_skills") or []
    gap = next((g for g in gaps if g.get("name") == payload.gap_name), None)
    if gap is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "该缺口不在本次分析结果中（请刷新页面后重试）")
    result = _run_or_error(pipeline.build_gap_requirement, db, analysis, gap)
    return GapRequirementOut(
        gap_name=str(gap.get("name", "")),
        requirement=result.requirement,
        model=settings.model_fast,
        mock=settings.mock_llm,
    )


@router.get("/analyses/{analysis_id}/plans", response_model=list[PlanOut])
def list_plans(
    analysis_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[PlanOut]:
    _get_analysis(db, analysis_id, user)
    rows = db.scalars(
        select(Plan).where(Plan.analysis_id == analysis_id).order_by(Plan.id.desc())
    ).all()
    return [PlanOut.model_validate(r) for r in rows]


@router.get("/plans/{plan_id}", response_model=PlanOut)
def get_plan(
    plan_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> PlanOut:
    plan = db.get(Plan, plan_id)
    if not plan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "学习计划不存在")
    application = plan.analysis.application
    if application.user_id != user.id and user.role != "hr":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "学习计划不存在")
    return PlanOut.model_validate(plan)


@router.get("/analyses/{analysis_id}/export")
def export_analysis(
    analysis_id: int,
    format: str = Query(default="md", pattern="^(md|html)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    analysis = _get_analysis(db, analysis_id, user)
    job = analysis.application.job
    payload = {
        "report_json": analysis.report_json,
        "model": analysis.model,
        "prompt_version": analysis.prompt_version,
        "created_at": analysis.created_at.isoformat() if analysis.created_at else "",
    }
    markdown = exporter.report_to_markdown(job.title, payload, analysis.application.resume.profile_json)
    if format == "html":
        return HTMLResponse(exporter.to_print_html(f"匹配报告-{job.title}", markdown))
    return Response(
        markdown,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="match-report-{analysis.id}.md"'},
    )


@router.get("/plans/{plan_id}/export")
def export_plan(
    plan_id: int,
    format: str = Query(default="md", pattern="^(md|html)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    plan = db.get(Plan, plan_id)
    if not plan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "学习计划不存在")
    application = plan.analysis.application
    if application.user_id != user.id and user.role != "hr":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "学习计划不存在")
    job = application.job
    markdown = exporter.plan_to_markdown(plan.plan_json, job.title if job else "")
    if format == "html":
        return HTMLResponse(exporter.to_print_html(f"学习计划-{job.title if job else ''}", markdown))
    return Response(
        markdown,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="learning-plan-{plan.id}.md"'},
    )