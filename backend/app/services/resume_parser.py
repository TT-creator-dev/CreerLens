"""简历文件 → 纯文本。支持 PDF / DOCX / TXT / MD。"""

from __future__ import annotations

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


def _extract_pdf(path: Path) -> str:
    import pdfplumber

    chunks: list[str] = []
    with pdfplumber.open(str(path)) as pdf:
        for page in pdf.pages[:MAX_PAGES]:
            chunks.append(page.extract_text() or "")
    return "\n".join(chunks)


def _extract_docx(path: Path) -> str:
    import docx

    document = docx.Document(str(path))
    parts = [p.text for p in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def _extract_txt(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ("utf-8", "utf-8-sig", "gb18030", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


def extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ResumeParseError(f"不支持的文件类型 {suffix}，请上传 PDF/DOCX/TXT/MD")
    try:
        if suffix == ".pdf":
            text = _extract_pdf(path)
        elif suffix == ".docx":
            text = _extract_docx(path)
        else:
            text = _extract_txt(path)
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


def validate_upload(filename: str, size_bytes: int, max_mb: int) -> None:
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ResumeParseError(f"不支持的文件类型 {suffix or '(无扩展名)'}")
    if size_bytes <= 0:
        raise ResumeParseError("空文件")
    if size_bytes > max_mb * 1024 * 1024:
        raise ResumeParseError(f"文件超过 {max_mb}MB 限制")