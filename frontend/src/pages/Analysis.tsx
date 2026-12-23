import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Card, DimensionBars, PriorityChip, RadarChart, ScoreRing, Spinner } from "../components/ui";
import { ApiError, api } from "../lib/api";
import type { Analysis, Plan } from "../types";

// BiliPath 联合工具地址：可用 VITE_BILIPATH_URL 覆盖（默认是局域网里那台）
const BILIPATH_URL = (
  (import.meta.env.VITE_BILIPATH_URL as string | undefined) || "http://192.168.31.246:7860"
).replace(/\/+$/, "");

export function AnalysisPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [weeklyHours, setWeeklyHours] = useState(10);
  const [targetWeeks, setTargetWeeks] = useState(8);
  const [level, setLevel] = useState("有基础");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [reqBusy, setReqBusy] = useState<string | null>(null);
  const [reqError, setReqError] = useState("");

  useEffect(() => {
    if (!id) return;
    api.getAnalysis(Number(id)).then(setAnalysis).catch(() => setError("分析记录不存在"));
    api.listPlans(Number(id)).then(setPlans).catch(() => setPlans([]));
  }, [id]);

  async function generatePlan() {
    if (!analysis) return;
    setBusy(true);
    setError("");
    try {
      const plan = await api.createPlan(analysis.id, {
        weekly_hours: weeklyHours,
        target_weeks: targetWeeks,
        level,
      });
      navigate(`/plans/${plan.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "生成失败，请稍后重试");
    } finally {
      setBusy(false);
    }
  }

  /** 去学习（推荐）：先用 LLM 把缺口转成一句需求，再带着 req/gap/source 打开 BiliPath，由它自动填入并生成大纲。 */
  async function goLearn(gapName: string) {
    if (!analysis) return;
    // 必须在点击的同步阶段先开窗口，否则 await 之后会被浏览器当成弹窗拦截
    const win = window.open("", "_blank");
    setReqBusy(gapName);
    setReqError("");
    try {
      const res = await api.gapRequirement(analysis.id, gapName);
      const query = new URLSearchParams({
        req: res.requirement,
        gap: gapName,
        source: "creerlens",
      });
      const url = `${BILIPATH_URL}/?${query.toString()}`;
      if (win) win.location.href = url;
      else window.location.href = url;
    } catch (err) {
      win?.close();
      setReqError(err instanceof ApiError ? err.message : "生成学习需求失败，请稍后重试");
    } finally {
      setReqBusy(null);
    }
  }

  function selfLearn() {
    window.open(`${BILIPATH_URL}/`, "_blank", "noopener,noreferrer");
  }

  if (!analysis) {
    return (
      <Card>
        <div className="empty">{error || <Spinner dark />}</div>
      </Card>
    );
  }

  const report = analysis.report_json;

  return (
    <div>
      <div className="page-head">
        <div>
          <Link to="/analyses" className="btn btn-sm btn-ghost" style={{ marginLeft: -10 }}>
            ← 分析记录
          </Link>
          <h1 className="page-title" style={{ marginTop: 6 }}>
            匹配报告 #{analysis.id}
          </h1>
          <div className="row" style={{ marginTop: 8 }}>
            <span className="chip chip-brand">{analysis.model}</span>
            <span className="chip">prompt v{analysis.prompt_version}</span>
            {analysis.cached ? <span className="chip chip-ok">缓存命中，未重复计费</span> : null}
            {analysis.mock ? <span className="chip chip-warn">离线样例模式</span> : null}
            <span className="muted small">耗时 {analysis.duration_ms} ms</span>
          </div>
        </div>
        <div className="row">
          <button
            className="btn btn-sm"
            onClick={() => api.download(`/analyses/${analysis.id}/export`, `match-report-${analysis.id}.md`)}
          >
            导出 Markdown
          </button>
          <button
            className="btn btn-sm"
            onClick={() => api.openHtml(`/analyses/${analysis.id}/export?format=html`)}
          >
            打印版 HTML
          </button>
        </div>
      </div>

      {error ? <div className="banner banner-error" style={{ marginBottom: 14 }}>{error}</div> : null}

      <div className="grid" style={{ gridTemplateColumns: "1fr 1.25fr", marginBottom: 16 }}>
        <Card>
          <div className="score-wrap">
            <ScoreRing score={report.score} />
            <div>
              <div className="muted small">综合匹配度</div>
              <p style={{ fontSize: 14, marginTop: 6, fontWeight: 500 }}>{report.verdict}</p>
              <div className="row" style={{ marginTop: 10 }}>
                <span className="chip chip-ok">命中 {report.matched_skills.length} 项</span>
                <span className="chip chip-warn">待补 {report.missing_skills.length} 项</span>
              </div>
            </div>
          </div>
        </Card>
        <Card>
          <div className="card-title" style={{ marginBottom: 4 }}>
            五维能力雷达
          </div>
          <div style={{ display: "grid", placeItems: "center" }}>
            <RadarChart dimensions={report.dimensions} size={250} />
          </div>
        </Card>
      </div>

      <div className="grid g2" style={{ marginBottom: 16 }}>
        <Card>
          <div className="card-title" style={{ marginBottom: 12 }}>
            维度拆解
          </div>
          <DimensionBars dimensions={report.dimensions} />
        </Card>

        <Card>
          <div className="row spread" style={{ marginBottom: 12 }}>
            <div className="card-title">
              技能缺口 <span className="sub">按优先级排序</span>
            </div>
            <button
              className="btn btn-sm"
              onClick={selfLearn}
              title="打开 BiliPath，自己填写学习需求"
            >
              自学习
            </button>
          </div>
          {reqError ? <div className="banner banner-error" style={{ marginBottom: 10 }}>{reqError}</div> : null}
          {report.missing_skills.length === 0 ? (
            <p className="muted small">岗位要求项基本都有对应证据，暂无明显硬缺口。</p>
          ) : (
            <div style={{ display: "grid", gap: 10 }}>
              {report.missing_skills.map((gap) => (
                <div
                  key={gap.name}
                  style={{ padding: "10px 12px", borderRadius: 10, border: "1px solid var(--line)", background: "#fbfbff" }}
                >
                  <div className="row spread">
                    <span style={{ fontWeight: 600, fontSize: 13.5 }}>{gap.name}</span>
                    <PriorityChip priority={gap.priority} />
                  </div>
                  <div className="muted small" style={{ marginTop: 4 }}>
                    {gap.why}
                  </div>
                  {gap.jd_evidence ? (
                    <div className="muted small" style={{ marginTop: 4, color: "var(--ink-3)" }}>
                      岗位原文：{gap.jd_evidence}
                    </div>
                  ) : null}
                  <div className="row" style={{ marginTop: 10, gap: 8 }}>
                    <button
                      className="btn btn-sm btn-primary"
                      disabled={reqBusy === gap.name}
                      onClick={() => goLearn(gap.name)}
                      title="用 AI 把缺口转成一句学习需求，并在 BiliPath 自动生成知识大纲"
                    >
                      {reqBusy === gap.name ? (
                        <>
                          <Spinner /> 生成中…
                        </>
                      ) : (
                        "去学习（推荐）"
                      )}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}

          {report.matched_skills.length > 0 ? (
            <>
              <div className="muted small" style={{ margin: "14px 0 6px" }}>
                已命中技能
              </div>
              <div className="row">
                {report.matched_skills.map((skill) => (
                  <span key={skill} className="chip chip-ok">
                    {skill}
                  </span>
                ))}
              </div>
            </>
          ) : null}
        </Card>
      </div>

      <div className="grid g2" style={{ marginBottom: 16 }}>
        <Card>
          <div className="card-title" style={{ marginBottom: 12 }}>
            优势（附简历原文）
          </div>
          {report.strengths.length === 0 ? (
            <p className="muted small">暂未抽取到足够有力的证据片段。</p>
          ) : (
            <div style={{ display: "grid", gap: 10 }}>
              {report.strengths.map((item, index) => (
                <div key={index}>
                  <div style={{ fontWeight: 600, fontSize: 13.5 }}>{item.claim}</div>
                  <div className="quote" style={{ marginTop: 5 }}>
                    「{item.quote}」
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card>
          <div className="card-title" style={{ marginBottom: 12 }}>
            面试风险与建议
          </div>
          {report.risks.length > 0 ? (
            <ul style={{ margin: 0, paddingLeft: 18, display: "grid", gap: 6 }}>
              {report.risks.map((risk, index) => (
                <li key={index} className="muted" style={{ fontSize: 13.5 }}>
                  {risk}
                </li>
              ))}
            </ul>
          ) : null}
          {report.advice ? (
            <div className="banner banner-info" style={{ marginTop: 12 }}>
              {report.advice}
            </div>
          ) : null}
        </Card>
      </div>

      <Card>
        <div className="card-title" style={{ marginBottom: 4 }}>
          生成学习计划
        </div>
        <p className="muted small" style={{ marginBottom: 14 }}>
          基于上面的缺口清单排期。投入时间越具体，计划越好用。
        </p>
        <div className="grid g3" style={{ marginBottom: 12 }}>
          <div className="field">
            <label>每周可投入（小时）</label>
            <input
              className="input"
              type="number"
              min={1}
              max={80}
              value={weeklyHours}
              onChange={(e) => setWeeklyHours(Number(e.target.value))}
            />
          </div>
          <div className="field">
            <label>目标周期（周）</label>
            <input
              className="input"
              type="number"
              min={1}
              max={52}
              value={targetWeeks}
              onChange={(e) => setTargetWeeks(Number(e.target.value))}
            />
          </div>
          <div className="field">
            <label>当前水平</label>
            <select className="select" value={level} onChange={(e) => setLevel(e.target.value)}>
              <option value="零基础">零基础</option>
              <option value="有基础">有基础</option>
              <option value="进阶">进阶</option>
            </select>
          </div>
        </div>
        <div className="row spread">
          <span className="muted small">
            预计总投入 {weeklyHours * targetWeeks} 小时
          </span>
          <button className="btn btn-primary" onClick={generatePlan} disabled={busy}>
            {busy ? <Spinner /> : null}
            {busy ? "正在排计划…" : "生成学习计划"}
          </button>
        </div>

        {plans.length > 0 ? (
          <div style={{ marginTop: 16 }}>
            <div className="muted small" style={{ marginBottom: 6 }}>
              历史计划
            </div>
            <div className="row">
              {plans.map((plan) => (
                <Link key={plan.id} to={`/plans/${plan.id}`} className="btn btn-sm">
                  计划 #{plan.id}（{String(plan.params_json.weekly_hours)}h/周）
                </Link>
              ))}
            </div>
          </div>
        ) : null}
      </Card>
    </div>
  );
}