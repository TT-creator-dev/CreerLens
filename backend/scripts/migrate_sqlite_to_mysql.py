"""把 SQLite 里的全部数据迁移到 MySQL（一次性脚本）。

用法（在项目根目录执行）：
    set PYTHONPATH=backend/.libs
    python backend/scripts/migrate_sqlite_to_mysql.py --source data/creerlens.db

行为：
- 目标库的表由 SQLAlchemy 自动创建（create_all）
- 目标库若已有数据，默认中止；加 --force 先清空业务表再灌
- 简历原件若只存在磁盘（老版本），会从 storage_path 读进 file_content 字段
- 保留原主键 id，保证外键引用一致
- 源表用原生 SQL 读取（兼容老 schema：没有 file_content 列也能迁）
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import JSON, DateTime, create_engine, delete, func, select, text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app import models  # noqa: E402
from app.core.db import Base  # noqa: E402

ORDER = [
    models.User,
    models.Job,
    models.Resume,
    models.Application,
    models.Analysis,
    models.Plan,
    models.LLMUsage,
]

_TZ = re.compile(r"([+-]\d{2}):?(\d{2})$")


def _parse_dt(value: object) -> object:
    if not isinstance(value, str):
        return value
    cleaned = _TZ.sub(r"\1\2", value.strip())
    try:
        return datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
    except ValueError:
        return value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default=str(BACKEND_DIR.parent / "data" / "creerlens.db"))
    parser.add_argument("--target", default="", help="默认取 .env 的 DATABASE_URL")
    parser.add_argument("--force", action="store_true", help="目标库非空时先清空")
    args = parser.parse_args()

    from app.core.config import settings

    source_url = f"sqlite:///{Path(args.source).as_posix()}"
    target_url = args.target or settings.database_url
    if target_url.startswith("sqlite"):
        print("目标仍是 SQLite，请把 .env 的 DATABASE_URL 改成 mysql+pymysql://... 或在 --target 指定")
        return 1

    src = create_engine(source_url)
    dst = create_engine(target_url)
    Base.metadata.create_all(bind=dst)

    with Session(dst) as s_dst:
        existing = s_dst.scalar(select(func.count()).select_from(models.User)) or 0
        if existing:
            if not args.force:
                print(f"目标库已有 {existing} 个用户，默认中止；加 --force 可清空重灌")
                return 1
            for model in reversed(ORDER):
                s_dst.execute(delete(model))
            s_dst.commit()
            print("已清空目标库业务表")

        counts: dict[str, int] = {}
        with src.connect() as s_src:
            for model in ORDER:
                table = model.__table__
                rows = s_src.execute(text(f"SELECT * FROM {table.name}")).mappings().all()
                for row in rows:
                    row = dict(row)
                    values: dict[str, object] = {}
                    for col in table.columns:
                        if col.name not in row:
                            continue
                        value = row[col.name]
                        if isinstance(col.type, JSON) and isinstance(value, str):
                            value = json.loads(value)
                        if isinstance(col.type, DateTime):
                            value = _parse_dt(value)
                        values[col.name] = value
                    if (
                        model is models.Resume
                        and not values.get("file_content")
                        and values.get("storage_path")
                    ):
                        p = Path(str(values["storage_path"]))
                        if p.exists():
                            values["file_content"] = p.read_bytes()
                    s_dst.add(model(**values))
                s_dst.commit()
                counts[table.name] = len(rows)
        print("迁移完成：", counts)

        for model in ORDER:
            n = s_dst.scalar(select(func.count()).select_from(model)) or 0
            print(f"  {model.__tablename__:14s} {n} 行")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())