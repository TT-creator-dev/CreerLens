import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Spinner } from "../components/ui";
import { ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";

const DEMO = { email: "demo@creerlens.dev", password: "demo1234" };

export function LoginPage() {
  const { login, register } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState(DEMO.email);
  const [password, setPassword] = useState(DEMO.password);
  const [displayName, setDisplayName] = useState("");
  const [role, setRole] = useState("candidate");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [params] = useSearchParams();

  // 演示直达：/login?demo=1&next=/jobs —— 用演示账号登录后跳转到目标页
  useEffect(() => {
    if (params.get("demo") !== "1") return;
    let cancelled = false;
    (async () => {
      try {
        await login(DEMO.email, DEMO.password);
        if (!cancelled) navigate(params.get("next") || "/", { replace: true });
      } catch {
        if (!cancelled) setError("演示账号尚未初始化，请先注册或用演示账号登录");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [params, login, navigate]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (mode === "login") await login(email, password);
      else await register({ email, password, display_name: displayName || email.split("@")[0], role });
      navigate("/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "网络异常，请确认后端已启动");
    } finally {
      setBusy(false);
    }
  }

  async function demo() {
    setBusy(true);
    setError("");
    try {
      await login(DEMO.email, DEMO.password);
      navigate("/");
    } catch {
      setMode("register");
      setEmail(DEMO.email);
      setPassword(DEMO.password);
      setError("演示账号尚未初始化，请用同样的邮箱与密码注册后体验");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-shell">
      <div className="auth-card">
        <div style={{ textAlign: "center", marginBottom: 22 }}>
          <div className="brand-mark" style={{ margin: "0 auto 12px", width: 46, height: 46, fontSize: 22 }}>
            C
          </div>
          <h1 style={{ fontSize: 24 }}>CreerLens</h1>
          <p className="muted" style={{ marginTop: 6 }}>
            简历 × 岗位智能匹配 · 一键生成学习计划
          </p>
        </div>

        <div className="card">
          <div className="auth-tabs">
            <div
              className={`auth-tab ${mode === "login" ? "active" : ""}`}
              onClick={() => setMode("login")}
            >
              登录
            </div>
            <div
              className={`auth-tab ${mode === "register" ? "active" : ""}`}
              onClick={() => setMode("register")}
            >
              注册
            </div>
          </div>

          <form onSubmit={submit} style={{ display: "grid", gap: 12 }}>
            <div className="field">
              <label>邮箱</label>
              <input
                className="input"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
              />
            </div>
            <div className="field">
              <label>密码</label>
              <input
                className="input"
                type="password"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="至少 6 位"
              />
            </div>
            {mode === "register" ? (
              <>
                <div className="field">
                  <label>昵称</label>
                  <input
                    className="input"
                    value={displayName}
                    onChange={(e) => setDisplayName(e.target.value)}
                    placeholder="怎么称呼你"
                  />
                </div>
                <div className="field">
                  <label>身份</label>
                  <select className="select" value={role} onChange={(e) => setRole(e.target.value)}>
                    <option value="candidate">求职者（看自己的匹配与计划）</option>
                    <option value="hr">HR（查看所有投递）</option>
                  </select>
                </div>
              </>
            ) : null}

            {error ? <div className="banner banner-error">{error}</div> : null}

            <button className="btn btn-primary" type="submit" disabled={busy} style={{ marginTop: 4 }}>
              {busy ? <Spinner /> : null}
              {mode === "login" ? "登录" : "创建账号"}
            </button>
          </form>

          <div style={{ marginTop: 14, textAlign: "center" }}>
            <button className="btn btn-sm btn-ghost" onClick={demo} disabled={busy}>
              使用演示账号一键进入
            </button>
          </div>
        </div>

        <p className="muted small" style={{ textAlign: "center", marginTop: 16 }}>
          本工具面向求职者自查，不构成任何录用结论；简历仅用于本次分析。
        </p>
      </div>
    </div>
  );
}