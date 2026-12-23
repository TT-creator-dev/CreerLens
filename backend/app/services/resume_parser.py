"""简历文件 → 纯文本。支持 PDF / DOCX / TXT / MD。

现在简历原件也存进数据库（LONGBLOB），所以解析入口同时支持「字节流」与「文件路径」。
"""

from __future__ import annotations

import io
import re
from pathlib import Path

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}
MAX_PAGES = 30
MIN_CHARS = 120  # 低于此值基本是扫描件或抽取失败


class ResumeParseError(ValueError):
    pass


def _normalize(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u3000", " ")
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _extract_pdf(stream: io.BytesIO) -> str:
    import pdfplumber

    chunks: list[str] = []
    with pdfplumber.open(stream) as pdf:
        for page in pdf.pages[:MAX_PAGES]:
            chunks.append(page.extract_text() or "")
    return "\n".join(chunks)


def _extract_docx(stream: io.BytesIO) -> str:
    import docx

    document = docx.Document(stream)
    parts = [p.text for p in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def _decode_txt(raw: bytes) -> str:
    for encoding in ("utf-8", "utf-8-sig", "gb18030", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


def extract_text_from_bytes(content: bytes, suffix: str) -> str:
    """从上传的原始字节解析简历文本（不落盘）。"""
    suffix = (suffix or "").lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ResumeParseError(f"不支持的文件类型 {suffix}，请上传 PDF/DOCX/TXT/MD")
    try:
        if suffix == ".pdf":
            text = _extract_pdf(io.BytesIO(content))
        elif suffix == ".docx":
            text = _extract_docx(io.BytesIO(content))
        else:
            text = _decode_txt(content)
    except ResumeParseError:
        raise
    except Exception as exc:  # 解析库抛出的各种异常
        raise ResumeParseError(f"文件解析失败：{exc}") from exc

    text = _normalize(text)
    if len(text) < MIN_CHARS:
        raise ResumeParseError(
            "抽取到的文字过少（可能是扫描版 PDF 或图片简历）。"
            "请上传可复制文字的 PDF，或改传 DOCX/TXT。"
        )
    return text


def extract_text(path: Path) -> str:
    """兼容旧入口：从磁盘文件解析（测试与脚本用）。"""
    return extract_text_from_bytes(path.read_bytes(), path.suffix)


def validate_upload(filename: str, size_bytes: int, max_mb: int) -> None:
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ResumeParseError(f"不支持的文件类型 {suffix or '(无扩展名)'}")
    if size_bytes <= 0:
        raise ResumeParseError("空文件")
    if size_bytes > max_mb * 1024 * 1024:
        raise ResumeParseError(f"文件超过 {max_mb}MB 限制")