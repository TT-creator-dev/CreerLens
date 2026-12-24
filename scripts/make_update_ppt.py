"""生成《CreerLens 近期技术与功能更新》讲解用 PPT（16:9，可编辑文本 + 截图）。"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "docs" / "assets"
OUT = ROOT / "docs" / "CreerLens-update-2026-12.pptx"
TMP_BG = ROOT / "tmp" / "ppt-cover-bg.png"

FONT = "Microsoft YaHei"
INK = RGBColor(0x16, 0x18, 0x2B)
MUTED = RGBColor(0x6B, 0x72, 0x85)
BRAND = RGBColor(0x4F, 0x46, 0xE5)
BRAND2 = RGBColor(0x7C, 0x3A, 0xED)
SOFT = RGBColor(0xEE, 0xF0, 0xFF)
LINE = RGBColor(0xE6, 0xE8, 0xF2)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
OK = RGBColor(0x0E, 0x9F, 0x6E)

SLIDE_W = 13.333
SLIDE_H = 7.5


# ---------------------------------------------------------------- helpers
def set_font(run, size=14, bold=False, color=INK, name=FONT):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = name
    rpr = run._r.get_or_add_rPr()
    ea = rpr.find(qn("a:ea"))
    if ea is None:
        ea = rpr.makeelement(qn("a:ea"), {})
        rpr.append(ea)
    ea.set("typeface", name)


def textbox(slide, x, y, w, h, text="", size=14, bold=False, color=INK, align=PP_ALIGN.LEFT,
            anchor=MSO_ANCHOR.TOP, line_spacing=1.15):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = line_spacing
    r = p.add_run()
    r.text = text
    set_font(r, size, bold, color)
    return box


def paragraphs(slide, x, y, w, h, items, size=14, color=INK, gap=8, line_spacing=1.22,
               bullet="• "):
    """items: list of str, or (str, dict) to override size/bold/color/bullet."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    first = True
    for item in items:
        if isinstance(item, tuple):
            text, opt = item
        else:
            text, opt = item, {}
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(opt.get("gap", gap))
        p.line_spacing = opt.get("line_spacing", line_spacing)
        bullet_char = opt.get("bullet", bullet)
        if bullet_char and not text.startswith(("  ", "→", "–")):
            r0 = p.add_run()
            r0.text = bullet_char
            set_font(r0, opt.get("size", size), False, opt.get("color", color))
        r = p.add_run()
        r.text = text
        set_font(r, opt.get("size", size), opt.get("bold", False), opt.get("color", color))
    return box


def card(slide, x, y, w, h, fill=WHITE, line=LINE, radius=0.09):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.adjustments[0] = radius
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = line
    shape.line.width = Pt(1)
    shape.shadow.inherit = False
    return shape


def pill(slide, x, y, w, h, text, size=11, fill=SOFT, color=BRAND, bold=True):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.adjustments[0] = 0.5
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.fill.background()
    shape.shadow.inherit = False
    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.08)
    tf.margin_right = Inches(0.08)
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    set_font(r, size, bold, color)
    return shape


def base_slide(prs, kicker, title, page):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = RGBColor(0xFB, 0xFB, 0xFE)
    bar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.62), Inches(0.55), Inches(0.09), Inches(0.62))
    bar.adjustments[0] = 0.5
    bar.fill.solid()
    bar.fill.fore_color.rgb = BRAND
    bar.line.fill.background()
    bar.shadow.inherit = False
    textbox(slide, 0.88, 0.42, 10.5, 0.3, kicker, size=11, bold=True, color=BRAND)
    textbox(slide, 0.88, 0.68, 11.6, 0.6, title, size=27, bold=True, color=INK)
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.62), Inches(6.95), Inches(12.1), Pt(1))
    line.fill.solid()
    line.fill.fore_color.rgb = LINE
    line.line.fill.background()
    line.shadow.inherit = False
    textbox(slide, 0.62, 7.03, 6, 0.3, "CreerLens · 近期更新 · 2026-12", size=9.5, color=MUTED)
    textbox(slide, 11.7, 7.03, 1.0, 0.3, f"{page:02d}", size=9.5, color=MUTED, align=PP_ALIGN.RIGHT)
    return slide


