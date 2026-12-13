"""CreerLens —— 简历 × 岗位智能匹配与学习计划生成器（FastAPI 入口）。"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import api_router
from app.core.config import PROJECT_DIR, settings
from app.core.db import Base, SessionLocal, engine
from app.llm.client import describe_mode
from app.seed.loader import seed_all

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("creerlens")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        created = seed_all(db)
        if created["jobs"]:
            logger.info("已灌入 %s 条种子岗位", created["jobs"])
        if created["demo_user"]:
            logger.info("已创建演示账号 demo@creerlens.dev")
    mode = describe_mode()
    logger.info("LLM 模式=%s 主模型=%s", mode["mode"], mode["model_main"])
    if mode["mode"] == "live" and not mode["api_key_configured"]:
        logger.warning("MOCK_LLM=0 但未配置 DASHSCOPE_API_KEY，LLM 调用会失败")
    yield


app = FastAPI(
    title="CreerLens API",
    version="0.1.0",
    description=(
        "简历 × 岗位智能匹配与学习计划生成器。\n\n"
        "推理底座：阿里云百炼（DashScope）OpenAI 兼容模式。\n"
        "所有 LLM 输出都经 Pydantic 契约校验，失败自动重试并降级提示。"
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

# 单端口部署：若前端已构建，由后端托管 dist（docker 单容器 / 单机演示都用这个形态）。
# SPA 需要 history 回退：静态资源走 /assets 挂载，其余路径一律回 index.html。
_frontend_dist = PROJECT_DIR / "frontend" / "dist"
_index_html = _frontend_dist / "index.html"
if _index_html.exists():
    app.mount(
        "/assets",
        StaticFiles(directory=str(_frontend_dist / "assets")),
        name="assets",
    )

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str) -> FileResponse:
        if full_path.startswith(("api/", "docs", "openapi.json", "redoc")):
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = (_frontend_dist / full_path).resolve()
        if full_path and candidate.is_file() and str(candidate).startswith(str(_frontend_dist)):
            return FileResponse(candidate)
        return FileResponse(_index_html)


if not _index_html.exists():

    @app.get("/", tags=["system"])
    def root() -> dict:
        return {
            "name": settings.app_name,
            "version": app.version,
            "docs": "/docs",
            "llm": describe_mode(),
            "endpoints": {
                "health": "/api/v1/system/health",
                "llm": "/api/v1/system/llm",
                "usage": "/api/v1/system/usage",
            },
        }


@app.get("/api/v1/debug/prompts", include_in_schema=False)
def debug_prompts() -> dict:
    from app.llm.prompts import prompt_versions

    return prompt_versions()


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)