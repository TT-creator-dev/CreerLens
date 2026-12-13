"""结构化输出：调用 → 解析 JSON → Pydantic 校验 → 失败带错误重试。"""

from __future__ import annotations

import json
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.llm.client import BaseLLMClient, LLMRequest, LLMResponse

T = TypeVar("T", bound=BaseModel)

_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


class LLMContractError(RuntimeError):
    """模型输出无法满足契约（多次重试后仍失败）。"""


def _strip_fence(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = _FENCE_RE.sub("", stripped).strip()
    # 兜底：截取第一个 { 到最后一个 }
    if not stripped.startswith("{") and "{" in stripped:
        start, end = stripped.find("{"), stripped.rfind("}")
        if start != -1 and end > start:
            stripped = stripped[start : end + 1]
    return stripped


def parse_json(text: str) -> dict:
    try:
        data = json.loads(_strip_fence(text))
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON 解析失败: {exc.msg} (位置 {exc.pos})") from exc
    if not isinstance(data, dict):
        raise ValueError("模型返回的 JSON 顶层必须是对象")
    return data


def call_structured(
    client: BaseLLMClient,
    *,
    step: str,
    system: str,
    user: str,
    schema: type[T],
    model: str,
    temperature: float = 0.2,
    max_attempts: int = 3,
    hints: dict | None = None,
) -> tuple[T, LLMResponse]:
    """返回 (校验后的模型对象, 最后一次原始响应)。

    重试时把校验错误回灌给模型，让它自我修正——比盲目重采样有效得多。
    """
    failures: list[str] = []
    current_user = user
    for attempt in range(1, max_attempts + 1):
        response = client.chat(
            LLMRequest(
                step=step,
                system=system,
                user=current_user,
                model=model,
                temperature=temperature,
                hints=hints or {},
            )
        )
        try:
            data = parse_json(response.text)
            result = schema.model_validate(data)
            return result, response
        except (ValueError, ValidationError) as exc:
            failures.append(f"第 {attempt} 次：{exc}")
            if attempt >= max_attempts:
                break
            current_user = (
                f"{user}\n\n"
                f"# 上一次输出不合格，请修正\n"
                f"错误信息：{exc}\n"
                f"要求：只输出一个合法的 JSON 对象，不要 Markdown 代码块，不要解释文字。"
            )
    raise LLMContractError(
        f"步骤 {step} 连续 {max_attempts} 次未通过契约校验：" + " | ".join(failures)
    )