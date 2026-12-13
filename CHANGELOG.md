# Changelog

本项目遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/) 与 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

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