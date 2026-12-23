"""端到端 API 测试：注册 → 上传简历 → 投递 → 匹配 → 学习计划 → 导出。

全程 MOCK_LLM=1：不联网、不烧钱，可在 CI 里跑。
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.conftest import RESUME_TEXT


def _upload(
    client: TestClient, headers: dict, name: str = "resume.txt", text: str = RESUME_TEXT
) -> dict:
    content = text.encode("utf-8")
    resp = client.post(
        "/api/v1/resumes",
        headers=headers,
        files={"file": (name, content, "text/plain")},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_health_and_llm_mode(client: TestClient) -> None:
    assert client.get("/api/v1/system/health").json()["status"] == "ok"
    info = client.get("/api/v1/system/llm").json()
    assert info["mode"] == "mock"
    assert info["provider"] == "阿里云百炼 DashScope"
    assert info["prompts"]["match"]


def test_register_login_and_me(client: TestClient) -> None:
    register = client.post(
        "/api/v1/auth/register",
        json={"email": "a@b.com", "password": "123456", "display_name": "A", "role": "hr"},
    )
    assert register.status_code == 201
    token = register.json()["access_token"]

    login = client.post("/api/v1/auth/login", json={"email": "a@b.com", "password": "123456"})
    assert login.status_code == 200
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["role"] == "hr"
    assert client.get("/api/v1/auth/me").status_code == 401


def test_seed_jobs_available(client: TestClient, auth_headers: dict) -> None:
    resp = client.get("/api/v1/jobs", headers=auth_headers)
    assert resp.status_code == 200
    jobs = resp.json()
    assert len(jobs) >= 6
    assert any("Python" in j["title"] for j in jobs)


def test_full_flow(client: TestClient, auth_headers: dict) -> None:
    jobs = client.get("/api/v1/jobs", headers=auth_headers).json()
    job = next(j for j in jobs if "Python" in j["title"])

    resume = _upload(client, auth_headers)
    assert resume["parse_status"] == "ok"
    profile = resume["profile_json"]
    assert any(s["name"] == "Python" for s in profile["skills"])

    application = client.post(
        "/api/v1/applications",
        headers=auth_headers,
        json={"job_id": job["id"], "resume_id": resume["id"]},
    )
    assert application.status_code == 201, application.text

    analysis = client.post(
        f"/api/v1/applications/{application.json()['id']}/analyze", headers=auth_headers
    )
    assert analysis.status_code == 201, analysis.text
    report = analysis.json()["report_json"]
    assert 0 < report["score"] <= 100
    assert len(report["dimensions"]) == 5
    assert all(d["weight"] >= 0 for d in report["dimensions"])
    # 契约守卫：结论不得出现淘汰类措辞
    assert "淘汰" not in report["verdict"]

    plan = client.post(
        f"/api/v1/analyses/{analysis.json()['id']}/plan",
        headers=auth_headers,
        json={"weekly_hours": 12, "target_weeks": 8, "level": "有基础"},
    )
    assert plan.status_code == 201, plan.text
    plan_json = plan.json()["plan_json"]
    assert plan_json["total_hours"] == 96
    assert len(plan_json["phases"]) >= 2
    phase_weeks = sum(p["weeks"] for p in plan_json["phases"])
    assert abs(phase_weeks - plan_json["total_weeks"]) < 0.6

    md = client.get(f"/api/v1/plans/{plan.json()['id']}/export", headers=auth_headers)
    assert md.status_code == 200
    assert "学习计划" in md.text

    html = client.get(
        f"/api/v1/analyses/{analysis.json()['id']}/export?format=html", headers=auth_headers
    )
    assert html.status_code == 200
    assert "<table>" in html.text

    usage = client.get("/api/v1/system/usage").json()
    assert usage["mock_calls"] >= 3
    assert usage["live_calls"] == 0


def test_cache_reuse(client: TestClient, auth_headers: dict) -> None:
    job = client.get("/api/v1/jobs", headers=auth_headers).json()[0]
    resume = _upload(client, auth_headers)
    app_id = client.post(
        "/api/v1/applications",
        headers=auth_headers,
        json={"job_id": job["id"], "resume_id": resume["id"]},
    ).json()["id"]

    first = client.post(f"/api/v1/applications/{app_id}/analyze", headers=auth_headers).json()
    second = client.post(
        f"/api/v1/applications/{app_id}/analyze", headers=auth_headers
    ).json()
    assert first["cached"] is False
    assert second["cached"] is True
    assert second["report_json"] == first["report_json"]


def test_reject_unsupported_file(client: TestClient, auth_headers: dict) -> None:
    resp = client.post(
        "/api/v1/resumes",
        headers=auth_headers,
        files={"file": ("resume.exe", b"MZ...", "application/octet-stream")},
    )
    assert resp.status_code == 400


def test_reject_short_resume(client: TestClient, auth_headers: dict) -> None:
    resp = client.post(
        "/api/v1/resumes",
        headers=auth_headers,
        files={"file": ("resume.txt", b"hello", "text/plain")},
    )
    assert resp.status_code == 400
    assert "过少" in resp.json()["detail"]


def test_gap_requirement_for_bilipath(client: TestClient, auth_headers: dict) -> None:
    """技能缺口 → 一句话需求（喂给 BiliPath）。"""
    jobs = client.get("/api/v1/jobs", headers=auth_headers).json()
    job = next(j for j in jobs if "前端" in j["title"])  # 后端简历投前端岗，必然有缺口
    resume = _upload(client, auth_headers)
    app_id = client.post(
        "/api/v1/applications",
        headers=auth_headers,
        json={"job_id": job["id"], "resume_id": resume["id"]},
    ).json()["id"]
    analysis = client.post(f"/api/v1/applications/{app_id}/analyze", headers=auth_headers).json()
    gaps = analysis["report_json"]["missing_skills"]
    assert gaps, "模拟引擎应对不匹配的岗位给出缺口"
    gap_name = gaps[0]["name"]

    resp = client.post(
        f"/api/v1/analyses/{analysis['id']}/gap-requirement",
        headers=auth_headers,
        json={"gap_name": gap_name},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["gap_name"] == gap_name
    assert 4 <= len(body["requirement"]) <= 500
    assert gap_name in body["requirement"] or gap_name.lower() in body["requirement"].lower()
    assert body["mock"] is True

    missing = client.post(
        f"/api/v1/analyses/{analysis['id']}/gap-requirement",
        headers=auth_headers,
        json={"gap_name": "不存在的技能"},
    )
    assert missing.status_code == 404


def test_requires_auth(client: TestClient) -> None:
    assert client.get("/api/v1/jobs").status_code == 401
    assert client.post("/api/v1/resumes").status_code == 401