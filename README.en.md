# CreerLens · Resume × Job Matching with an LLM-generated Study Plan

> Upload a resume, pick a target job → get an **evidence-backed gap analysis** → receive a **week-by-week learning plan** you can actually follow.
> Inference backend: **Alibaba Cloud Model Studio (Bailian / DashScope), Qwen models**, via the OpenAI-compatible API.

[中文 README](README.md)

## What it does

| Capability | Detail |
| --- | --- |
| Resume parsing | PDF / DOCX / TXT / MD → plain text → structured profile (validated by Pydantic) |
| Job library | 6 seeded JDs (backend / frontend / ML / data / QA / PM); HR users can create their own |
| Match report | Overall score, 5-dimension radar, matched/missing skills, interview risks |
| Evidence chain | Every strength quotes the resume; every gap quotes the JD — no unsupported claims |
| Learning plan | 3 phases, task-level hours, resources as search hints, milestones, portfolio project |
| Export | Markdown, or print-ready HTML (save as PDF in the browser) |
| Observability | Every LLM call is persisted: model, `request_id`, tokens, latency |
| Runs offline | `MOCK_LLM=1` exercises the same pipeline with a deterministic local engine |

## Architecture

```
React (Vite + TS) ──REST──► FastAPI ──► MySQL 8 (7 tables + resume LONGBLOB)
                              ├──► LLM abstraction ──► DashScope (OpenAI-compatible)
                              └──► Mock engine (offline demo & CI)
```

One analysis = three structured calls:
`resume_extract` (qwen3.8-flash) → `match` (qwen3.7-plus) → `plan` (qwen3.7-plus).
Each call goes through `JSON parse → Pydantic validation → retry with the validation error fed back`.
Results are cached by `sha256(resume + job + model + prompt version)`.

## Quick start

```bash
git clone https://github.com/TT-creator-dev/CreerLens.git && cd CreerLens
docker compose up --build      # web: http://localhost:8080, api docs: http://localhost:8000/docs
```

Default `MOCK_LLM=1`: no API key required. Demo account: `demo@creerlens.dev` / `demo1234`.

To use the real model, set in `.env`:

```ini
MOCK_LLM=0
DASHSCOPE_API_KEY=sk-...
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
MODEL_MAIN=qwen3.7-plus
MODEL_FAST=qwen3.8-flash
```

> ⚠️ DashScope API keys are region-scoped. A Beijing key hitting another region's endpoint returns `401 invalid_api_key`.

## Tests

```bash
cd backend && pytest -q     # 19 tests, fully offline
ruff check backend
cd frontend && pnpm build
```

## Ethics

CreerLens is a **job-seeker self-assessment tool**, not an automated screening system. It never infers age, gender,
marital or fertility status, ethnicity or health; the output schema rejects rejection-style wording; resumes are used
only for the requested analysis and can be deleted at any time.

## License

MIT