"""离线样例数据生成器（MOCK_LLM=1）。

设计目标：不联网也能演示完整闭环，且结果随"简历内容 + 岗位要求"变化，
而不是永远返回同一份写死的 JSON。逻辑刻意保持确定性，方便 CI 断言。
"""

from __future__ import annotations

import re
from typing import Any

# 技能词典：key 为规范名，value 为可用于匹配的别名（小写）
SKILL_LEXICON: dict[str, list[str]] = {
    "Python": ["python"],
    "Java": ["java"],
    "Go": ["golang", " go ", "go语言"],
    "TypeScript": ["typescript", " ts "],
    "JavaScript": ["javascript", "js", "es6"],
    "React": ["react"],
    "Vue": ["vue", "vue3", "vue.js"],
    "Node.js": ["node", "nodejs", "node.js"],
    "Spring Boot": ["spring", "springboot", "spring boot"],
    "Django": ["django"],
    "FastAPI": ["fastapi"],
    "Flask": ["flask"],
    "MySQL": ["mysql"],
    "PostgreSQL": ["postgres", "postgresql", "pgsql"],
    "Redis": ["redis"],
    "Kafka": ["kafka"],
    "Docker": ["docker", "容器化"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Linux": ["linux", "unix"],
    "Git": ["git"],
    "机器学习": ["机器学习", "machine learning", "ml"],
    "深度学习": ["深度学习", "deep learning"],
    "PyTorch": ["pytorch", "torch"],
    "TensorFlow": ["tensorflow"],
    "大模型": ["大模型", "llm", "transformer", "gpt", "微调", "rag"],
    "SQL": ["sql"],
    "Spark": ["spark"],
    "Flink": ["flink"],
    "Hadoop": ["hadoop", "hive"],
    "数据仓库": ["数仓", "数据仓库", "data warehouse"],
    "算法": ["算法", "algorithm", "leetcode"],
    "数据结构": ["数据结构", "data structure"],
    "微服务": ["微服务", "microservice", "service mesh"],
    "性能优化": ["性能优化", "压测", "调优"],
    "测试": ["测试", "pytest", "junit", "自动化测试"],
    "产品设计": ["产品", "prd", "需求分析"],
    "数据分析": ["数据分析", "pandas", "bi", "指标"],
}

DEGREE_SCORE = {"博士": 95, "硕士": 85, "本科": 72, "学士": 72, "大专": 60, "专科": 60}
LEVEL_YEARS = {"实习": 0.5, "初级": 1.0, "中级": 2.0, "高级": 4.0, "资深": 5.0, "专家": 6.0}
DEFAULT_WEIGHTS = {
    "hard_skill": 0.45,
    "experience": 0.2,
    "project": 0.15,
    "education": 0.1,
    "soft_skill": 0.1,
}
DIM_LABELS = {
    "hard_skill": "硬性技能",
    "experience": "工作经验",
    "project": "项目深度",
    "education": "教育背景",
    "soft_skill": "综合素养",
}


# 与 prompt 中的禁令保持一致：这些属性一律不进结构化结果
SENSITIVE_PATTERNS = re.compile(
    r"(?:男|女)性?|(?:\d{1,2})\s*岁|已婚|未婚|未育|已育|党员|团员|汉族|少数民族|身高\d+|体重\d+"
)


def _sanitize(text: str) -> str:
    """Mock 也遵守同一套隐私红线：敏感属性直接抹掉，避免演示时被质疑。"""
    cleaned = SENSITIVE_PATTERNS.sub("", text or "")
    return re.sub(r"\s{2,}", " ", cleaned).strip(" ，,、;；")


def _norm(text: str) -> str:
    return f" {(text or '').lower()} "


def detect_skills(text: str) -> list[str]:
    haystack = _norm(text)
    found: list[str] = []
    for canonical, aliases in SKILL_LEXICON.items():
        if any(alias in haystack for alias in aliases):
            found.append(canonical)
    return found


def _skills_from_requirement(name: str) -> list[str]:
    return detect_skills(name)


# --------------------------------------------------------------------------
# 步骤一：简历结构化
# --------------------------------------------------------------------------
def build_profile(hints: dict[str, Any]) -> dict[str, Any]:
    raw = str(hints.get("raw_text", ""))
    skills = detect_skills(raw)

    years = 0.0
    for pattern in (r"(\d+(?:\.\d+)?)\s*年.{0,6}(?:经验|工作)", r"工作年限[：:\s]*(\d+)"):
        match = re.search(pattern, raw)
        if match:
            years = float(match.group(1))
            break

    degree = next((d for d in DEGREE_SCORE if d in raw), "")
    school_match = re.search(r"([\u4e00-\u9fa5]{2,20}(?:大学|学院|University))", raw)
    name_match = re.search(r"(?:姓名|Name)[：:\s]*([\u4e00-\u9fa5A-Za-z]{2,20})", raw)

    highlights = [
        _sanitize(line.strip(" ・-*")) for line in raw.splitlines() if len(line.strip()) > 18
    ][:4]
    highlights = [h for h in highlights if h]
    summary = _sanitize(highlights[0] if highlights else raw[:80])[:120]

    return {
        "name": _sanitize(name_match.group(1)) if name_match else "",
        "headline": f"{years:g} 年经验 · {'/'.join(skills[:3])}" if skills else "求职者",
        "years_of_experience": years,
        "educations": (
            [
                {
                    "school": school_match.group(1) if school_match else "",
                    "major": "",
                    "degree": degree,
                    "start": "",
                    "end": "",
                }
            ]
            if school_match or degree
            else []
        ),
        "experiences": [],
        "projects": [
            {
                "name": "简历中的项目经历",
                "role": "",
                "tech": skills[:4],
                "summary": summary,
                "highlights": highlights[:2],
            }
        ]
        if highlights
        else [],
        "skills": [
            {"name": s, "level": "熟悉", "years": years or None, "evidence": f"简历中出现「{s}」"}
            for s in skills
        ],
        "certificates": [],
        "languages": ["中文"],
        "summary": summary,
    }


# --------------------------------------------------------------------------
# 步骤二：匹配分析
# --------------------------------------------------------------------------
def build_report(hints: dict[str, Any]) -> dict[str, Any]:
    profile = hints.get("profile") or {}
    job = hints.get("job") or {}
    resume_skills = {s.get("name", "") for s in profile.get("skills", [])}
    requirements = job.get("requirements") or []

    matched: list[str] = []
    missing: list[dict[str, Any]] = []
    total_weight = 0.0
    hit_weight = 0.0

    for req in requirements:
        name = str(req.get("name", ""))
        weight = float(req.get("weight", 1.0) or 1.0) * (1.5 if req.get("must_have", True) else 1.0)
        total_weight += weight
        req_skills = _skills_from_requirement(name)
        if req_skills and set(req_skills) & resume_skills:
            hit_weight += weight
            matched.extend(s for s in req_skills if s in resume_skills)
        else:
            missing.append(
                {
                    "name": req_skills[0] if req_skills else name[:40],
                    "priority": "P0" if req.get("must_have", True) else "P1",
                    "why": f"岗位要求「{name}」，简历中未体现可验证的经历",
                    "jd_evidence": name,
                }
            )

    hard = round(hit_weight / total_weight * 100, 1) if total_weight else 60.0

    level = str(job.get("level", "中级"))
    required_years = next((v for k, v in LEVEL_YEARS.items() if k in level), 2.0)
    years = float(profile.get("years_of_experience") or 0)
    experience = round(min(100.0, years / required_years * 100), 1) if required_years else 60.0

    project_count = len(profile.get("projects") or [])
    project = round(min(100.0, 45 + project_count * 15 + years * 6), 1)

    degrees = [e.get("degree", "") for e in profile.get("educations") or []]
    degree = next((d for d in degrees if d in DEGREE_SCORE), "")
    education = float(DEGREE_SCORE.get(degree, 55))

    soft = round(min(100.0, 55 + len(resume_skills) * 3 + (5 if profile.get("languages") else 0)), 1)

    raw_scores = {
        "hard_skill": hard,
        "experience": experience,
        "project": project,
        "education": education,
        "soft_skill": soft,
    }
    weights = {**DEFAULT_WEIGHTS, **(job.get("weights") or {})}
    total = sum(raw_scores[k] * float(weights.get(k, 0)) for k in raw_scores)
    total = round(max(5.0, min(98.0, total)), 1)

    strengths = [
        {
            "claim": f"具备 {s} 相关经历",
            "quote": f"简历中出现「{s}」",
            "strength": "strong" if index < 2 else "medium",
        }
        for index, s in enumerate(dict.fromkeys(matched))
    ][:4]

    top_gap = missing[0]["name"] if missing else ""
    if missing:
        verdict = (
            f"与「{job.get('title', '目标岗位')}」的核心要求部分吻合，"
            f"优先补齐 {top_gap} 后匹配度会明显提升。"
        )
        advice = "建议先用 2-4 周补齐 P0 缺口并做一个可展示的小项目，再针对性改写简历中的成果量化表达。"
    else:
        verdict = f"与「{job.get('title', '目标岗位')}」的要求高度吻合，重点转为把项目讲深、把结果量化。"
        advice = "硬性要求已基本覆盖，建议用 STAR 结构重写项目段落，并为每段补一个可量化的结果指标。"
    return {
        "score": total,
        "verdict": verdict,
        "dimensions": [
            {
                "key": key,
                "label": DIM_LABELS[key],
                "weight": round(float(weights.get(key, DEFAULT_WEIGHTS[key])), 2),
                "score": raw_scores[key],
                "reason": {
                    "hard_skill": f"{len(matched)} 项要求已覆盖，{len(missing)} 项待补",
                    "experience": f"简历显示约 {years:g} 年经验，岗位期望 {required_years:g} 年",
                    "project": f"可识别的项目/成果 {project_count} 段",
                    "education": f"学历信息：{degree or '未识别'}",
                    "soft_skill": f"技能面覆盖 {len(resume_skills)} 项",
                }[key],
            }
            for key in raw_scores
        ],
        "matched_skills": list(dict.fromkeys(matched)),
        "missing_skills": missing[:8],
        "strengths": strengths,
        "risks": [
            f"「{m['name']}」在简历中缺少可验证证据，面试时容易被追问" for m in missing[:3]
        ],
        "advice": advice,
    }


# --------------------------------------------------------------------------
# 步骤三：学习计划
# --------------------------------------------------------------------------
def build_plan(hints: dict[str, Any]) -> dict[str, Any]:
    missing = hints.get("missing") or []
    weekly_hours = float(hints.get("weekly_hours") or 10)
    target_weeks = float(hints.get("target_weeks") or 8)
    level = str(hints.get("level") or "有基础")

    gaps = [m.get("name", "") for m in missing][:6] or ["岗位核心技能"]
    teach_hours = max(2.0, weekly_hours * target_weeks * 0.55 / len(gaps))
    build_hours = max(4.0, weekly_hours * target_weeks * 0.3)

    learn_tasks = [
        {
            "title": f"补齐 {gap}：从概念到可演示的动手练习",
            "type": "learn",
            "est_hours": round(teach_hours, 1),
            "resource": {"name": f"{gap} 官方文档 / 经典教程", "search_hint": f"{gap} 入门 教程", "kind": "doc"},
            "deliverable": f"一份 {gap} 学习笔记 + 3 道动手练习",
        }
        for gap in gaps
    ]
    practice_tasks = [
        {
            "title": f"{gap} 专项练习：复刻一个典型场景",
            "type": "practice",
            "est_hours": round(teach_hours * 0.6, 1),
            "resource": {"name": "LeetCode / 官方示例 / 开源项目 issue", "search_hint": f"{gap} 实战 练习", "kind": "practice"},
            "deliverable": f"{gap} 练习代码仓库（含 README）",
        }
        for gap in gaps[:3]
    ]

    phase1_weeks = round(target_weeks * 0.35, 1) or 1.0
    phase2_weeks = round(target_weeks * 0.4, 1) or 1.0
    phase3_weeks = max(0.5, round(target_weeks - phase1_weeks - phase2_weeks, 1))

    return {
        "summary": (
            f"面向「{level}」基础，按每周 {weekly_hours:g} 小时、共 {target_weeks:g} 周安排；"
            f"前段补 {len(gaps)} 个关键缺口，中段用一个完整项目串起来，末段复盘与面试化表达。"
        ),
        "total_weeks": target_weeks,
        "total_hours": round(weekly_hours * target_weeks, 1),
        "weekly_hours": weekly_hours,
        "phases": [
            {
                "name": "阶段一 · 补齐硬性缺口",
                "goal": f"把 {('、'.join(gaps[:3]))} 从「没接触」推进到「能讲清楚 + 能写出来」",
                "weeks": phase1_weeks,
                "tasks": learn_tasks,
                "milestone": {
                    "name": "缺口清单第一轮闭环",
                    "check": "每个缺口都能用自己的话讲清核心概念，并附一段可运行代码",
                },
            },
            {
                "name": "阶段二 · 项目串讲",
                "goal": "做一个能放进简历、可演示、可追问细节的项目",
                "weeks": phase2_weeks,
                "tasks": [
                    *practice_tasks,
                    {
                        "title": "设计并实现一个岗位相关的完整小项目",
                        "type": "build",
                        "est_hours": round(build_hours, 1),
                        "resource": {"name": "开源项目参考 + 官方最佳实践", "search_hint": f"{gaps[0]} 项目 实战", "kind": "practice"},
                        "deliverable": "可运行的项目仓库：README、架构图、演示动图、部署说明",
                    },
                ],
                "milestone": {
                    "name": "可演示项目 v1",
                    "check": "能在 5 分钟内讲清背景、方案、难点与量化结果",
                },
            },
            {
                "name": "阶段三 · 复盘与表达",
                "goal": "把学习成果翻译成简历语言与面试答案",
                "weeks": phase3_weeks,
                "tasks": [
                    {
                        "title": "重写简历中的项目段落（STAR + 量化）",
                        "type": "review",
                        "est_hours": round(max(2.0, weekly_hours * 0.5), 1),
                        "resource": {"name": "STAR 法则写作指南", "search_hint": "STAR 法则 简历 量化", "kind": "doc"},
                        "deliverable": "简历 v2（项目段落含指标）",
                    },
                    {
                        "title": "针对缺口技能准备 10 个高频面试题",
                        "type": "review",
                        "est_hours": round(max(2.0, weekly_hours * 0.5), 1),
                        "resource": {"name": "岗位面经与官方 FAQ", "search_hint": f"{gaps[0]} 面试 高频题", "kind": "community"},
                        "deliverable": "一份面试题自答文档",
                    },
                ],
                "milestone": {"name": "投递就绪", "check": "简历 v2 + 项目演示 + 高频题自答三件套齐备"},
            },
        ],
        "portfolio_project": f"围绕「{gaps[0]}」做一个端到端小项目，覆盖需求、实现、测试、部署四个环节。",
        "review_points": [
            "每两周对照缺口清单打勾，未完成项顺延而不是整体重排",
            "项目阶段结束做一次 5 分钟自述录音，检查表达是否清楚",
        ],
        "disclaimer": "本计划由模型基于简历与岗位描述生成，仅供学习参考；请结合自身时间与目标调整。",
    }


def respond(step: str, hints: dict[str, Any] | None = None) -> dict[str, Any]:
    hints = hints or {}
    if step == "resume_extract":
        return build_profile(hints)
    if step == "match":
        return build_report(hints)
    if step == "plan":
        return build_plan(hints)
    if step == "gap_requirement":
        gap = str(hints.get("gap_name") or "这项技能").strip()
        return {"requirement": f"我想系统学习 {gap}，能独立完成一个可演示的小项目并讲清其中的关键取舍。"}
    raise ValueError(f"未知的 mock 步骤: {step}")