def picture(slide, path, x, y, w, caption=None, caption_w=None):
    img = Image.open(path)
    ratio = img.height / img.width
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w), height=Inches(w * ratio)).line.color.rgb = LINE
    if caption:
        textbox(slide, x, y + w * ratio + 0.08, caption_w or w, 0.35, caption, size=10.5, color=MUTED)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def gradient_cover(path: Path):
    w, h = 1600, 900
    img = Image.new("RGB", (w, h))
    px = img.load()
    c1 = (0x4F, 0x46, 0xE5)
    c2 = (0x7C, 0x3A, 0xED)
    c3 = (0x1E, 0x1B, 0x4B)
    for y in range(h):
        for x in range(w):
            t = (x / w) * 0.75 + (y / h) * 0.25
            r = int(c1[0] * (1 - t) + c2[0] * t)
            g = int(c1[1] * (1 - t) + c2[1] * t)
            b = int(c1[2] * (1 - t) + c2[2] * t)
            shade = 0.55 + 0.45 * (1 - y / h)
            px[x, y] = (int(r * shade + c3[0] * (1 - shade)), int(g * shade + c3[1] * (1 - shade)), int(b * shade + c3[2] * (1 - shade)))
    draw = ImageDraw.Draw(img)
    for i, r in enumerate((320, 480, 640)):
        draw.ellipse((w - r - 100, h - r - 80, w - 100, h - 80), outline=(255, 255, 255), width=2)
    img.save(path)


