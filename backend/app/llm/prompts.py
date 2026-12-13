"""Prompt 资产管理：版本化、可审阅、可被缓存键引用。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


@dataclass(frozen=True)
class Prompt:
    name: str
    version: str
    system: str
    template: str

    def render(self, **kwargs: object) -> str:
        text = self.template
        for key, value in kwargs.items():
            text = text.replace("{{" + key + "}}", str(value))
        left = text.count("{{")
        if left:
            raise ValueError(f"prompt {self.name} 仍有 {left} 个占位符未填充")
        return text


def _parse(path: Path) -> Prompt:
    raw = path.read_text(encoding="utf-8")
    version = "0.0.0"
    body = raw
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) >= 3:
            header, body = parts[1], parts[2]
            for line in header.strip().splitlines():
                if line.startswith("version:"):
                    version = line.split(":", 1)[1].strip()
    body = body.lstrip("\n")
    system, _, template = body.partition("\n<!-- USER -->\n")
    return Prompt(
        name=path.stem,
        version=version,
        system=system.strip(),
        template=template.strip() if template else body.strip(),
    )


@lru_cache
def get_prompt(name: str) -> Prompt:
    path = PROMPTS_DIR / f"{name}.md"
    if not path.exists():
        raise FileNotFoundError(f"prompt 不存在: {path}")
    return _parse(path)


def prompt_versions() -> dict[str, str]:
    return {p.stem: _parse(p).version for p in sorted(PROMPTS_DIR.glob("*.md"))}