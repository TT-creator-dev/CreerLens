"""导出：Markdown（便于进 Git / 笔记）与打印级 HTML（浏览器另存为 PDF）。"""

from __future__ import annotations

from typing import Any

DIM_ORDER = ["hard_skill", "experience", "project", "education", "soft_skill"]


def _bar(score: float, width: int = 20) -> str:
    filled = max(0, min(width, round(score / 100 * width)))
    return "█" * filled + "·" * (width - filled)


def report_to_markdown(job_title: str, analysis: dict[str, Any], profile: dict[str, Any] | None = None) -> str:
    report = analysis.get("report_json", analysis)
    lines: list[str] = [
        f"# 简历匹配报告 · {job_title}",
        "",
        f"- 综合匹配度：**{report.get('score', 0)} / 100**",
        f"- 结论：{report.get('verdict', '')}",
        f"- 生成模型：`{analysis.get('model', '')}`（prompt 版本 {analysis.get('prompt_version', '')}）",
        f"- 生成时间：{analysis.get('created_at', '')}",
        "",
        "## 维度得分",
        "",
        "| 维度 | 权重 | 得分 | 依据 |",
        "| --- | --- | --- | --- |",
    ]
    for dim in report.get("dimensions", []):
        lines.append(
            f"| {dim.get('label', dim.get('key'))} | {dim.get('weight')} | "
            f"{dim.get('score')} | {dim.get('reason', '')} |"
        )

    lines += ["", "## 命中的技能", ""]
    matched = report.get("matched_skills") or []
    lines.append("、".join(matched) if matched else "（暂无）")

    lines += ["", "## 待补缺口", "", "| 技能 | 优先级 | 原因 | 岗位依据 |", "| --- | --- | --- | --- |"]
    for gap in report.get("missing_skills", []):
        lines.append(
            f"| {gap.get('name')} | {gap.get('priority')} | {gap.get('why', '')} | "
            f"{gap.get('jd_evidence', '')} |"
        )

    if report.get("strengths"):
        lines += ["", "## 优势（附简历原文依据）", ""]
        for item in report["strengths"]:
            lines.append(f"- **{item.get('claim')}** —— 「{item.get('quote')}」")

    if report.get("risks"):
        lines += ["", "## 面试可能被追问的点", ""]
        lines += [f"- {r}" for r in report["risks"]]

    if report.get("advice"):
        lines += ["", "## 下一步建议", "", report["advice"]]

    if profile:
        lines += ["", "## 简历画像摘要", ""]
        skills = "、".join(s.get("name", "") for s in profile.get("skills", []) if s.get("name"))
        lines.append(f"- 经验：约 {profile.get('years_of_experience', 0)} 年")
        lines.append(f"- 技能：{skills or '未识别'}")

    lines += ["", "---", "", "> 本报告由大模型生成，用于求职者自我诊断，不构成录用结论。"]
    return "\n".join(lines)


def plan_to_markdown(plan: dict[str, Any], job_title: str = "") -> str:
    data = plan.get("plan_json", plan)
    lines: list[str] = [
        f"# 学习计划 · {job_title}".rstrip(" ·"),
        "",
        data.get("summary", ""),
        "",
        f"- 周期：{data.get('total_weeks', 0)} 周 ｜ 每周投入：{data.get('weekly_hours', 0)} 小时 "
        f"｜ 总时长：{data.get('total_hours', 0)} 小时",
        "",
    ]
    for phase in data.get("phases", []):
        lines += [
            f"## {phase.get('name')}（{phase.get('weeks')} 周）",
            "",
            f"**目标**：{phase.get('goal', '')}",
            "",
            "| 任务 | 类型 | 预计小时 | 资源 | 产出物 |",
            "| --- | --- | --- | --- | --- |",
        ]
        for task in phase.get("tasks", []):
            resource = task.get("resource") or {}
            resource_text = resource.get("name", "") if isinstance(resource, dict) else ""
            lines.append(
                f"| {task.get('title')} | {task.get('type')} | {task.get('est_hours')} | "
                f"{resource_text} | {task.get('deliverable', '')} |"
            )
        milestone = phase.get("milestone") or {}
        lines += ["", f"> 里程碑：**{milestone.get('name', '')}** —— {milestone.get('check', '')}", ""]

    if data.get("portfolio_project"):
        lines += ["## 作品集项目", "", data["portfolio_project"], ""]
    if data.get("review_points"):
        lines += ["## 复盘检查点", ""] + [f"- {p}" for p in data["review_points"]] + [""]
    lines += ["---", "", f"> {data.get('disclaimer', '本计划由大模型生成，仅供参考。')}"]
    return "\n".join(lines)


def to_print_html(title: str, markdown_text: str) -> str:
    """极简 Markdown → HTML，仅覆盖本项目的标题/表格/列表/引用，用于浏览器打印为 PDF。"""
    body: list[str] = []
    in_table = False
    for line in markdown_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("|"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if all(set(c) <= {"-", ":", " "} and c for c in cells):
                continue
            if not in_table:
                body.append("<table>")
                in_table = True
                body.append("<tr>" + "".join(f"<th>{c}</th>" for c in cells) + "</tr>")
            else:
                body.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
            continue
        if in_table:
            body.append("</table>")
            in_table = False
        if stripped.startswith("### "):
            body.append(f"<h3>{stripped[4:]}</h3>")
        elif stripped.startswith("## "):
            body.append(f"<h2>{stripped[3:]}</h2>")
        elif stripped.startswith("# "):
            body.append(f"<h1>{stripped[2:]}</h1>")
        elif stripped.startswith("> "):
            body.append(f"<blockquote>{stripped[2:]}</blockquote>")
        elif stripped.startswith("- "):
            body.append(f"<li>{stripped[2:]}</li>")
        elif stripped:
            body.append(f"<p>{stripped}</p>")
    if in_table:
        body.append("</table>")
    html = "\n".join(body).replace("**", "")
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>{title}</title>
<style>
  body {{ font-family: "PingFang SC", "Microsoft YaHei", system-ui, sans-serif;
         max-width: 820px; margin: 40px auto; padding: 0 24px; color: #1f2937; line-height: 1.7; }}
  h1 {{ font-size: 26px; border-bottom: 3px solid #4f46e5; padding-bottom: 10px; }}
  h2 {{ font-size: 19px; margin-top: 28px; color: #312e81; }}
  table {{ border-collapse: collapse; width: 100%; margin: 12px 0; font-size: 14px; }}
  th, td {{ border: 1px solid #d1d5db; padding: 7px 10px; text-align: left; vertical-align: top; }}
  th {{ background: #eef2ff; }}
  blockquote {{ margin: 10px 0; padding: 8px 14px; background: #f5f3ff; border-left: 4px solid #8b5cf6; }}
  li {{ margin: 4px 0 4px 18px; }}
  @media print {{ body {{ margin: 0; }} h2 {{ page-break-after: avoid; }} table {{ page-break-inside: avoid; }} }}
</style></head><body>
{html}
</body></html>"""