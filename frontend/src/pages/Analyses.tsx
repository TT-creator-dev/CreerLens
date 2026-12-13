import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Card, Empty, ScoreRing } from "../components/ui";
import { api } from "../lib/api";
import type { Analysis } from "../types";

export function AnalysesPage() {
  const [rows, setRows] = useState<Analysis[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .listAnalyses()
      .then(setRows)
      .catch(() => setRows([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <div className="page-head">
        <div>
          <h1 className="page-title">分析记录</h1>
          <p className="page-desc">
            每次匹配都会落库并带缓存标记；相同简历 + 相同岗位 + 相同 prompt 版本会直接复用结果。
          </p>
        </div>
      </div>

      {loading ? (
        <Card>
          <div className="empty">加载中…</div>
        </Card>
      ) : rows.length === 0 ? (
        <Card>
          <Empty title="还没有分析记录" hint="去岗位库选一个岗位，用简历做一次匹配" />
        </Card>
      ) : (
        <div style={{ display: "grid", gap: 12 }}>
          {rows.map((a) => (
            <Card key={a.id} className="card-tight">
              <div className="row spread">
                <div className="row" style={{ gap: 14 }}>
                  <ScoreRing score={a.report_json?.score ?? 0} size={62} />
                  <div>
                    <div style={{ fontWeight: 650, fontSize: 14 }}>
                      #{a.id} · {a.report_json?.verdict?.slice(0, 40) ?? "匹配报告"}
                    </div>
                    <div className="row" style={{ marginTop: 6 }}>
                      <span className="chip">{a.model}</span>
                      <span className="chip">prompt v{a.prompt_version}</span>
                      {a.cached ? <span className="chip chip-ok">缓存命中</span> : null}
                      {a.mock ? <span className="chip chip-warn">离线样例</span> : null}
                      <span className="muted small">{new Date(a.created_at).toLocaleString()}</span>
                    </div>
                  </div>
                </div>
                <Link to={`/analyses/${a.id}`} className="btn btn-sm">
                  查看报告 →
                </Link>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}