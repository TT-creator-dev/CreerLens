## 这个 PR 做了什么

<!-- 一句话说清动机 -->

## 改动类型

- [ ] feat（新功能）
- [ ] fix（修复）
- [ ] refactor（重构）
- [ ] docs / chore

## 验证方式

<!-- 贴命令输出或截图；LLM 相关改动请说明 mock 与真实调用都试过 -->

```bash
ruff check backend
cd backend && pytest -q
cd frontend && pnpm build
```

## 是否影响既有行为

- [ ] 改动了 API 出入参
- [ ] 改动了 LLM 契约或 prompt 版本
- [ ] 需要迁移数据库
- [ ] 无影响

## Checklist

- [ ] 没有提交真实 API Key / 真实简历 / 个人信息
- [ ] 新增逻辑有测试覆盖（离线可跑）
- [ ] 文档同步更新（README / CHANGELOG）