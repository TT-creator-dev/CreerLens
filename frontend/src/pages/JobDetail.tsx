import { useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { Card, Spinner } from "../components/ui";
import { ApiError, api } from "../lib/api";
import type { Job, Resume } from "../types";

export function JobDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [job, setJob] = useState<Job | null>(null);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [resumeId, setResumeId] = useState<string>(params.get("resume") ?? "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!id) return;
    api.getJob(Number(id)).then(setJob).catch(() => setError("岗位不存在"));
    api.listResumes().then((rows) => {
      setResumes(rows.filter((r) => r.parse_status === "ok"));
      if (!params.get("resume") && rows.length > 0) setResumeId(String(rows[0].id));
    });
  }, [id, params]);

  async function startMatch() {
    if (!job || !resumeId) return;
    setBusy(true);
    setError("");
    try {
      const application = await api.apply(job.id, Number(resumeId));
      const analysis = await api.analyze(application.id);
      navigate(`/analyses/${analysis.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "分析失败，请检查后端与模型配置");
    } finally {
      setBusy(false);
    }
  }

  if (!job) {
    return (
      <Card>
        <div className="empty">{error || <Spinner dark />}</div>
      </Card>
    );
  }

  return (
    <div>
      <div className="page-head">
        <div>
          <div className="row" style={{ marginBottom: 6 }}>
            <Link to="/jobs" className="btn btn-sm btn-ghost" style={{ marginLeft: -10 }}>
              ← 岗位库
            </Link>
          </div>
          <h1 className="page-title">{job.title}</h1>
          <div className="job-meta" style={{ marginTop: 8 }}>
            <span>{job.dept}</span>
            <span>·</span>
            <span>{job.location}</span>
            <span>·</span>
            <span>{job.level}</span>
            <span className="salary">{job.salary_range}</span>
          </div>
        </div>
      </div>

      <div className="grid" style={{ gridTemplateColumns: "1.6fr 1fr", alignItems: "start" }}>
        <div style={{ display: "grid", gap: 16 }}>
          <Card>
            <div className="card-title" style={{ marginBottom: 10 }}>
              岗位描述
            </div>
            <p className="muted" style={{ fontSize: 14 }}>
              {job.description || "（该岗位没有填写详细描述）"}
            </p>
          </Card>

          <Card>
            <div className="card-title" style={{ marginBottom: 12 }}>
              岗位要求 <span className="sub">越靠前权重越高</span>
            </div>
            <div style={{ display: "grid", gap: 10 }}>
              {job.requirements_json.map((req, index) => (
                <div key={index} className="row" style={{ alignItems: "flex-start", gap: 10 }}>
                  <span className="mono muted" style={{ width: 18 }}>
                    {index + 1}
                  </span>
                  <span style={{ flex: 1, fontSize: 13.5 }}>{req.name}</span>
                  <span className={req.must_have ? "tag-must" : "tag-nice"}>
                    {req.must_have ? "硬性" : "加分"}
                  </span>
                </div>
              ))}
            </div>
          </Card>
        </div>

        <Card style={{ position: "sticky", top: 24 }}>
          <div className="card-title" style={{ marginBottom: 12 }}>
            开始匹配
          </div>
          {resumes.length === 0 ? (
            <>
              <p className="muted small">还没有可用的简历，先上传一份。</p>
              <Link to="/resumes" className="btn btn-primary" style={{ marginTop: 12, width: "100%" }}>
                去上传简历
              </Link>
            </>
          ) : (
            <div style={{ display: "grid", gap: 12 }}>
              <div className="field">
                <label>选择简历</label>
                <select
                  className="select"
                  value={resumeId}
                  onChange={(e) => setResumeId(e.target.value)}
                >
                  {resumes.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.filename}
                    </option>
                  ))}
                </select>
              </div>
              <button className="btn btn-primary" onClick={startMatch} disabled={busy}>
                {busy ? <Spinner /> : null}
                {busy ? "正在对标岗位要求…" : "生成匹配报告"}
              </button>
              {busy ? (
                <p className="muted small">
                  正在调用大模型逐条比对，通常 15–40 秒；结果会缓存，重复查看不再计费。
                </p>
              ) : null}
              {error ? <div className="banner banner-error">{error}</div> : null}
              <div className="banner banner-info small">
                匹配结果是"差距诊断"，不是录用结论；面试仍由人来判断。
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}