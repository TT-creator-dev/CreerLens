"""LLM 契约层与业务函数单元测试（不依赖网络与数据库）。"""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from app.llm import mock_data
from app.llm.client import BaseLLMClient, LLMRequest, LLMResponse
from app.llm.structured import LLMContractError, call_structured, parse_json
from app.schemas import LearningPlan, MatchReport
from app.services import exporter
from app.services.pipeline import cache_key


class _ScriptedClient(BaseLLMClient):
    """按脚本依次返回预设文本，用来验证重试与错误回灌。"""

    name = "scripted"

    def __init__(self, replies: list[str]) -> None:
        self.replies = replies
        self.calls: list[LLMRequest] = []

    def chat(self, request: LLMRequest) -> LLMResponse:
        self.calls.append(request)
        text = self.replies.pop(0) if self.replies else "{}"
        return LLMResponse(text=text, model=request.model, total_tokens=1)


GOOD_REPORT = {
    "score": 66,
    "verdict": "基础扎实，补齐 K8s 后可以冲一冲",
    "dimensions": [
        {"key": "hard_skill", "label": "硬性技能", "weight": 0.45, "score": 70, "reason": "覆盖 4/6"},
        {"key": "experience", "label": "工作经验", "weight": 0.2, "score": 60, "reason": "3 年"},
    ],
    "matched_skills": ["Python"],
    "missing_skills": [
        {"name": "Kubernetes", "priority": "P0", "why": "岗位要求", "jd_evidence": "有 K8s 经验"}
    ],
    "strengths": [{"claim": "有 FastAPI 经验", "quote": "使用 FastAPI 开发接口", "strength": "strong"}],
    "risks": ["K8s 无实践"],
    "advice": "先做一个 K8s 部署 demo",
}


def test_parse_json_strips_code_fence() -> None:
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}


def test_parse_json_raises_on_garbage() -> None:
    with pytest.raises(ValueError):
        parse_json("模型说：这题我不会")


def test_call_structured_retries_with_error_feedback() -> None:
    client = _ScriptedClient(["这不是 JSON", json.dumps(GOOD_REPORT, ensure_ascii=False)])
    result, response = call_structured(
        client, step="match", system="s", user="u", schema=MatchReport, model="qwen3.7-plus"
    )
    assert result.score == 66
    assert len(client.calls) == 2
    # 第二次调用应把上一次的错误回灌给模型
    assert "上一次输出不合格" in client.calls[1].user


def test_call_structured_raises_after_max_attempts() -> None:
    client = _ScriptedClient(["{}", "{}", "{}"])
    with pytest.raises(LLMContractError):
        call_structured(
            client, step="match", system="s", user="u", schema=MatchReport, model="m", max_attempts=3
        )


def test_report_rejects_rejection_language() -> None:
    bad = dict(GOOD_REPORT)
    bad["verdict"] = "综合评估：建议淘汰"
    with pytest.raises(ValidationError):
        MatchReport.model_validate(bad)


def test_mock_report_reflects_resume_skills() -> None:
    profile = mock_data.build_profile(
        {"raw_text": "3 年 Python 经验，熟悉 FastAPI、Redis、Docker，本科"}
    )
    job = {
        "title": "后端工程师",
        "level": "中级",
        "requirements": [
            {"name": "熟悉 Python", "must_have": True, "weight": 1.0},
            {"name": "熟悉 Kubernetes", "must_have": True, "weight": 1.0},
        ],
        "weights": {},
    }
    report = mock_data.build_report({"profile": profile, "job": job})
    assert "Python" in report["matched_skills"]
    assert any(g["name"] == "Kubernetes" for g in report["missing_skills"])


def test_mock_plan_respects_hour_budget() -> None:
    plan = mock_data.build_plan(
        {"missing": [{"name": "Kubernetes"}], "weekly_hours": 8, "target_weeks": 6}
    )
    confirmed = LearningPlan.model_validate(plan)
    assert confirmed.total_hours == 48
    assert abs(sum(p.weeks for p in confirmed.phases) - 6) < 0.5
    assert all(task.est_hours <= 200 for phase in confirmed.phases for task in phase.tasks)


def test_mock_profile_ignores_sensitive_attributes() -> None:
    profile = mock_data.build_profile(
        {"raw_text": "女，28 岁，已婚未育。3 年 Python 开发经验，本科。"}
    )
    dumped = json.dumps(profile, ensure_ascii=False)
    for banned in ("已婚", "未育", "28 岁"):
        assert banned not in dumped


def test_cache_key_is_stable_and_sensitive() -> None:
    assert cache_key("a", {"b": 1}) == cache_key("a", {"b": 1})
    assert cache_key("a", {"b": 1}) != cache_key("a", {"b": 2})


def test_export_markdown_contains_key_sections() -> None:
    report = {
        "report_json": GOOD_REPORT,
        "model": "qwen3.7-plus",
        "prompt_version": "1.2.0",
        "created_at": "2026-01-01T00:00:00",
    }
    md = exporter.report_to_markdown("后端工程师", report, {"skills": [{"name": "Python"}]})
    assert "## 维度得分" in md
    assert "## 待补缺口" in md
    assert "不构成录用结论" in md

    plan_md = exporter.plan_to_markdown(
        {
            "plan_json": mock_data.build_plan(
                {"missing": [{"name": "Kubernetes"}], "weekly_hours": 10, "target_weeks": 8}
            )
        },
        "后端工程师",
    )
    assert "## 阶段一 · 补齐硬性缺口" in plan_md
    assert "里程碑" in plan_md


def test_prompt_templates_render_all_placeholders() -> None:
    from app.llm.prompts import get_prompt, prompt_versions

    versions = prompt_versions()
    assert set(versions) == {"resume_extract", "match", "plan", "gap_requirement"}
    match = get_prompt("match")
    text = match.render(
        job_title="后端",
        job_dept="平台",
        job_level="中级",
        job_requirements="[]",
        job_description="无",
        profile_json="{}",
    )
    assert "{{" not in text and "后端" in text

    gap = get_prompt("gap_requirement")
    gap_text = gap.render(
        job_title="后端",
        gap_name="Kubernetes",
        priority="P0",
        why="岗位要求容器编排",
        jd_evidence="熟悉 K8s",
        resume_note="简历未见",
    )
    assert "{{" not in gap_text and "Kubernetes" in gap_text