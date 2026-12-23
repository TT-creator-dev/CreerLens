"""MySQL 冒烟脚本（CI / 本地验证用）。

用法（README 已内置）：
    set DATABASE_URL=mysql+pymysql://user:pass@127.0.0.1:3306/creerlens?charset=utf8mb4
    set MOCK_LLM=1
    python backend/scripts/mysql_smoke.py

做的事：重建全部表 → 灌种子岗位/演示账号 → 写一条带 BLOB 的简历并读回 → 打印结果。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402

from app import models  # noqa: E402
from app.core.db import Base, SessionLocal, engine  # noqa: E402
from app.seed.loader import seed_all  # noqa: E402

SAMPLE = "冒烟测试简历：3 年 Python 后端，熟悉 FastAPI、MySQL、Redis、Docker。" * 4


def main() -> int:
    if engine.url.database and "mysql" not in engine.url.drivername:
        # 允许 sqlite，但提示
        print("warning: DATABASE_URL 不是 MySQL:", engine.url)

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        seeded = seed_all(db)
        user = db.scalar(select(models.User))
        assert user is not None
        resume = models.Resume(
            user_id=user.id,
            filename="smoke.txt",
            size_bytes=len(SAMPLE.encode()),
            file_content=SAMPLE.encode("utf-8"),
            raw_text=SAMPLE,
            text_hash="smoke-hash",
            parse_status="ok",
        )
        db.add(resume)
        db.commit()
        db.refresh(resume)
        blob = db.scalar(select(models.Resume.file_content).where(models.Resume.id == resume.id))
        assert blob == SAMPLE.encode("utf-8"), "BLOB 往返失败"
        print("seeded:", seeded)
        print("resume id:", resume.id, "blob bytes:", len(blob or b""))
        print("mysql smoke ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())