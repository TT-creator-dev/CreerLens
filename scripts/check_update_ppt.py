"""粗检 PPT 布局：越界 / 文本估算溢出（无字体渲染器也能发现明显问题）。"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import ImageFont
from pptx import Presentation
from pptx.util import Emu

PPTX = Path(r"D:\CreerLens\docs\CreerLens-update-2026-12.pptx")
REG = r"C:\Windows\Fonts\msyh.ttc"
BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

prs = Presentation(str(PPTX))
SW = prs.slide_width / 914400
SH = prs.slide_height / 914400
print("slide size:", round(SW, 3), "x", round(SH, 3), "slides:", len(prs.slides))


def font_for(size_pt, bold):
    return ImageFont.truetype(BOLD if bold else REG, size=max(6, int(round(size_pt))))


def text_width_pt(text, size_pt, bold):
    f = font_for(size_pt, bold)
    return f.getlength(text)


problems = []
for idx, slide in enumerate(prs.slides, 1):
    for shape in slide.shapes:
        left = shape.left / 914400
        top = shape.top / 914400
        w = shape.width / 914400
        h = shape.height / 914400
        if left < -0.05 or top < -0.05 or left + w > SW + 0.05 or top + h > SH + 0.05:
            problems.append(f"slide {idx}: OUT OF BOUNDS {shape.shape_type} name={shape.name} "
                            f"({left:.2f},{top:.2f},{w:.2f},{h:.2f})")
        if not shape.has_text_frame:
            continue
        tf = shape.text_frame
        text = tf.text.strip()
        if not text:
            continue
        # 估算：逐段折行，计算所需高度（pt）
        box_w_pt = max(10.0, w * 72 - 4)
        needed_h = 0.0
        for p in tf.paragraphs:
            runs = [r for r in p.runs if r.text]
            if not runs:
                needed_h += 10
                continue
            size = max((r.font.size.pt if r.font.size else 12) for r in runs)
            bold = any(r.font.bold for r in runs)
            line = "".join(r.text for r in runs)
            width = text_width_pt(line, size, bold)
            lines = max(1, math.ceil(width / box_w_pt))
            ls = p.line_spacing if isinstance(p.line_spacing, float) else 1.15
            needed_h += lines * size * 1.2 * (ls if ls else 1.15)
            if p.space_after is not None:
                needed_h += p.space_after.pt
        avail_pt = h * 72
        if needed_h > avail_pt * 1.12:
            problems.append(
                f"slide {idx}: TEXT MAY OVERFLOW shape={shape.name} type={shape.shape_type} "
                f"need~{needed_h:.0f}pt avail={avail_pt:.0f}pt text={text[:36]!r}"
            )

if problems:
    print("POTENTIAL ISSUES:", len(problems))
    for p in problems:
        print(" -", p)
else:
    print("no out-of-bounds / obvious text overflow detected")

# 打印每页形状数量，便于核对
for idx, slide in enumerate(prs.slides, 1):
    print(f"slide {idx}: shapes={len(slide.shapes)} pics={sum(1 for s in slide.shapes if s.shape_type == 13)}")
