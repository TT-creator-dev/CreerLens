# 贡献指南

感谢你愿意参与 CreerLens。这是一个课程作业起步的开源项目，欢迎任何形式的贡献：issue、文档、测试、功能。

## 开发环境

```bash
# 后端
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example ../.env          # 默认 MOCK_LLM=1，无需任何 Key
pytest -q
uvicorn app.main:app --reload

# 前端
cd frontend
pnpm install
pnpm dev
```

## 提交前自检

```bash
ruff check backend
cd backend && pytest -q
cd frontend && pnpm build
```

CI 会跑同样的命令，另外还会扫描疑似泄漏的 API Key。

## 提交规范

使用 [Conventional Commits](https://www.conventionalcommits.org/)：

```
feat(llm): 支持在 prompt 中注入岗位权重
fix(api): 修复导出 HTML 缺少中文编码
docs: 补充百炼地域问题的排查步骤
```

## 分支与 PR

1. 从 `main` 切出 `feat/xxx` 或 `fix/xxx`；
2. 一个 PR 只做一件事，描述里写清动机与验证方式（截图/测试输出）；
3. 涉及 LLM 契约（`backend/app/schemas.py`）或提示词的改动，请同步更新 `prompts/*.md` 的 `version` 并说明影响。

## 安全与隐私

- **绝不提交真实 API Key、真实简历、真实个人信息**；测试用的简历样例放在 `samples/` 且为虚构内容。
- 发现安全问题请开 issue 时隐去敏感信息，或直接私信维护者。

## 代码风格

- Python：ruff 默认规则（行宽 100），类型标注尽量完整；
- TypeScript：`strict` 已开启，不允许 `any` 裸奔；
- 新增功能请补测试：LLM 相关用例必须能在 `MOCK_LLM=1` 下离线跑。

## 关于"招聘场景"的红线

这个项目刻意不做自动淘汰、不推断敏感属性、不采集真实个人信息。提交 PR 时请守住这三条——违反它们的 PR 会被拒绝。详见 README 的[伦理与数据合规](../README.md#伦理与数据合规)一节。