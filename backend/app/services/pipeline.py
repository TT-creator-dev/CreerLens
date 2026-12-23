"""核心业务链路：简历结构化 → 岗位匹配 → 学习计划。

三层保障：
1. 结构化契约（Pydantic）+ 失败重试 + 错误回灌；
2. 结果缓存（同简历 + 同岗位 + 同 prompt 版本直接复用，省钱且让演示秒开）；
3. 用量落库 + 单日调用上限，防止误跑烧钱。
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import UTC, datetime, timedelta
from typing import TypeVar

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.llm.client import LLMError, LLMResponse, get_llm_client
from app.llm.prompts import get_prompt, prompt_versions
from app.llm.structured import call_structured
from app.models import Analysis, Application, Job, LLMUsage, Plan, Resume
from app.schemas import GapRequirement, LearningPlan, MatchReport, ResumeProfile

T = TypeVar("T", bound=BaseModel)


def _dumps(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def cache_key(*parts: object) -> str:
    raw = "|".join(_dumps(p) for p in parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def _hash_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def ensure_daily_quota(db: Session) -> None:
    """真实调用（非 mock）的单日上限保护。"""
    if settings.mock_llm:
        return
    since = datetime.now(UTC) - timedelta(days=1)
    count = db.scalar(
        select(func.count(LLMUsage.id)).where(
            LLMUsage.mock.is_(False), LLMUsage.created_at >= since
        )
    )
    if (count or 0) >= settings.llm_daily_call_limit:
        raise LLMError(
            f"已达到单日真实调用上限 {settings.llm_daily_call_limit} 次，"
            "为避免产生费用已暂停；可在 .env 调整 LLM_DAILY_CALL_LIMIT。"
        )


def record_usage(
    db: Session, *, step: str, model: str, response: LLMResponse | None, error: str = ""
) -> None:
    db.add(
        LLMUsage(
            request_id=response.request_id if response else "",
            step=step,
            model=model,
            prompt_tokens=response.prompt_tokens if response else 0,
            completion_tokens=response.completion_tokens if response else 0,
            total_tokens=response.total_tokens if response else 0,
            latency_ms=response.latency_ms if response else 0,
            mock=bool(response.mock) if response else settings.mock_llm,
            ok=not error,
            error=error[:500],
        )
    )


def _run_step(
    db: Session,
    *,
    step: str,
    schema: type[T],
    model: str,
    user_prompt: str,
    hints: dict | None = None,
    temperature: float = 0.2,
) -> T:
    prompt = get_prompt(step)
    ensure_daily_quota(db)
    client = get_llm_client()
    started = time.perf_counter()
    try:
        result, response = call_structured(
            client,
            step=step,
            system=prompt.system,
            user=user_prompt,
            schema=schema,
            model=model,
            temperature=temperature,
            hints=hints,
        )
    except LLMError as exc:
        record_usage(db, step=step, model=model, response=None, error=str(exc))
        db.commit()
        raise
    except Exception as exc:
        record_usage(db, step=step, model=model, response=None, error=str(exc))
        db.commit()
        raise
    db.add(
        LLMUsage(
            request_id=response.request_id,
            step=step,
            model=response.model,
            prompt_tokens=response.prompt_tokens,
            completion_tokens=response.completion_tokens,
            total_tokens=response.total_tokens,
            latency_ms=response.latency_ms or int((time.perf_counter() - started) * 1000),
            mock=response.mock,
            ok=True,
        )
    )
    db.commit()
    return result


# --------------------------------------------------------------------------
# 步骤一：简历结构化
# --------------------------------------------------------------------------
def extract_profile(db: Session, resume: Resume, *, force: bool = False) -> dict:
    if resume.profile_json and not force:
        return resume.profile_json

    prompt = get_prompt("resume_extract")
    user = prompt.render(raw_text=resume.raw_text[:24000])
    key = cache_key(resume.text_hash, prompt.version, settings.model_fast, settings.mock_llm)

    cached = db.scalar(select(Resume).where(Resume.text_hash == resume.text_hash, Resume.profile_json.is_not(None)))
    if cached and cached.id != resume.id and not force:
        resume.profile_json = cached.profile_json
        resume.parse_status = "ok"
        db.commit()
        return resume.profile_json

    try:
        profile = _run_step(
            db,
            step="resume_extract",
            schema=ResumeProfile,
            model=settings.model_fast,
            user_prompt=user,
            hints={"raw_text": resume.raw_text},
            temperature=0.1,
        )
    except Exception as exc:
        resume.parse_status = "failed"
        resume.parse_error = str(exc)[:500]
        db.commit()
        raise

    resume.profile_json = profile.model_dump()
    resume.parse_status = "ok"
    resume.parse_error = ""
    resume.text_hash = resume.text_hash or _hash_text(resume.raw_text)
    db.commit()
    _ = key  # 保留键结构，便于未来切换为显式缓存表
    return resume.profile_json


# --------------------------------------------------------------------------
# 步骤二：匹配分析
# --------------------------------------------------------------------------
def run_match(db: Session, application: Application, *, force: bool = False) -> Analysis:
    job: Job | None = db.get(Job, application.job_id)
    resume: Resume = application.resume
    if job is None:
        raise ValueError("岗位不存在")
    if not resume.profile_json:
        extract_profile(db, resume)

    versions = prompt_versions()
    key = cache_key(
        "match",
        resume.text_hash or _hash_text(resume.raw_text),
        job.title,
        job.requirements_json,
        job.weights_json,
        versions.get("match"),
        settings.model_main,
        settings.mock_llm,
    )

    if not force:
        hit = db.scalar(
            select(Analysis)
            .where(Analysis.cache_key == key)
            .order_by(Analysis.id.desc())
            .limit(1)
        )
        if hit:
            clone = Analysis(
                application_id=application.id,
                report_json=hit.report_json,
                model=hit.model,
                prompt_version=hit.prompt_version,
                cache_key=key,
                cached=True,
                duration_ms=0,
                mock=hit.mock,
            )
            db.add(clone)
            db.commit()
            db.refresh(clone)
            return clone

    prompt = get_prompt("match")
    user = prompt.render(
        job_title=job.title,
        job_dept=job.dept or "未标注",
        job_level=job.level or "未标注",
        job_requirements=json.dumps(job.requirements_json, ensure_ascii=False, indent=2),
        job_description=(job.description or "（未提供）")[:4000],
        profile_json=json.dumps(resume.profile_json, ensure_ascii=False, indent=2),
    )

    started = time.perf_counter()
    report = _run_step(
        db,
        step="match",
        schema=MatchReport,
        model=settings.model_main,
        user_prompt=user,
        hints={
            "profile": resume.profile_json,
            "job": {
                "title": job.title,
                "level": job.level,
                "requirements": job.requirements_json,
                "weights": job.weights_json,
            },
        },
        temperature=0.2,
    )
    duration = int((time.perf_counter() - started) * 1000)

    analysis = Analysis(
        application_id=application.id,
        report_json=report.model_dump(),
        model=settings.model_main,
        prompt_version=versions.get("match", ""),
        cache_key=key,
        cached=False,
        duration_ms=duration,
        mock=settings.mock_llm,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return analysis


# --------------------------------------------------------------------------
# 步骤三：学习计划
# --------------------------------------------------------------------------
def build_plan(db: Session, analysis: Analysis, params: dict, *, force: bool = False) -> Plan:
    job: Job = analysis.application.job
    report = analysis.report_json or {}
    versions = prompt_versions()
    key = cache_key(
        "plan",
        analysis.report_json.get("missing_skills"),
        analysis.report_json.get("score"),
        params,
        versions.get("plan"),
        settings.model_main,
        settings.mock_llm,
    )

    if not force:
        hit = db.scalar(
            select(Plan).where(Plan.cache_key == key).order_by(Plan.id.desc()).limit(1)
        )
        if hit:
            clone = Plan(
                analysis_id=analysis.id,
                params_json=params,
                plan_json=hit.plan_json,
                model=hit.model,
                cache_key=key,
                cached=True,
                mock=hit.mock,
            )
            db.add(clone)
            db.commit()
            db.refresh(clone)
            return clone

    prompt = get_prompt("plan")
    user = prompt.render(
        weekly_hours=params.get("weekly_hours", 10),
        target_weeks=params.get("target_weeks", 8),
        level=params.get("level", "有基础"),
        focus="、".join(params.get("focus") or []) or "无特定偏好",
        job_title=job.title if job else "目标岗位",
        score=report.get("score", 0),
        missing_skills=json.dumps(report.get("missing_skills", []), ensure_ascii=False, indent=2),
        strengths=json.dumps(report.get("strengths", []), ensure_ascii=False, indent=2),
    )

    started = time.perf_counter()
    plan = _run_step(
        db,
        step="plan",
        schema=LearningPlan,
        model=settings.model_main,
        user_prompt=user,
        hints={
            "missing": report.get("missing_skills", []),
            "weekly_hours": params.get("weekly_hours", 10),
            "target_weeks": params.get("target_weeks", 8),
            "level": params.get("level", "有基础"),
        },
        temperature=0.3,
    )
    duration = int((time.perf_counter() - started) * 1000)

    record = Plan(
        analysis_id=analysis.id,
        params_json=params,
        plan_json=plan.model_dump(),
        model=settings.model_main,
        cache_key=key,
        cached=False,
        duration_ms=duration,
        mock=settings.mock_llm,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def build_gap_requirement(db: Session, analysis: Analysis, gap: dict, *, force: bool = False) -> GapRequirement:
    """把匹配报告里的某个技能缺口转成一句话学习需求（供 BiliPath 使用）。

    - 用轻量模型（qwen3.8-flash），输入只有几条字段，成本极低；
    - 结果仍走 Pydantic 契约（requirement 4–500 字），失败会自动重试；
    - 同一缺口重复点击会复用本次进程内的缓存，避免重复计费。
    """
    job = analysis.application.job if analysis.application else None
    prompt = get_prompt("gap_requirement")
    cache = _gap_requirement_cache
    key = cache_key(
        "gap_requirement",
        analysis.id,
        gap.get("name"),
        gap.get("why"),
        prompt.version,
        settings.model_fast,
        settings.mock_llm,
    )
    if not force and key in cache:
        return cache[key]

    user = prompt.render(
        job_title=job.title if job else "目标岗位",
        gap_name=gap.get("name", ""),
        priority=gap.get("priority", "P1"),
        why=gap.get("why", "") or "岗位要求中明确提到，简历侧缺少可验证证据",
        jd_evidence=gap.get("jd_evidence", "") or "（岗位要求未给出原文）",
        resume_note="简历中未体现可验证的相关经历",
    )
    result = _run_step(
        db,
        step="gap_requirement",
        schema=GapRequirement,
        model=settings.model_fast,
        user_prompt=user,
        hints={"gap_name": gap.get("name", "")},
        temperature=0.4,
    )
    if len(cache) > 500:
        cache.clear()
    cache[key] = result
    return result


# 进程内缓存：同一缺口不必每次点都重新调模型
_gap_requirement_cache: dict[str, GapRequirement] = {}


def usage_summary(db: Session, limit: int = 20) -> dict:
    rows = db.scalars(select(LLMUsage).order_by(LLMUsage.id.desc())).all()
    total = len(rows)
    live = [r for r in rows if not r.mock]
    by_model: dict[str, int] = {}
    for row in rows:
        by_model[row.model or "unknown"] = by_model.get(row.model or "unknown", 0) + (
            row.total_tokens or 0
        )
    return {
        "total_calls": total,
        "live_calls": len(live),
        "mock_calls": total - len(live),
        "prompt_tokens": sum(r.prompt_tokens or 0 for r in rows),
        "completion_tokens": sum(r.completion_tokens or 0 for r in rows),
        "total_tokens": sum(r.total_tokens or 0 for r in rows),
        "by_model": by_model,
        "recent": [
            {
                "id": r.id,
                "step": r.step,
                "model": r.model,
                "request_id": r.request_id,
                "total_tokens": r.total_tokens,
                "latency_ms": r.latency_ms,
                "mock": r.mock,
                "ok": r.ok,
                "error": r.error,
                "created_at": r.created_at.isoformat() if r.created_at else "",
            }
            for r in rows[:limit]
        ],
    }