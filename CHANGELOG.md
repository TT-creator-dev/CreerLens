# Changelog

本项目遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/) 与 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

### Changed
- 数据库切换为 **MySQL 8.0**（`mysql+pymysql`，数据库 `creerlens`，字符集 utf8mb4）：7 张表全部入库
- 简历原件（PDF/DOCX 二进制）改为 **LONGBLOB** 存入 `resumes.file_content`，不再依赖本地磁盘
- `docker compose` 新增 MySQL 服务，API 等待其健康检查后启动
- CI 新增 `mysql smoke` job（建表 + 种子 + BLOB 往返）；20 项单测仍用 SQLite 临时库，保证快且无外部依赖

### Added
- 匹配报告「技能缺口」：每个缺口卡片内一个 **去学习（推荐）** 按钮（LLM 生成一句话需求 → 打开 BiliPath 自动填入并生成知识大纲）；缺口区域右上角一个全局 **自学习** 按钮（直接打开 BiliPath 自行填写）
- 新增 `POST /api/v1/analyses/{id}/gap-requirement` 接口与 `gap_requirement` prompt（v1.0.0，轻量模型 `qwen3.8-flash`，结果 4–500 字契约校验）
- 前端支持 `VITE_BILIPATH_URL` 配置联合工具地址
- `backend/scripts/` 新增 SQLite → MySQL 迁移脚本；`scripts/mysql_smoke.py` 冒烟脚本
- 真实调用阿里云百炼验证：北京地域 `qwen3.7-plus`，7 次调用 / 27,014 tokens，`request_id` 可在控制台核对
- `LLM_ENABLE_THINKING` 开关（默认关闭）：关闭思考链后单次匹配 111s → 18.6s，token 减少约 9 倍
- 新增示例简历 `samples/resume-data-analyst.txt`（数据分析方向，用于演示跨岗位匹配）

### Planned
- 千问视觉理解：扫描版 PDF 转录
- 岗位向量检索（RAG）
- SSE 流式诊断

## [0.1.0] - 2026-12-13

### Added
- 简历上传与解析：PDF / DOCX / TXT / MD，抽取文字过少时明确报错
- 三步结构化 LLM 链路：简历画像 → 岗位对标 → 学习计划（Pydantic 契约 + 错误回灌重试）
- 阿里云百炼接入：OpenAI 兼容模式，模型名与 base_url 全部走环境变量，401/429 有针对性提示
- 离线样例模式（`MOCK_LLM=1`）：无 Key 跑通全流程，结果随简历与岗位变化
- 匹配报告：综合分、五维雷达、命中/缺口技能、带简历原文引用的优势、面试风险
- 学习计划：三阶段排期、任务工时与产出物、里程碑、作品集建议；Markdown / 打印版 HTML 导出
- 结果缓存（简历 + 岗位 + 模型 + prompt 版本）与单日调用上限
- 模型用量看板：模型名、`request_id`、token、耗时落库
- 演示账号与 6 条种子岗位，首次启动自动初始化
- 19 项离线测试、ruff 规范检查、GitHub Actions CI（含 Key 泄露扫描）
- Docker Compose 一键部署（api + nginx 前端）
- 中英文 README、贡献指南、行为准则、架构文档

[Unreleased]: #unreleased
[0.1.0]: #010---2026-12-13