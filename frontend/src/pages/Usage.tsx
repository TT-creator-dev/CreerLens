import { useEffect, useState } from "react";
import { Card, Spinner } from "../components/ui";
import { api } from "../lib/api";
import type { LLMInfo, UsageSummary } from "../types";

export function UsagePage() {
  const [usage, setUsage] = useState<UsageSummary | null>(null);
  const [info, setInfo] = useState<LLMInfo | null>(null);

  useEffect(() => {
    api.usage().then(setUsage).catch(() => setUsage(null));
    api.llmInfo().then(setInfo).catch(() => setInfo(null));
  }, []);

  if (!usage) {
    return (
      <Card>
        <div className="empty">
          <Spinner dark />
        </div>
      </Card>
    );
  }

  return (
    <div>
      <div className="page-head">
        <div>
          <h1 className="page-title">模型用量</h1>
          <p className="page-desc">
            每次调用都会记录模型名、request_id、token 与耗时——这也是"确实接了阿里云百炼"的现场证据。
          </p>
        </div>
      </div>

      <div className="grid g3" style={{ marginBottom: 16 }}>
        <Card className="card-tight">
          <div className="stat-label">调用次数</div>
          <div className="stat-num">{usage.total_calls}</div>
          <div className="muted small">
            真实 {usage.live_calls} · 离线 {usage.mock_calls}
          </div>
        </Card>
        <Card className="card-tight">
          <div className="stat-label">累计 token</div>
          <div className="stat-num">{usage.total_tokens.toLocaleString()}</div>
          <div className="muted small">
            输入 {usage.prompt_tokens.toLocaleString()} · 输出{" "}
            {usage.completion_tokens.toLocaleString()}
          </div>
        </Card>
        <Card className="card-tight">
          <div className="stat-label">当前模式</div>
          <div className="stat-num" style={{ fontSize: 18 }}>
            {info?.mode === "live" ? "实时调用" : "离线样例"}
          </div>
          <div className="muted small">
            {info?.mode === "live" ? info.model_main : "MOCK_LLM=1"}
          </div>
        </Card>
      </div>

      <Card style={{ marginBottom: 16 }}>
        <div className="row spread">
          <div className="card-title">接入信息</div>
          {info ? (
            <span className={info.mode === "live" ? "chip chip-brand" : "chip chip-warn"}>
              {info.mode === "live" ? "阿里云百炼 · DashScope" : "离线样例模式"}
            </span>
          ) : null}
        </div>
        {info ? (
          <dl className="kv" style={{ marginTop: 12 }}>
            <dt>Provider</dt>
            <dd>{info.provider}</dd>
            <dt>Base URL</dt>
            <dd className="mono" style={{ wordBreak: "break-all" }}>
              {info.base_url}
            </dd>
            <dt>主模型</dt>
            <dd className="mono">{info.model_main}</dd>
            <dt>轻量模型</dt>
            <dd className="mono">{info.model_fast}</dd>
            <dt>Key 状态</dt>
            <dd>{info.api_key_configured ? "已配置" : "未配置（仅离线模式可用）"}</dd>
            <dt>Prompt 版本</dt>
            <dd className="mono">
              {Object.entries(info.prompts)
                .map(([k, v]) => `${k} v${v}`)
                .join(" · ")}
            </dd>
          </dl>
        ) : null}
      </Card>

      <Card>
        <div className="card-title" style={{ marginBottom: 10 }}>
          最近调用
        </div>
        <table className="table">
          <thead>
            <tr>
              <th>步骤</th>
              <th>模型</th>
              <th>request_id</th>
              <th>token</th>
              <th>耗时</th>
              <th>状态</th>
              <th>时间</th>
            </tr>
          </thead>
          <tbody>
            {usage.recent.map((row) => (
              <tr key={row.id}>
                <td>
                  <span className="chip">{row.step}</span>
                </td>
                <td className="mono">{row.model}</td>
                <td className="mono" style={{ maxWidth: 200, overflow: "hidden", textOverflow: "ellipsis" }}>
                  {row.request_id || "—"}
                </td>
                <td className="mono">{row.total_tokens}</td>
                <td className="mono">{row.latency_ms}ms</td>
                <td>
                  {row.ok ? (
                    <span className="chip chip-ok">成功</span>
                  ) : (
                    <span className="chip chip-p0" title={row.error}>
                      失败
                    </span>
                  )}
                </td>
                <td className="small muted">{new Date(row.created_at).toLocaleString()}</td>
              </tr>
            ))}
            {usage.recent.length === 0 ? (
              <tr>
                <td colSpan={7} className="muted small">
                  还没有调用记录
                </td>
              </tr>
            ) : null}
          </tbody>
        </table>
      </Card>
    </div>
  );
}