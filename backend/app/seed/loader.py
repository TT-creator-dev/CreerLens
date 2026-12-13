"""启动时的一次性数据初始化：种子岗位 + 演示账号。"""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Job, User

SEED_FILE = Path(__file__).resolve().parent / "jobs.json"

DEMO_EMAIL = "demo@creerlens.dev"
DEMO_PASSWORD = "demo1234"


def seed_jobs(db: Session) -> int:
    """首次启动灌入种子岗位，保证新用户有东西可点。"""
    if db.scalar(select(Job).limit(1)):
        return 0
    data = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    for item in data:
        db.add(
            Job(
                title=item["title"],
                dept=item.get("dept", ""),
                level=item.get("level", ""),
                location=item.get("location", ""),
                salary_range=item.get("salary_range", ""),
                description=item.get("description", ""),
                requirements_json=item.get("requirements", []),
                weights_json=item.get("weights", {}),
                is_seed=True,
            )
        )
    db.commit()
    return len(data)


def seed_demo_user(db: Session) -> bool:
    """演示账号：评委不用注册也能点进来看（README 里写明了这是公共只读体验账号）。"""
    if db.scalar(select(User).where(User.email == DEMO_EMAIL)):
        return False
    db.add(
        User(
            email=DEMO_EMAIL,
            pwd_hash=hash_password(DEMO_PASSWORD),
            display_name="演示用户",
            role="candidate",
        )
    )
    db.commit()
    return True


def seed_all(db: Session) -> dict[str, int | bool]:
    return {"jobs": seed_jobs(db), "demo_user": seed_demo_user(db)}