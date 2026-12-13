# 架构说明

## 1. 分层

```
HTTP 层     api/routers/*        参数校验、鉴权、错误码映射（422 契约失败 / 502 上游失败）
业务层      services/pipeline    三步链路编排、缓存、用量落库、费用闸门
契约层      schemas.py           Pydantic 模型：既约束 API 出入参，也约束 LLM 输出
模型层      llm/*                客户端抽象（真实 / Mock）、结构化校验、prompt 资产
持久层      models.py + core/db  SQLAlchemy 2.0，SQLite 默认，可切 PostgreSQL
```

设计原则：**LLM 只是业务层依赖的一个接口**。`BaseLLMClient` 有两个实现（`DashScopeClient` / `MockLLMClient`），
业务代码不关心到底谁来算——这让离线演示、CI 和真实调用共用同一套链路。

## 2. 三步链路与失败处理

| 步骤 | 输入 | 输出契约 | 失败处理 |
| --- | --- | --- | --- |
| ① `resume_extract` | 简历纯文本 | `ResumeProfile` | 校验失败回灌重试 ≤3；仍失败 → 简历标记 `failed`，原文保留可重试 |
| ② `match` | 画像 + 岗位要求 | `MatchReport` | 同上；若已有缓存则直接复用 |
| ③ `plan` | 缺口清单 + 时间约束 | `LearningPlan` | 同上；失败时②的结果仍在，用户可稍后重排 |

`llm/structured.py` 的重试不是盲目重采样：它把 Pydantic 的校验错误拼进下一次 user prompt，
要求模型"只输出合法 JSON"，实测比直接重试收敛快得多。

## 3. 缓存与费用

```
cache_key = sha256(简历文本哈希 | 岗位要求 JSON | 岗位权重 | prompt 版本 | 模型名 | 是否 mock)
```

- 命中时**复制一份新记录**并标 `cached=True`，历史记录不错乱，统计仍准确；
- prompt 改了版本号，缓存自动失效——避免"改了提示词却拿到旧结果"这种最坑的调试体验；
- `LLM_DAILY_CALL_LIMIT` 在真实调用前检查，mock 调用不计数。

## 4. 数据模型

```
users ─┬─< resumes
       ├─< applications >─ jobs
       └─< applications >─ analyses ─< plans
                                  └─ (llm_usage 独立记账，不对业务表做外键)
```

`analyses.report_json` / `plans.plan_json` 存完整结构化结果（JSON 列），
既方便前端直接渲染，也方便未来做评估集对比（同一份简历跑不同 prompt 版本的 diff）。

## 5. 前端

- 单页应用，6 个页面，路由级鉴权（`RequireAuth`）；
- 图表是手写 SVG（雷达图 / 进度环 / 进度条），不引图表库：包体小、样式统一；
- 所有请求走 `lib/api.ts` 的统一封装：自动带 token、统一错误信息、401 自动清登录态。

## 6. 部署形态

| 形态 | 说明 |
| --- | --- |
| 本地开发 | Vite dev server（5173）代理 `/api` 到 FastAPI（8000） |
| Docker | `web` 容器用 nginx 托管静态资源并反代 `/api` → `api` 容器 |
| 单容器 | `pnpm build` 后 FastAPI 直接挂载 `frontend/dist`（`main.py` 里已有判断） |

## 7. 可观测性

- 每次调用写 `llm_usage`：`request_id` 是百炼返回的 id，可直接拿去和阿里云控制台对账；
- `/api/v1/system/llm` 暴露当前模式、base_url、模型名、prompt 版本——答辩时投屏即可自证接的是百炼。