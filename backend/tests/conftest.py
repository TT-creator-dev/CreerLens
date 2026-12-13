"""pytest 全局配置：强制离线模式 + 独立测试库，绝不真实调用百炼。"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # backend/
sys.path.insert(0, str(ROOT))

os.environ["MOCK_LLM"] = "1"
os.environ["APP_ENV"] = "test"
os.environ["SECRET_KEY"] = "test-secret-key"
TEST_DB = ROOT / "data" / "test_creerlens.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["STORAGE_DIR"] = str(ROOT / "data" / "test_uploads")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _clean_db():
    TEST_DB.parent.mkdir(parents=True, exist_ok=True)
    TEST_DB.unlink(missing_ok=True)
    for suffix in ("-wal", "-shm"):
        Path(str(TEST_DB) + suffix).unlink(missing_ok=True)
    yield
    engine.dispose()
    TEST_DB.unlink(missing_ok=True)


@pytest.fixture()
def client() -> TestClient:
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


RESUME_TEXT = """张伟
后端开发工程师｜3 年经验｜本科

教育背景
2017-2021 某某大学 计算机科学与技术 本科

工作经历
2021.07-2024.06 某互联网公司 Python 后端开发
- 使用 FastAPI 与 SQLAlchemy 开发招聘平台核心接口，日均请求 200 万
- 用 Redis 做热点岗位缓存，接口 P99 从 800ms 降到 120ms
- 使用 Docker 与 Linux 完成服务部署，参与 CI 流水线搭建

项目经历
简历解析服务：负责 PDF 文本抽取与结构化，接入大模型 API 做信息抽取，准确率 92%

技能
Python、FastAPI、MySQL、Redis、Docker、Linux、Git
"""


@pytest.fixture()
def resume_payload() -> dict:
    return {"filename": "resume.txt", "content": RESUME_TEXT}


@pytest.fixture()
def auth_headers(client: TestClient) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "candidate@example.com",
            "password": "secret123",
            "display_name": "张伟",
            "role": "candidate",
        },
    )
    assert resp.status_code == 201, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}