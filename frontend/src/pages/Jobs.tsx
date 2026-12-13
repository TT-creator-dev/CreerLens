import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Card, Empty, Spinner } from "../components/ui";
import { api } from "../lib/api";
import type { Job } from "../types";

export function JobsPage() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const resumeId = params.get("resume");
  const [jobs, setJobs] = useState<Job[]>([]);
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const timer = setTimeout(() => {
      setLoading(true);
      api
        .listJobs(q)
        .then(setJobs)
        .catch(() => setJobs([]))
        .finally(() => setLoading(false));
    }, 220);
    return () => clearTimeout(timer);
  }, [q]);

  function open(job: Job) {
    navigate(`/jobs/${job.id}${resumeId ? `?resume=${resumeId}` : ""}`);
  }

  return (
    <div>
      <div className="page-head">
        <div>
          <h1 className="page-title">岗位库</h1>
          <p className="page-desc">
            {resumeId
              ? "已选好简历，点任意岗位即可开始匹配诊断。"
              : "内置 6 个真实感岗位（后端 / 前端 / 算法 / 数据 / 测试 / 产品），也可以直接粘贴 JD 自己定义。"}
          </p>
        </div>
        <div className="row">
          <input
            className="input"
            placeholder="搜岗位、部门或城市"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            style={{ width: 240 }}
          />
        </div>
      </div>

      {loading ? (
        <Card>
          <div className="empty">
            <Spinner dark />
          </div>
        </Card>
      ) : jobs.length === 0 ? (
        <Card>
          <Empty title="没有匹配的岗位" hint="换个关键词试试" />
        </Card>
      ) : (
        <div className="grid g2">
          {jobs.map((job) => (
            <Card key={job.id} className="job-card" >
              <div className="row spread" onClick={() => open(job)} style={{ cursor: "pointer" }}>
                <div className="job-title">{job.title}</div>
                <div className="salary">{job.salary_range}</div>
              </div>
              <div className="job-meta" onClick={() => open(job)} style={{ cursor: "pointer" }}>
                <span>{job.dept}</span>
                <span>·</span>
                <span>{job.location}</span>
                <span>·</span>
                <span>{job.level}</span>
                {job.is_seed ? <span className="chip chip-outline">示例 JD</span> : null}
              </div>
              <div className="job-req">
                {job.requirements_json.map((r) => r.name).join("；")}
              </div>
              <div className="row spread" style={{ marginTop: "auto", paddingTop: 6 }}>
                <span className="muted small">{job.requirements_json.length} 条硬性要求</span>
                <button className="btn btn-sm" onClick={() => open(job)}>
                  {resumeId ? "用这份简历匹配 →" : "查看详情 →"}
                </button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}