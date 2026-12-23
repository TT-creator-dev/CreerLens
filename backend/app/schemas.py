"""Pydantic 契约：既是 API 出入参，也是 LLM 结构化输出的校验模型。"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# --------------------------------------------------------------------------
# LLM 步骤一：简历结构化
# --------------------------------------------------------------------------
class Skill(BaseModel):
    name: str = Field(description="技能名，如 Python / React")
    level: Literal["了解", "熟悉", "熟练", "精通", "未知"] = "未知"
    years: float | None = Field(default=None, description="相关年限，未知填 null")
    evidence: str = Field(default="", description="简历原文依据片段")


class Education(BaseModel):
    school: str = ""
    major: str = ""
    degree: str = ""
    start: str = ""
    end: str = ""


class Experience(BaseModel):
    company: str = ""
    title: str = ""
    start: str = ""
    end: str = ""
    summary: str = ""
    highlights: list[str] = Field(default_factory=list)


class Project(BaseModel):
    name: str = ""
    role: str = ""
    tech: list[str] = Field(default_factory=list)
    summary: str = ""
    highlights: list[str] = Field(default_factory=list)


class ResumeProfile(BaseModel):
    name: str = ""
    headline: str = Field(default="", description="一句话自我定位")
    years_of_experience: float = 0
    educations: list[Education] = Field(default_factory=list)
    experiences: list[Experience] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    skills: list[Skill] = Field(default_factory=list)
    certificates: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    summary: str = ""


# --------------------------------------------------------------------------
# LLM 步骤二：匹配分析
# --------------------------------------------------------------------------
class Requirement(BaseModel):
    name: str = Field(description="要求项，如 熟悉 React 生态")
    must_have: bool = True
    weight: float = Field(default=1.0, ge=0, le=3)


class DimensionScore(BaseModel):
    key: Literal["hard_skill", "experience", "project", "education", "soft_skill"]
    label: str
    weight: float = Field(ge=0, le=1)
    score: float = Field(ge=0, le=100)
    reason: str = ""


class SkillGap(BaseModel):
    name: str
    priority: Literal["P0", "P1", "P2"] = "P1"
    why: str = ""
    jd_evidence: str = Field(default="", description="岗位要求中的原文依据")


class Evidence(BaseModel):
    claim: str
    quote: str = Field(description="简历原文引用，必须逐字来自简历")
    strength: Literal["strong", "medium", "weak"] = "medium"


class MatchReport(BaseModel):
    score: float = Field(ge=0, le=100, description="综合匹配度")
    verdict: str = Field(description="一句话结论，措辞中性，不得出现淘汰/不通过")
    dimensions: list[DimensionScore] = Field(min_length=1)
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[SkillGap] = Field(default_factory=list)
    strengths: list[Evidence] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    advice: str = ""

    @field_validator("verdict", "advice")
    @classmethod
    def _no_rejection_language(cls, v: str) -> str:
        banned = ("淘汰", "不通过", "不合格", "拒绝录用", "不予录用")
        if any(word in v for word in banned):
            raise ValueError("结论措辞不得包含淘汰/拒绝类表达，应保持求职辅助口吻")
        return v


# --------------------------------------------------------------------------
# LLM 步骤三：学习计划
# --------------------------------------------------------------------------
class Resource(BaseModel):
    name: str = Field(description="资源名，如 MDN Web Docs / 官方文档")
    search_hint: str = Field(default="", description="检索关键词，禁止编造 URL")
    kind: Literal["doc", "course", "book", "practice", "community"] = "doc"


class PlanTask(BaseModel):
    title: str
    type: Literal["learn", "practice", "build", "review"] = "learn"
    est_hours: float = Field(gt=0, le=200)
    resource: Resource | None = None
    deliverable: str = Field(default="", description="可验收的产出物")


class Milestone(BaseModel):
    name: str
    check: str = Field(description="如何判断达成")


class PlanPhase(BaseModel):
    name: str
    goal: str
    weeks: float = Field(gt=0)
    tasks: list[PlanTask] = Field(min_length=1)
    milestone: Milestone


class LearningPlan(BaseModel):
    summary: str
    total_weeks: float
    total_hours: float
    weekly_hours: float
    phases: list[PlanPhase] = Field(min_length=1)
    portfolio_project: str = ""
    review_points: list[str] = Field(default_factory=list)
    disclaimer: str = "本计划由大模型生成，仅供学习参考"


class GapRequirement(BaseModel):
    """技能缺口 → 一句话学习需求（喂给 BiliPath 生成知识大纲）。"""

    requirement: str = Field(min_length=4, max_length=500)

    @field_validator("requirement")
    @classmethod
    def _strip_and_check(cls, v: str) -> str:
        text = " ".join(v.split())
        if len(text) < 4:
            raise ValueError("需求描述过短（至少 4 个字）")
        if len(text) > 500:
            raise ValueError("需求描述过长（最多 500 个字）")
        return text


class GapRequirementIn(BaseModel):
    gap_name: str = Field(min_length=1, max_length=200)


class GapRequirementOut(BaseModel):
    gap_name: str
    requirement: str
    model: str
    mock: bool


# --------------------------------------------------------------------------
# API 出入参
# --------------------------------------------------------------------------
class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    display_name: str = Field(default="", max_length=120)
    role: Literal["candidate", "hr"] = "candidate"


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    display_name: str
    role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class JobIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    dept: str = ""
    level: str = ""
    location: str = ""
    salary_range: str = ""
    description: str = ""
    requirements: list[Requirement] = Field(default_factory=list)
    weights: dict[str, float] = Field(default_factory=dict)


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    dept: str
    level: str
    location: str
    salary_range: str
    description: str
    requirements_json: list[dict[str, Any]]
    weights_json: dict[str, Any]
    is_seed: bool
    created_at: datetime


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    filename: str
    size_bytes: int
    parse_status: str
    parse_error: str
    profile_json: dict[str, Any] | None
    created_at: datetime


class ApplicationIn(BaseModel):
    job_id: int
    resume_id: int


class ApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    job_id: int
    resume_id: int
    status: str
    created_at: datetime
    job_title: str = ""
    match_score: float | None = None


class AnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    application_id: int
    report_json: dict[str, Any]
    model: str
    prompt_version: str
    cached: bool
    mock: bool
    duration_ms: int
    created_at: datetime


class PlanIn(BaseModel):
    weekly_hours: float = Field(default=10, gt=0, le=80)
    target_weeks: float = Field(default=8, gt=0, le=52)
    level: Literal["零基础", "有基础", "进阶"] = "有基础"
    focus: list[str] = Field(default_factory=list, description="优先补哪些缺口（技能名）")


class PlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    analysis_id: int
    plan_json: dict[str, Any]
    params_json: dict[str, Any]
    model: str
    cached: bool
    mock: bool
    duration_ms: int
    created_at: datetime


class UsageSummary(BaseModel):
    total_calls: int
    live_calls: int
    mock_calls: int
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    by_model: dict[str, int]
    recent: list[dict[str, Any]]