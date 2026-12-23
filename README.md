# CreerLens · 简历 × 岗位 智能匹配与学习计划生成器

> 上传简历 + 选一个目标岗位 → 大模型给出**带证据的差距诊断** → 自动排出**能执行的分周学习计划**。
> 推理底座：**阿里云百炼（DashScope）千问模型**，OpenAI 兼容接口。
>
> ✅ **已完成对百炼的真实调用验证**（2026-12-16，北京地域 `qwen3.7-plus` / `qwen3.8-flash`，共 7 次调用 / 27,014 tokens，`request_id` 可在控制台核对）

[![CI](https://github.com/TT-creator-dev/CreerLens/actions/workflows/ci.yml/badge.svg)](https://github.com/TT-creator-dev/CreerLens/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)](backend/requirements.txt)
[![React](https://img.shields.io/badge/React-18-61DAFB)](frontend/package.json)

<!-- 截图由无头 Chrome 从本地实例自动生成，见 docs/assets/README.md -->

![首页](docs/assets/home.png)

<table>
  <tr>
    <td width="50%"><img src="docs/assets/jobs.png" alt="岗位库" /></td>
    <td width="50%"><img src="docs/assets/analysis.png" alt="匹配报告" /></td>
  </tr>
  <tr>
    <td><img src="docs/assets/plan.png" alt="学习计划" /></td>
    <td><img src="docs/assets/api-docs.png" alt="OpenAPI 文档" /></td>
  </tr>
</table>

> 自己跑一遍：`docker compose up --build` → <http://localhost:8080>；或用演示账号 `demo@creerlens.dev` / `demo1234`，也可直接访问 `/login?demo=1` 一键进入。

---

## 目录

- [为什么做这个](#为什么做这个)
- [它到底做了什么](#它到底做了什么)
- [架构](#架构)
- [快速开始](#快速开始)
- [接入阿里云百炼](#接入阿里云百炼)
- [配置项](#配置项)
- [API 一览](#api-一览)
- [项目结构](#项目结构)
- [测试与质量](#测试与质量)
- [设计取舍与已知限制](#设计取舍与已知限制)
- [伦理与数据合规](#伦理与数据合规)
- [Roadmap](#roadmap)

---

## 为什么做这个

投简历最痛的不是被拒，而是**不知道为什么被拒**：岗位写"熟悉 Kubernetes"，你没写过，但你不知道这是硬门槛还是加分项；网上的"学习路线"又是千人一面的清单。

CreerLens 把这件事拆成三步可验证的推理：

1. 把简历抽成结构化画像（技能 / 经历 / 项目，**每条技能附原文依据**）；
2. 把画像和目标岗位要求**逐条对标**，给出分数、缺口清单和优先级；
3. 把缺口翻译成**按周排期**的学习计划，可以直接导出。

## 它到底做了什么

| 能力 | 说明 |
| --- | --- |
| 简历解析 | PDF / DOCX / TXT / MD → 纯文本 → 结构化画像（Pydantic 校验） |
| 岗位库 | 6 个内置示例 JD（后端 / 前端 / 算法 / 数据 / 测试 / 产品），HR 角色可自建 JD |
| 匹配诊断 | 综合分 + 五维雷达（硬技能 / 经验 / 项目 / 学历 / 素养）+ 命中 / 缺失技能 + 面试风险 |
| 证据链 | 每条优势引用简历原文，每个缺口引用岗位原文，拒绝空口结论 |
| 学习计划 | 三阶段排期、任务工时、资源检索词、里程碑与验收标准、作品集建议 |
| 导出 | Markdown 直接进仓库；打印版 HTML 可在浏览器里"另存为 PDF" |
| 可观测 | 每次模型调用都落库：模型名、`request_id`、token、耗时（"确实接了百炼"的证据） |
| 学习闭环 | 每个技能缺口一个 **去学习（推荐）** 按钮（LLM 把缺口转成一句话需求并带参数打开 BiliPath 自动生成知识大纲）；缺口区域右上角一个全局 **自学习** 按钮（直接打开 BiliPath 自行填写） |

## 架构

```mermaid
flowchart LR
  U["React 前端<br/>Vite + TS"] -->|"REST / JSON"| A["FastAPI<br/>/api/v1"]
  A --> S[("MySQL 8<br/>7 张表 + 简历原件 LONGBLOB")]
  A -.->|"可选：STORAGE=local"| F["本地文件副本"]
  A --> L{"LLM 抽象层"}
  L -->|"DashScopeClient"| Q["阿里云百炼<br/>OpenAI 兼容 /chat/completions"]
  L -->|"MockLLMClient"| M["内置样例引擎"]
  A --> E["导出服务<br/>Markdown / 打印 HTML"]
```

**一次完整分析 = 3 次结构化调用**

```
简历文本 ─► ① 结构化画像 (qwen3.8-flash) ─┐
                                          ├─► ② 逐条对标 (qwen3.7-plus) ─► ③ 学习计划 (qwen3.7-plus)
岗位要求 ─────────────────────────────────┘
```

每一步都有 Pydantic 契约：`JSON 解析 → schema 校验 → 失败把错误回灌给模型重试（≤3 次）→ 仍失败返回 422 而不是 500`。
结果按 `sha256(简历 + 岗位 + 模型 + prompt 版本)` 缓存，重复查看不再计费。

核心 Prompt 是仓库里的：[`backend/app/llm/prompts/`](backend/app/llm/prompts/)，带版本号，改了就升版本（缓存键会自动失效）。

## 与 BiliPath 学习工具联合

匹配报告的「技能缺口」区域：

| 位置 | 按钮 | 行为 |
| --- | --- | --- |
| 缺口区域右上方（全局一个） | **自学习** | 直接打开 BiliPath 首页，由用户自己输入需求 |
| 每个缺口卡片内 | **去学习（推荐）** | 调用 `POST /api/v1/analyses/{id}/gap-requirement`，由 LLM 把该缺口转成一句第一人称学习需求（如"我想系统学习 TypeScript，能独立使用 TS 重构一个 React 组件库…"）；再以 `?req=<需求>&gap=<缺口>&source=creerlens` 打开 BiliPath，它读取参数**自动填入左侧输入框并点击"生成知识大纲"** |

- BiliPath 地址通过前端环境变量 `VITE_BILIPATH_URL` 配置（默认 `http://192.168.31.246:7860`，局域网工具）；
- 需求长度受契约约束（4–500 字），超界时 BiliPath 只填入不自动生成——两端规则一致；
- BiliPath 需要在它自己的设置里配置 LLM 凭证，属于该工具的配置，不在本仓库内；
- 需求生成用轻量模型 `qwen3.8-flash`，一次调用成本极低；同一缺口在进程内有缓存。

## 快速开始

### 方式一：Docker（推荐，两条命令）

```bash
git clone https://github.com/TT-creator-dev/CreerLens.git && cd CreerLens
docker compose up --build
```

- 前端：<http://localhost:8080>
- 后端文档：<http://localhost:8000/docs>
- **默认 `MOCK_LLM=1`**：不需要任何 Key 就能点完整流程。
- Compose 里自带 **MySQL 8.0** 服务（`mysql` 容器），建库、建表自动完成；宿主机映射端口用 **3307**（避开本机已有的 3306），容器内仍是 `mysql:3306`。

### 方式二：本地开发（MySQL 8.0）

```bash
# 1) 建库建用户（root 登录 MySQL 后执行）
#    CREATE DATABASE creerlens DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
#    CREATE USER 'creerlens'@'localhost' IDENTIFIED BY '你的密码';
#    GRANT ALL PRIVILEGES ON creerlens.* TO 'creerlens'@'localhost';

# 2) 后端（Python 3.11+）
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example ../.env        # 填 DATABASE_URL（MySQL）与 DASHSCOPE_API_KEY
uvicorn app.main:app --reload --port 8000

# 3) 前端（Node 20+ / pnpm 10+）
cd frontend
pnpm install
pnpm dev                          # http://localhost:5173
```

首次启动会自动建 7 张表、灌入 6 条示例岗位，并创建演示账号：

```
邮箱：demo@creerlens.dev
密码：demo1234
```

**数据都在哪里**：`users / resumes / jobs / applications / analyses / plans / llm_usage` 七张表全部在 MySQL；
简历原件（PDF/DOCX 的二进制）以 `LONGBLOB` 存在 `resumes.file_content`，**不依赖本地磁盘**。
想从旧版 SQLite 迁过来：`python backend/scripts/migrate_sqlite_to_mysql.py --source data/creerlens.db --force`。

### 切换到真实模型

```bash
# .env
MOCK_LLM=0
DASHSCOPE_API_KEY=sk-你的北京地域Key
```

重启后端，侧边栏角标会从"离线样例模式"变成"阿里云百炼 · 实时推理"。

## 接入阿里云百炼

1. 打开 <https://bailian.console.aliyun.com>，开通"模型服务"，在**北京地域**创建 API Key。
2. 写进 `.env`：

```ini
DASHSCOPE_API_KEY=sk-xxxxxxxx
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
MOCK_LLM=0
MODEL_MAIN=qwen3.7-plus     # 匹配 / 计划
MODEL_FAST=qwen3.8-flash    # 简历结构化，省成本
LLM_ENABLE_THINKING=0       # 关闭思考链：实测单次 111s → 18.6s，token 少约 9 倍
```

3. 代码侧只用了 OpenAI 兼容协议，所以换模型只是改环境变量：

```python
from openai import OpenAI
client = OpenAI(api_key=os.environ["DASHSCOPE_API_KEY"], base_url=os.environ["DASHSCOPE_BASE_URL"])
client.chat.completions.create(
    model="qwen3.7-plus",
    messages=[...],
    response_format={"type": "json_object"},
    extra_body={"enable_thinking": False},
)
```

### 真实调用验证（已完成）

| 指标 | 实测值（2026-12-16，北京地域） |
| --- | --- |
| 调用次数 / 真实 token | 7 次 / 27,014 tokens（全部 `mock=0`） |
| `request_id` 形态 | `chatcmpl-26747f54-…`（可在百炼控制台「模型监控」核对） |
| 单次匹配耗时 | 关闭思考 17.3s；开启思考 111s（所以默认关闭） |
| 单次计划耗时 | 33.7s（输出更长） |
| 简历结构化耗时 | 25.2s（`qwen3.8-flash`，3,351 tokens） |
| 结果 | 数据分析岗：81 分 / 3 阶段 / 60 小时计划；后端岗：56 分 / 96 小时计划 |

证据链：`llm_usage` 表逐条记录 `request_id`、model、token、耗时；界面「模型用量」页可直接看到真实调用与离线调用的区分。

![真实调用证据](docs/assets/live-usage.png)

**踩过的坑（都已写进代码/文档）**

| 坑 | 现象 | 处理 |
| --- | --- | --- |
| 地域不匹配 | `401 invalid_api_key`，但 Key 明明有效 | Key 按地域签发：北京 Key 只能调北京 endpoint；`DashScopeClient` 对 401 会直接提示这一条 |
| 限流 / 额度 | `429` | 指数退避重试 + 前端提示"额度或并发不足" |
| 模型名漂移 | 控制台模型列表会变 | 模型名全部走环境变量，不硬编码 |
| 结构化输出不稳定 | 模型偶尔包 ```json 代码块或漏字段 | 去围栏 + Pydantic 校验 + 错误回灌重试 |
| 误跑烧钱 | 调试时循环调用 | `LLM_DAILY_CALL_LIMIT` 单日真实调用上限 + 结果缓存 + 开发期默认 Mock |

## 配置项

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `MOCK_LLM` | `1` | `1` 离线样例；`0` 真实调用百炼 |
| `DASHSCOPE_API_KEY` | 空 | 百炼 API Key（北京地域） |
| `DASHSCOPE_BASE_URL` | 北京兼容模式地址 | 也支持业务空间专属域名 |
| `MODEL_MAIN` / `MODEL_FAST` | `qwen3.7-plus` / `qwen3.8-flash` | 主力 / 轻量模型 |
| `DATABASE_URL` | `mysql+pymysql://…@127.0.0.1:3306/creerlens?charset=utf8mb4` | 也可切回 SQLite（测试/试玩用） |
| `STORAGE` | `db` | `db` = 原件存 MySQL LONGBLOB；`local` = 额外落磁盘副本 |
| `STORAGE_DIR` | `./data/uploads` | 仅 `STORAGE=local` 时使用 |
| `MAX_UPLOAD_MB` | `10` | 上传大小上限 |
| `RESUME_RETENTION_DAYS` | `30` | 简历保留策略（README 声明） |
| `SECRET_KEY` | dev 占位 | 会话签名密钥，**生产必须换** |
| `LLM_DAILY_CALL_LIMIT` | `300` | 单日真实调用上限（费用闸门） |
| `CORS_ORIGINS` | localhost:5173 | 跨域白名单 |

## API 一览

启动后访问 `/docs` 看完整 OpenAPI。核心接口：

```
POST /api/v1/auth/register|login        GET  /api/v1/auth/me
POST /api/v1/resumes (multipart)        GET  /api/v1/resumes
POST /api/v1/resumes/{id}/reparse       DELETE /api/v1/resumes/{id}
GET  /api/v1/jobs?q=                    GET  /api/v1/jobs/{id}
POST /api/v1/applications               GET  /api/v1/applications
POST /api/v1/applications/{id}/analyze  GET  /api/v1/analyses[/{id}]
POST /api/v1/analyses/{id}/plan         GET  /api/v1/plans/{id}
POST /api/v1/analyses/{id}/gap-requirement   # 技能缺口 → 一句话学习需求（BiliPath 联动）
GET  /api/v1/analyses/{id}/export?format=md|html
GET  /api/v1/plans/{id}/export?format=md|html
GET  /api/v1/system/health|llm|usage
```

## 项目结构

```
CreerLens/
├─ backend/
│  ├─ app/
│  │  ├─ api/routers/      # auth / resumes / jobs / applications / analyses / system
│  │  ├─ core/             # 配置、DB、口令与会话
│  │  ├─ llm/              # DashScope 客户端、Mock 引擎、结构化校验、prompts/
│  │  ├─ services/         # 简历解析、三步链路、导出
│  │  ├─ seed/             # 种子岗位与演示账号
│  │  ├─ models.py         # ORM
│  │  ├─ schemas.py        # Pydantic 契约（同时约束 LLM 输出）
│  │  └─ main.py
│  ├─ scripts/             # migrate_sqlite_to_mysql.py（SQLite → MySQL 迁移）
│  └─ tests/               # 20 项离线测试（SQLite 临时库）
├─ scripts/
│  └─ mysql_smoke.py       # MySQL 建表 + 种子 + BLOB 往返冒烟（CI 用）
├─ frontend/src/
│  ├─ pages/               # 首页 / 简历 / 岗位 / 分析 / 计划 / 用量
│  ├─ components/          # 布局、评分环、SVG 雷达图
│  └─ lib/                 # API 客户端、登录态
├─ deploy/                 # Dockerfile × 2 + nginx
├─ docs/                   # 架构说明、截图、答辩材料
└─ docker-compose.yml
```

## 测试与质量

```bash
cd backend && pytest -q          # 20 passed，全程 MOCK_LLM=1，不联网不计费
ruff check backend               # 代码规范
cd frontend && pnpm build        # 类型检查 + 构建
```

测试覆盖的关键点：

- **契约层**：模型返回 garbage / 空对象 / 带围栏 JSON 时的重试与错误回灌；
- **业务链路**：注册 → 上传 → 投递 → 匹配 → 计划 → 导出全流程；
- **缓存**：同一简历同一岗位第二次分析命中缓存、分数完全一致；
- **隐私红线**：Mock 引擎同样会过滤年龄/婚育等敏感属性（与 prompt 的禁令一致）；
- **失败路径**：不支持的格式、空文件、抽取文字过少、未登录访问。

CI（GitHub Actions）跑 ruff + pytest + 前端构建 + Key 泄露扫描。

## 设计取舍与已知限制

- **为什么用 MySQL，而测试用 SQLite**：产品数据都在 MySQL 8（7 张表，简历原件 LONGBLOB），符合招聘系统的常规选型；`pytest` 用 SQLite 临时库跑，保证 CI 快且不依赖外部服务；CI 另有一个 `mysql smoke` job 专门验证 MySQL 建表与 BLOB 往返。ORM 层没有方言专属写法，`DATABASE_URL` 一改即可换库。
- **为什么不用 Tailwind**：前端样式是手写 CSS 变量 + 少量组件，构建链更短（无 PostCSS 依赖），在评审机器上更不容易翻车。
- **学习计划不给 URL**：只给"资源名 + 检索关键词"，因为模型最容易在这里编造链接。宁可少给，不给错的。
- **扫描版 PDF 不支持 OCR**：抽取文字过少会明确报错并要求换文件（后续可通过千问视觉理解补齐）。
- **评分不是录用结论**：模型输出禁止使用"淘汰/不通过"等措辞，schema 层有校验兜底。
- **单机演示级并发**：简历解析与模型调用是同步的，长任务没有进队列——这是有意的范围控制。

## 伦理与数据合规

招聘场景天然带歧视风险，所以这个项目刻意做了几件事：

1. **面向求职者，不面向筛选**：输出是"你的差距在哪"，不是"这个人要不要"。
2. **不推断敏感属性**：prompt 明令禁止，测试里有一条专门断言"年龄/婚育/性别"不会进入结构化结果。
3. **措辞受约束**：`MatchReport.verdict` 命中"淘汰/不予录用"等词会直接校验失败。
4. **数据最小化**：只存简历文本与画像，不做真实个人信息采集；提供删除接口，并声明保留策略。
5. **人在环上**：界面与文档都写明"面试与录用由人判断"。

## Roadmap

- [ ] 千问视觉理解：扫描版 PDF / 图片简历的 OCR 转录
- [ ] RAG：把岗位库做成向量检索，支持"帮我找最匹配的岗位"
- [ ] SSE 流式输出，让诊断过程可见
- [ ] 阿里云 OSS 存原件（当前原件已入库，OSS 仅预留配置）+ 函数计算部署
- [ ] 评估集：20 份标注简历，量化"缺口识别准确率"

## 贡献

见 [CONTRIBUTING.md](CONTRIBUTING.md)。跑通测试再提 PR，提交信息用 Conventional Commits。

## License

[MIT](LICENSE) © 2026 CreerLens contributors

## 致谢

- 推理底座：[阿里云百炼 · 通义千问](https://help.aliyun.com/zh/model-studio/)
- 简历解析：[pdfplumber](https://github.com/jsvine/pdfplumber)、[python-docx](https://python-docx.readthedocs.io/)
- 前端：React、Vite、React Router（图表为手写 SVG，无图表库依赖）
