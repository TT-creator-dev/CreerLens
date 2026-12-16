"""LLM 客户端抽象：真实调用（阿里云百炼 / 任意 OpenAI 兼容网关）与离线 Mock 两种实现。"""

from __future__ import annotations

import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from app.core.config import settings


class LLMError(RuntimeError):
    """LLM 调用层错误（配置缺失、网络、限流等）。"""


class LLMConfigError(LLMError):
    """未配置 API Key 或使用了 mock 模式却请求真实调用。"""


@dataclass
class LLMResponse:
    text: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    request_id: str = ""
    latency_ms: int = 0
    mock: bool = False


@dataclass
class LLMRequest:
    step: str
    system: str
    user: str
    model: str
    temperature: float = 0.2
    max_tokens: int | None = None
    hints: dict[str, Any] = field(default_factory=dict)


class BaseLLMClient(ABC):
    name = "base"

    @abstractmethod
    def chat(self, request: LLMRequest) -> LLMResponse: ...


class DashScopeClient(BaseLLMClient):
    """阿里云百炼 OpenAI 兼容模式。

    base_url 形如 https://dashscope.aliyuncs.com/compatible-mode/v1，
    也支持业务空间专属域名 https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com/compatible-mode/v1。
    """

    name = "dashscope"

    def __init__(self) -> None:
        if not settings.dashscope_api_key:
            raise LLMConfigError(
                "未配置 DASHSCOPE_API_KEY。请在 .env 中填入百炼 API Key，"
                "或设置 MOCK_LLM=1 使用离线样例数据。"
            )
        try:
            from openai import OpenAI
        except ImportError as exc:  # pragma: no cover
            raise LLMConfigError("缺少 openai 依赖：pip install -r backend/requirements.txt") from exc

        self._client = OpenAI(
            api_key=settings.dashscope_api_key,
            base_url=settings.dashscope_base_url,
            timeout=settings.llm_timeout_seconds,
            max_retries=settings.llm_max_retries,
        )

    def chat(self, request: LLMRequest) -> LLMResponse:
        from openai import APIError, APIStatusError

        started = time.perf_counter()
        payload: dict[str, Any] = {
            "model": request.model,
            "messages": [
                {"role": "system", "content": request.system},
                {"role": "user", "content": request.user},
            ],
            "temperature": request.temperature,
            "max_tokens": request.max_tokens or settings.llm_max_output_tokens,
            "response_format": {"type": "json_object"},
        }
        try:
            completion = self._client.chat.completions.create(
                **payload,
                extra_body={"enable_thinking": settings.llm_enable_thinking},
            )
        except APIStatusError as exc:
            hint = ""
            if exc.status_code == 401:
                hint = "（401 多为地域不匹配：北京 Key 必须配北京 endpoint）"
            elif exc.status_code == 429:
                hint = "（429 表示限流或额度不足）"
            raise LLMError(f"百炼接口返回 {exc.status_code}: {exc.message}{hint}") from exc
        except APIError as exc:  # 网络类错误
            raise LLMError(f"调用百炼失败: {exc}") from exc

        latency = int((time.perf_counter() - started) * 1000)
        content = completion.choices[0].message.content or ""
        usage = completion.usage
        return LLMResponse(
            text=content,
            model=getattr(completion, "model", request.model) or request.model,
            prompt_tokens=getattr(usage, "prompt_tokens", 0) or 0,
            completion_tokens=getattr(usage, "completion_tokens", 0) or 0,
            total_tokens=getattr(usage, "total_tokens", 0) or 0,
            request_id=getattr(completion, "id", "") or "",
            latency_ms=latency,
            mock=False,
        )


class MockLLMClient(BaseLLMClient):
    """离线样例客户端：不联网、不计费，用于本地演示、答辩兜底与 CI。"""

    name = "mock"

    def chat(self, request: LLMRequest) -> LLMResponse:
        from app.llm import mock_data

        started = time.perf_counter()
        text = mock_data.respond(request.step, request.hints)
        # 模拟一点网络耗时，便于前端加载态验证
        time.sleep(0.05)
        latency = int((time.perf_counter() - started) * 1000)
        prompt_tokens = max(1, len(request.system + request.user) // 2)
        completion_tokens = max(1, len(text) // 2)
        return LLMResponse(
            text=json.dumps(text, ensure_ascii=False),
            model=f"mock:{request.model}",
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            request_id="mock-" + format(abs(hash(request.step + request.user)) % (10**12), "012d"),
            latency_ms=latency,
            mock=True,
        )


def get_llm_client() -> BaseLLMClient:
    if settings.mock_llm:
        return MockLLMClient()
    return DashScopeClient()


def describe_mode() -> dict[str, Any]:
    return {
        "mode": "mock" if settings.mock_llm else "live",
        "provider": "阿里云百炼 DashScope",
        "base_url": settings.dashscope_base_url,
        "model_main": settings.model_main,
        "model_fast": settings.model_fast,
        "api_key_configured": settings.api_key_configured,
        "enable_thinking": settings.llm_enable_thinking,
    }