import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Card, Spinner } from "../components/ui";
import { api } from "../lib/api";
import type { Plan } from "../types";

const TYPE_LABEL: Record<string, string> = {
  learn: "学习",
  practice: "练习",
  build: "实战",
  review: "复盘",
};

export function PlanPage() {
  const { id } = useParams();
  const [plan, setPlan] = useState<Plan | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!id) return;
    api.getPlan(Number(id)).then(setPlan).catch(() => setError("学习计划不存在"));
  }, [id]);

  if (!plan) {
    return (
      <Card>
        <div className="empty">{error || <Spinner dark />}</div>
      </Card>
    );
  }

  const data = plan.plan_json;

  return (
    <div>
      <div className="page-head">
        <div>
          <Link to={`/analyses/${plan.analysis_id}`} className="btn btn-sm btn-ghost" style={{ marginLeft: -10 }}>
            ← 返回匹配报告
          </Link>
          <h1 className="page-title" style={{ marginTop: 6 }}>
            学习计划 #{plan.id}
          </h1>
          <p className="page-desc">{data.summary}</p>
        </div>
        <div className="row">
          <button
            className="btn btn-sm"
            onClick={() => api.download(`/plans/${plan.id}/export`, `learning-plan-${plan.id}.md`)}
          >
            导出 Markdown
          </button>
          <button
            className="btn btn-sm"
            onClick={() => api.openHtml(`/plans/${plan.id}/export?format=html`)}
          >
            打印 / 存 PDF
          </button>
        </div>
      </div>

      <div className="grid g3" style={{ marginBottom: 18 }}>
        <Card className="card-tight">
          <div className="stat-label">总周期</div>
          <div className="stat-num">{data.total_weeks} 周</div>
        </Card>
        <Card className="card-tight">
          <div className="stat-label">每周投入</div>
          <div className="stat-num">{data.weekly_hours} 小时</div>
        </Card>
        <Card className="card-tight">
          <div className="stat-label">总时长</div>
          <div className="stat-num">{data.total_hours} 小时</div>
        </Card>
      </div>

      {data.phases.map((phase, index) => (
        <Card key={index} style={{ marginBottom: 16 }}>
          <div className="phase">
            <div className="phase-name">{phase.name}</div>
            <div className="muted small" style={{ marginTop: 4 }}>
              {phase.goal} · 预计 {phase.weeks} 周
            </div>

            <table className="table" style={{ marginTop: 12 }}>
              <thead>
                <tr>
                  <th style={{ width: "42%" }}>任务</th>
                  <th>类型</th>
                  <th>工时</th>
                  <th>资源 / 检索词</th>
                  <th>产出物</th>
                </tr>
              </thead>
              <tbody>
                {phase.tasks.map((task, taskIndex) => (
                  <tr key={taskIndex}>
                    <td style={{ fontWeight: 550 }}>{task.title}</td>
                    <td>
                      <span className="chip">{TYPE_LABEL[task.type] ?? task.type}</span>
                    </td>
                    <td className="mono">{task.est_hours}h</td>
                    <td className="small muted">
                      {task.resource ? (
                        <>
                          <div>{task.resource.name}</div>
                          <div style={{ color: "var(--ink-3)" }}>搜：{task.resource.search_hint}</div>
                        </>
                      ) : (
                        "—"
                      )}
                    </td>
                    <td className="small muted">{task.deliverable || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>

            <div className="milestone">
              里程碑 · <strong>{phase.milestone.name}</strong> —— {phase.milestone.check}
            </div>
          </div>
        </Card>
      ))}

      <div className="grid g2">
        <Card>
          <div className="card-title" style={{ marginBottom: 8 }}>
            作品集建议
          </div>
          <p className="muted small">{data.portfolio_project || "—"}</p>
          {data.review_points.length > 0 ? (
            <>
              <div className="card-title" style={{ margin: "14px 0 8px" }}>
                复盘检查点
              </div>
              <ul style={{ margin: 0, paddingLeft: 18, display: "grid", gap: 6 }}>
                {data.review_points.map((point, index) => (
                  <li key={index} className="muted small">
                    {point}
                  </li>
                ))}
              </ul>
            </>
          ) : null}
        </Card>
        <Card>
          <div className="card-title" style={{ marginBottom: 8 }}>
            计划参数
          </div>
          <dl className="kv">
            <dt>模型</dt>
            <dd className="mono">{plan.model}</dd>
            <dt>每周投入</dt>
            <dd>{String(plan.params_json.weekly_hours)} 小时</dd>
            <dt>目标周期</dt>
            <dd>{String(plan.params_json.target_weeks)} 周</dd>
            <dt>水平</dt>
            <dd>{String(plan.params_json.level)}</dd>
            <dt>缓存</dt>
            <dd>{plan.cached ? "命中（未重复计费）" : "新生成"}</dd>
            <dt>生成时间</dt>
            <dd>{new Date(plan.created_at).toLocaleString()}</dd>
          </dl>
          <div className="banner" style={{ marginTop: 14 }}>
            {data.disclaimer}
          </div>
        </Card>
      </div>

      {error ? <div className="banner banner-error" style={{ marginTop: 12 }}>{error}</div> : null}
    </div>
  );
}