import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Card } from "../components/ui";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { Analysis, LLMInfo, Resume, UsageSummary } from "../types";

export function HomePage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [analyses, setAnalyses] = useState<Analysis[]>([]);
  const [info, setInfo] = useState<LLMInfo | null>(null);
  const [usage, setUsage] = useState<UsageSummary | null>(null);

  useEffect(() => {
    api.listResumes().then(setResumes).catch(() => setResumes([]));
    api.listAnalyses().then(setAnalyses).catch(() => setAnalyses([]));
    api.llmInfo().then(setInfo).catch(() => setInfo(null));
    api.usage().then(setUsage).catch(() => setUsage(null));
  }, []);

  return (
    <div>
      <section className="hero">
        <div className="hero-copy">
          <span className="hero-eyebrow">
            <span className="dot" style={{ background: "var(--brand)" }} />
            接阿里云百炼 · 结构化输出 · 可离线演示
          </span>
          <h1>
            把「我差在哪」，
            <br />
            变成<em>可以照着做的学习计划</em>。
          </h1>
          <p>
            上传简历、选一个目标岗位，CreerLens 会用大模型逐条对标岗位要求，给出带证据的差距诊断，
            再按你每周能投入的时间，排出一份能执行、能验收的学习计划。
          </p>
          <div className="hero-actions">
            <button className="btn btn-primary" onClick={() => navigate("/resumes")}>
              上传简历，开始诊断
            </button>
            <button className="btn" onClick={() => navigate("/jobs")}>
              先看看岗位库
            </button>
          </div>
          <p className="muted small" style={{ marginTop: 18 }}>
            你好，{user?.display_name}。今天可以从一份简历开始。
          </p>
        </div>

        <div className="hero-side">
          <Card className="stat-card">
            <div className="stat-label">已完成分析</div>
            <div className="stat-num">{analyses.length}</div>
            <div className="muted small">
              最近一次匹配分：
              {analyses[0]?.report_json?.score ?? "—"}
            </div>
          </Card>
          <Card className="stat-card">
            <div className="stat-label">我的简历</div>
            <div className="stat-num">{resumes.length}</div>
            <div className="muted small">
              {resumes[0] ? `最新：${resumes[0].filename}` : "还没有上传简历"}
            </div>
          </Card>
          <Card className="stat-card">
            <div className="stat-label">模型</div>
            <div className="stat-num" style={{ fontSize: 18 }}>
              {info?.mode === "live" ? info.model_main : "离线样例"}
            </div>
            <div className="muted small">
              {info?.mode === "live" ? "阿里云百炼 DashScope" : "MOCK_LLM=1，不消耗额度"}
            </div>
            <div className="muted small" style={{ marginTop: 4 }}>
              累计 token：{usage?.total_tokens ?? 0}
            </div>
          </Card>
        </div>
      </section>

      <div className="grid g3" style={{ marginBottom: 22 }}>
        <Card>
          <div className="feature-ico">◍</div>
          <h3 style={{ marginTop: 12, fontSize: 16 }}>证据驱动的诊断</h3>
          <p className="muted small" style={{ marginTop: 6 }}>
            每条优势都附简历原文引用，每个缺口都指向岗位原文要求，拒绝"感觉你很合适"。
          </p>
        </Card>
        <Card>
          <div className="feature-ico">◔</div>
          <h3 style={{ marginTop: 12, fontSize: 16 }}>可执行的计划</h3>
          <p className="muted small" style={{ marginTop: 6 }}>
            按「每周几小时、几周内」排期，任务带工时与产出物，阶段有里程碑和验收标准。
          </p>
        </Card>
        <Card>
          <div className="feature-ico">◈</div>
          <h3 style={{ marginTop: 12, fontSize: 16 }}>工程可复现</h3>
          <p className="muted small" style={{ marginTop: 6 }}>
            结构化输出 + 校验重试 + 结果缓存，Mock 模式无 Key 也能跑通全流程，方便评审。
          </p>
        </Card>
      </div>

      <div className="grid g2">
        <Card>
          <div className="card-title" style={{ marginBottom: 12 }}>
            三步走完
          </div>
          <div className="steps">
            <div className="step">
              <div className="step-no">1</div>
              <div>
                <div style={{ fontWeight: 600, fontSize: 13.5 }}>上传简历</div>
                <div className="muted small">PDF / DOCX / TXT 均可，自动抽取并结构化</div>
              </div>
            </div>
            <div className="step">
              <div className="step-no">2</div>
              <div>
                <div style={{ fontWeight: 600, fontSize: 13.5 }}>选岗位做匹配</div>
                <div className="muted small">逐条对标岗位要求，得到分数与缺口清单</div>
              </div>
            </div>
            <div className="step">
              <div className="step-no">3</div>
              <div>
                <div style={{ fontWeight: 600, fontSize: 13.5 }}>生成学习计划</div>
                <div className="muted small">设定每周投入时间，导出 Markdown / 打印 PDF</div>
              </div>
            </div>
          </div>
        </Card>

        <Card>
          <div className="row spread" style={{ marginBottom: 10 }}>
            <div className="card-title">最近的分析</div>
            <Link to="/analyses" className="btn btn-sm btn-ghost">
              全部 →
            </Link>
          </div>
          {analyses.length === 0 ? (
            <p className="muted small">还没有分析记录，去上传一份简历试试。</p>
          ) : (
            <div style={{ display: "grid", gap: 8 }}>
              {analyses.slice(0, 4).map((a) => (
                <Link
                  key={a.id}
                  to={`/analyses/${a.id}`}
                  className="row spread"
                  style={{ padding: "9px 11px", borderRadius: 10, background: "#fafbff", border: "1px solid var(--line)" }}
                >
                  <span style={{ fontSize: 13.5 }}>
                    {a.report_json?.verdict?.slice(0, 22) ?? "匹配报告"}…
                  </span>
                  <span className="chip chip-brand">{Math.round(a.report_json?.score ?? 0)} 分</span>
                </Link>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}