# ---------------------------------------------------------------- deck
def build():
    gradient_cover(TMP_BG)
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)

    # 1 cover ------------------------------------------------------------
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.shapes.add_picture(str(TMP_BG), 0, 0, width=prs.slide_width, height=prs.slide_height)
    pill(slide, 0.9, 1.15, 2.3, 0.42, "开源课程作业 · CreerLens", size=11, fill=RGBColor(0xFF, 0xFF, 0xFF), color=BRAND)
    textbox(slide, 0.9, 2.35, 11.5, 1.2, "CreerLens", size=60, bold=True, color=WHITE)
    textbox(slide, 0.95, 3.55, 11.5, 0.7, "简历 × 岗位 智能匹配与学习计划生成器", size=26, bold=True, color=WHITE)
    textbox(slide, 0.95, 4.35, 11.2, 0.5, "近期技术与功能更新汇报", size=18, color=RGBColor(0xDD, 0xD8, 0xFF))
    textbox(slide, 0.95, 5.25, 11.5, 0.4, "阿里云百炼 · MySQL 8 · BiliPath 联合 · 工程化与开源", size=13.5, color=RGBColor(0xCF, 0xC9, 0xFF))
    textbox(slide, 0.95, 6.55, 11.5, 0.4, "2026-12-24 · github.com/TT-creator-dev/CreerLens", size=11.5, color=RGBColor(0xC9, 0xC4, 0xF5))
    notes(slide, "开场：这次汇报只讲最近的更新——真正接上阿里云百炼、把全部数据迁到 MySQL、和 BiliPath 小工具做联合，以及配套的工程化改进。每页都对应已提交到 GitHub 的代码，可现场演示。")

    # 2 overview ---------------------------------------------------------
    slide = base_slide(prs, "OVERVIEW · 一页看懂", "这轮更新：四件事", 2)
    items = [
        ("①", "真正接入阿里云百炼", "不再只有 Mock：7 次真实调用 / 27,014 tokens，request_id 可核对；Prompt + 契约 + 缓存 + 重试齐备", BRAND),
        ("②", "关闭思考链做优化", "qwen3.7-plus 默认输出 reasoning tokens：单次匹配 111s → 17.3s，token 4,773 → 2,675（-44%）", OK),
        ("③", "全部数据迁入 MySQL", "7 张表 + 简历原件 LONGBLOB 入库；SQLite 迁移脚本、Docker Compose MySQL、CI mysql smoke", BRAND2),
        ("④", "联合 BiliPath 学习工具", "技能缺口 → 一句话需求 → 带参跳转，自动填入并生成知识大纲；右上角保留全局「自学习」", RGBColor(0xD9, 0x77, 0x06)),
    ]
    pos = [(0.62, 1.55), (6.75, 1.55), (0.62, 3.75), (6.75, 3.75)]
    for (icon, title, desc, color), (x, y) in zip(items, pos):
        card(slide, x, y, 5.95, 1.95)
        circle = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.28), Inches(y + 0.3), Inches(0.52), Inches(0.52))
        circle.fill.solid()
        circle.fill.fore_color.rgb = color
        circle.line.fill.background()
        circle.shadow.inherit = False
        tf = circle.text_frame
        tf.margin_left = 0
        tf.margin_right = 0
        tf.margin_top = 0
        tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = icon
        set_font(r, 15, True, WHITE)
        textbox(slide, x + 0.95, y + 0.3, 4.8, 0.45, title, size=16.5, bold=True)
        textbox(slide, x + 0.95, y + 0.82, 4.75, 1.0, desc, size=12, color=MUTED, line_spacing=1.22)
    pill(slide, 0.62, 5.95, 12.1, 0.55, "20 项离线测试全绿 · GitHub Actions 4 个 job 全绿 · 公开仓库 TT-creator-dev/CreerLens", size=12, fill=SOFT, color=BRAND)
    notes(slide, "先用一页总览：这一轮做了四件事——真接百炼、性能优化、MySQL 化、和 BiliPath 联合。下面逐个展开。数字都是实测：7 次真实调用、27,014 tokens；匹配从 111 秒降到 17.3 秒；20 项测试和 4 个 CI job 都通过。")

    # 3 bailian ----------------------------------------------------------
    slide = base_slide(prs, "① 大模型接入", "真正接上阿里云百炼（不再是 Mock）", 3)
    paragraphs(slide, 0.62, 1.55, 6.4, 3.9, [
        "统一走 OpenAI 兼容接口，base_url 指向 dashscope.aliyuncs.com/compatible-mode/v1",
        "三步链路：简历结构化 qwen3.8-flash → 岗位匹配 qwen3.7-plus → 学习计划 qwen3.7-plus",
        "工程护栏：Pydantic 契约校验 + 错误回灌重试（≤3 次）+ 结果缓存 + 单日调用上限",
        "调用留痕：llm_usage 记录 request_id / model / token / 耗时，可在百炼控制台核对",
    ], size=14.5, gap=12)
    pill(slide, 0.62, 5.55, 5.9, 0.55, "实测：7 次真实调用 · 27,014 tokens · request_id = chatcmpl-…", size=12, fill=RGBColor(0xE6, 0xF7, 0xF0), color=OK)
    picture(slide, ASSETS / "live-usage.png", 7.35, 1.5, 5.35, "「模型用量」页：mock=0 的真实调用与 request_id")
    notes(slide, "关键变化：之前所有跑通都是 Mock 模式，上一轮开始用真实 Key 打百炼并留证。接口层只用了 OpenAI 兼容协议，换模型只改环境变量。工程上没省事：每一步输出过 Pydantic 契约、失败把错误回灌给模型重试，结果按缓存键复用；每次调用写 llm_usage，界面和数据库里都能看到 request_id。右侧就是真实调用后的用量页。需要说明：MOCK_LLM=1 的离线模式仍然保留，答辩无网也能演示。")

    # 4 thinking ---------------------------------------------------------
    slide = base_slide(prs, "② 性能与成本", "关闭思考链：111s → 17.3s", 4)
    textbox(slide, 0.62, 1.45, 6.0, 0.9, "111s → 17.3s", size=44, bold=True, color=BRAND)
    textbox(slide, 0.62, 2.3, 6.0, 0.5, "单次「岗位匹配」耗时 · 快约 6 倍", size=15, color=MUTED)
    textbox(slide, 0.62, 2.95, 6.0, 0.5, "4,773 → 2,675 tokens（-44%）", size=18, bold=True, color=INK)
    paragraphs(slide, 0.62, 3.75, 6.1, 2.7, [
        "原因：qwen3.7-plus 是混合思考模型，默认会输出大量 reasoning tokens",
        "做法：请求里传 enable_thinking=false，配置项 LLM_ENABLE_THINKING 默认关闭",
        "适配场景：本任务是结构化抽取与对标，不需要长思考链",
        "收益：演示等待时间大幅缩短，token 成本同步下降，交互更稳定",
    ], size=14, gap=10)
    # 对比条形
    textbox(slide, 7.35, 1.7, 4.2, 0.4, "单次匹配耗时对比", size=13, bold=True)
    bar_bg = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.35), Inches(2.25), Inches(5.35), Inches(0.62))
    bar_bg.adjustments[0] = 0.5
    bar_bg.fill.solid()
    bar_bg.fill.fore_color.rgb = RGBColor(0xF1, 0xF2, 0xFA)
    bar_bg.line.fill.background()
    bar_bg.shadow.inherit = False
    bar1 = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.35), Inches(2.25), Inches(5.35), Inches(0.62))
    bar1.adjustments[0] = 0.5
    bar1.fill.solid()
    bar1.fill.fore_color.rgb = RGBColor(0xC7, 0xCA, 0xE6)
    bar1.line.fill.background()
    bar1.shadow.inherit = False
    textbox(slide, 7.5, 2.33, 3.0, 0.4, "开启思考  111s", size=13, bold=True, color=WHITE)
    bar_bg2 = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.35), Inches(3.15), Inches(5.35), Inches(0.62))
    bar_bg2.adjustments[0] = 0.5
    bar_bg2.fill.solid()
    bar_bg2.fill.fore_color.rgb = RGBColor(0xF1, 0xF2, 0xFA)
    bar_bg2.line.fill.background()
    bar_bg2.shadow.inherit = False
    bar2 = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.35), Inches(3.15), Inches(0.95), Inches(0.62))
    bar2.adjustments[0] = 0.5
    bar2.fill.solid()
    bar2.fill.fore_color.rgb = BRAND
    bar2.line.fill.background()
    bar2.shadow.inherit = False
    textbox(slide, 8.45, 3.23, 3.2, 0.4, "关闭思考  17.3s", size=13, bold=True, color=BRAND)
    card(slide, 7.35, 4.25, 5.35, 1.55, fill=SOFT, line=SOFT)
    textbox(slide, 7.6, 4.42, 4.85, 1.2, "配置一行：LLM_ENABLE_THINKING=0\n请求侧：extra_body={\"enable_thinking\": false}", size=12.5, bold=True, color=BRAND)
    notes(slide, "第一次真机联调时匹配花了 111 秒，排查发现是模型默认在输出思考过程。我们做的是结构化抽取，不需要长思考链，所以在请求里关掉 Thinking，并通过配置项默认关闭。实测同样任务 17.3 秒、token 也少了 44%。这是个小改动但收益很大，演示体验完全不一样。")

    # 5 mysql ------------------------------------------------------------
    slide = base_slide(prs, "③ 数据层", "全部数据迁入 MySQL 8（含简历原件）", 5)
    paragraphs(slide, 0.62, 1.5, 6.3, 4.4, [
        "7 张表全部入库：users / resumes / jobs / applications / analyses / plans / llm_usage",
        "简历原件存 resumes.file_content（LONGBLOB），不再依赖本地磁盘",
        "raw_text 与岗位描述升级 MEDIUMTEXT，避免 MySQL TEXT 64KB 上限",
        "驱动 PyMySQL[rsa]；DATABASE_URL 一处配置即可切换",
        "旧 SQLite 数据一次性迁移：backend/scripts/migrate_sqlite_to_mysql.py",
        "Docker Compose 内置 MySQL 8（宿主机 3307）；CI 新增 mysql smoke job",
    ], size=14, gap=10)
    card(slide, 7.35, 1.55, 5.35, 4.55)
    textbox(slide, 7.6, 1.75, 4.9, 0.4, "creerlens 库 · 7 张表", size=13, bold=True, color=BRAND)
    rows = [
        ("users", "账号 / 角色"),
        ("resumes", "原文 + 画像 + 原件 BLOB"),
        ("jobs", "岗位（含 6 条示例）"),
        ("applications", "投递关系"),
        ("analyses", "匹配报告 JSON"),
        ("plans", "学习计划 JSON"),
        ("llm_usage", "每次模型调用流水"),
    ]
    for i, (t, d) in enumerate(rows):
        y = 2.2 + i * 0.5
        textbox(slide, 7.6, y, 1.6, 0.35, t, size=11.5, bold=True, color=INK)
        textbox(slide, 9.2, y, 3.35, 0.35, d, size=11.5, color=MUTED)
        if i < len(rows) - 1:
            ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(7.6), Inches(y + 0.41), Inches(4.85), Pt(0.8))
            ln.fill.solid()
            ln.fill.fore_color.rgb = LINE
            ln.line.fill.background()
            ln.shadow.inherit = False
    textbox(slide, 7.6, 5.9, 4.85, 0.3, "仪表盘：MySQL Workbench / 命令行可直接查看", size=10, color=MUTED)
    notes(slide, "之前用的是 SQLite 加磁盘存原件，这轮全部迁到本机 MySQL 8：七张表、简历原件用 LONGBLOB 一起入库，所以现在所有业务信息都在数据库里。驱动 PyMySQL，DATABASE_URL 一处切换；旧数据用迁移脚本一条命令搬过去。Docker Compose 里也带了 MySQL 8 服务，CI 增加了一个 mysql smoke job 专门验证建表和 BLOB 往返。")

    # 6 bilipath ---------------------------------------------------------
    slide = base_slide(prs, "④ 功能联合", "和 BiliPath 小工具打通：缺口 → 学习大纲", 6)
    paragraphs(slide, 0.62, 1.5, 6.4, 3.6, [
        "每个「技能缺口」保留「去学习（推荐）」：LLM 生成一句话需求（第一人称、含技能与目标、4–500 字）",
        "接口 POST /api/v1/analyses/{id}/gap-requirement：qwen3.8-flash + 契约校验 + 进程内缓存",
        "带参跳转 ?req=<需求>&gap=<缺口>&source=creerlens → BiliPath 自动填入并生成知识大纲",
        "缺口区域右上角保留全局「自学习」：直接打开 BiliPath，由用户自行填写",
        "服务地址用 VITE_BILIPATH_URL 配置（默认 http://192.168.31.246:7860）",
    ], size=13.5, gap=9)
    card(slide, 0.62, 5.15, 6.4, 1.15, fill=SOFT, line=SOFT)
    textbox(slide, 0.85, 5.28, 5.95, 0.9, "示例（真实生成）：\n“我想系统学习 TypeScript，能独立使用 TS 重构一个 React 组件库并完善类型定义。”", size=11.5, bold=True, color=BRAND, line_spacing=1.25)
    picture(slide, ASSETS / "analysis.png", 7.35, 1.45, 5.35, "匹配报告：缺口卡片「去学习（推荐）」+ 右上角「自学习」")
    notes(slide, "联合 BiliPath：匹配报告的每个缺口都有关联学习入口。点「去学习（推荐）」时，后端让 qwen3.8-flash 把缺口转成一句带目标的需求，再带着 req/gap/source 参数打开 BiliPath，它内置的桥接会自动填入左侧输入框并点击生成知识大纲。因为每个缺口都放一个“自学习”没意义，所以把它合并成右上角一个全局按钮。示例需求是真实生成的，49 个字。")

    # 7 engineering ------------------------------------------------------
    slide = base_slide(prs, "⑤ 工程化", "质量与可复现", 7)
    stats = [
        ("20", "项离线测试", "pytest · 全程 Mock · 不联网不计费"),
        ("4", "个 CI job", "backend / mysql smoke / frontend / secret scan"),
        ("4", "层防护", "契约校验 · 错误回灌重试 · 缓存 · 单日上限"),
        ("0", "个密钥入库", "Key 只在本地 .env，CI 扫 sk- 前缀"),
    ]
    for i, (num, label, desc) in enumerate(stats):
        x = 0.62 + i * 3.08
        card(slide, x, 1.55, 2.85, 1.75)
        textbox(slide, x + 0.25, 1.72, 2.4, 0.7, num, size=34, bold=True, color=BRAND)
        textbox(slide, x + 0.85, 1.95, 1.9, 0.4, label, size=14, bold=True)
        textbox(slide, x + 0.25, 2.55, 2.4, 0.65, desc, size=10.5, color=MUTED)
    paragraphs(slide, 0.62, 3.65, 6.0, 2.9, [
        "ruff 检查 + 20 项测试（新增缺口需求接口用例）",
        "GitHub Actions：4 个 job，最近 run 全绿",
        "Docker Compose：MySQL 8 + FastAPI + Nginx 前端",
        "中英 README、架构文档、截图与真实调用证据",
    ], size=14, gap=11)
    card(slide, 7.0, 3.65, 5.7, 2.9, fill=SOFT, line=SOFT)
    textbox(slide, 7.3, 3.85, 5.1, 0.4, "公开仓库", size=12, bold=True, color=BRAND)
    textbox(slide, 7.3, 4.25, 5.1, 0.4, "github.com/TT-creator-dev/CreerLens", size=14, bold=True)
    textbox(slide, 7.3, 4.75, 5.1, 1.5, "Release v0.1.0 · MIT License\n本次更新已全部提交并推送\n现场演示：http://127.0.0.1:8012/login?demo=1", size=11.5, color=MUTED, line_spacing=1.35)
    notes(slide, "最后看工程化：测试从 19 项增加到 20 项，新增了缺口需求接口的测试；CI 有 4 个 job（后端单测、MySQL 冒烟、前端构建、密钥扫描）。Docker Compose 现在带 MySQL 8。仓库公开在 GitHub，README 里有中英文说明、架构文档、截图以及真实调用的证据。")

    # 8 status / next ----------------------------------------------------
    slide = base_slide(prs, "现状 & 下一步", "已完成、待定与下一步", 8)
    card(slide, 0.62, 1.55, 3.85, 3.9)
    pill(slide, 0.9, 1.75, 1.6, 0.38, "已完成", size=11, fill=RGBColor(0xE6, 0xF7, 0xF0), color=OK)
    paragraphs(slide, 0.9, 2.3, 3.35, 3.0, [
        "真实百炼调用 + 留证",
        "思考链关闭，速度/成本优化",
        "全部数据迁入 MySQL 8",
        "BiliPath 联合 + 按钮布局整理",
        "20 项测试 / CI 全绿",
    ], size=12.5, gap=8, bullet="✓ ")
    card(slide, 4.75, 1.55, 3.85, 3.9)
    pill(slide, 5.03, 1.75, 1.6, 0.38, "待定", size=11, fill=RGBColor(0xFE, 0xF3, 0xE2), color=RGBColor(0xD9, 0x77, 0x06))
    paragraphs(slide, 5.03, 2.3, 3.35, 3.0, [
        "岗位库仍为 6 条示例数据",
        "「粘贴 JD → LLM 结构化」导入方案（暂缓）",
        "真实岗位数据源：优先官方/商业 API，合规获取",
    ], size=12.5, gap=10, bullet="• ")
    card(slide, 8.88, 1.55, 3.85, 3.9)
    pill(slide, 9.16, 1.75, 1.6, 0.38, "下一步", size=11, fill=SOFT, color=BRAND)
    paragraphs(slide, 9.16, 2.3, 3.35, 3.0, [
        "部署到公网（阿里云 ECS）供老师访问",
        "答辩前轮换百炼 API Key",
        "录制 60 秒演示视频 / 打磨 PPT",
        "补充跨行业岗位数据",
    ], size=12.5, gap=10, bullet="→ ")
    textbox(slide, 0.62, 5.75, 12.1, 0.4, "原则：所有模型结论都带证据；招聘场景不做自动淘汰、不推断敏感属性、不编造资源链接。", size=12, color=MUTED)
    notes(slide, "最后是边界：岗位库目前还是 6 条示例数据，“粘贴 JD 导入”方案先待定；真实岗位数据源要合规获取，优先官方或商业 API。下一步是部署到公网、轮换 Key、录视频。原则也再强调一下：结论带证据、不做自动淘汰、不推断敏感属性。")

    # 9 thanks -----------------------------------------------------------
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.shapes.add_picture(str(TMP_BG), 0, 0, width=prs.slide_width, height=prs.slide_height)
    textbox(slide, 0.95, 2.4, 11.5, 1.0, "谢谢 · Q&A", size=54, bold=True, color=WHITE)
    textbox(slide, 0.98, 3.55, 11.5, 0.5, "CreerLens · 简历 × 岗位智能匹配与学习计划生成器", size=18, color=RGBColor(0xDD, 0xD8, 0xFF))
    textbox(slide, 0.98, 4.6, 11.5, 0.5, "github.com/TT-creator-dev/CreerLens", size=15, color=WHITE)
    textbox(slide, 0.98, 5.15, 11.5, 0.5, "现场演示：http://127.0.0.1:8012/login?demo=1  （demo@creerlens.dev / demo1234）", size=13, color=RGBColor(0xD7, 0xD2, 0xFF))
    notes(slide, "结束。现场可打开演示地址，用 demo 账号点进任意有缺口的报告展示两个按钮；如需看真实调用证据，打开「模型用量」页。")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    print("saved", OUT, "slides:", len(prs.slides.__iter__.__self__._sldIdLst))


if __name__ == "__main__":
    build()
