import { useEffect, useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import type { ReactNode } from "react";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { LLMInfo } from "../types";

const NAV = [
  { to: "/", label: "首页", icon: "◎", end: true },
  { to: "/resumes", label: "我的简历", icon: "▤" },
  { to: "/jobs", label: "岗位库", icon: "◈" },
  { to: "/analyses", label: "分析记录", icon: "◑" },
  { to: "/usage", label: "模型用量", icon: "▦" },
];

export function Layout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [info, setInfo] = useState<LLMInfo | null>(null);

  useEffect(() => {
    api
      .llmInfo()
      .then(setInfo)
      .catch(() => setInfo(null));
  }, []);

  return (
    <div className="app">
      <aside className="sidebar">
        <Link to="/" className="brand">
          <div className="brand-mark">C</div>
          <div>
            <div className="brand-name">CreerLens</div>
            <div className="brand-sub">简历 × 岗位 智能匹配</div>
          </div>
        </Link>

        <nav className="nav">
          {NAV.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            >
              <span className="nav-ico">{item.icon}</span>
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-foot">
          {info ? (
            <div className={`mode-pill ${info.mode === "live" ? "live" : ""}`}>
              <span className="dot" />
              <span>
                {info.mode === "live" ? "阿里云百炼 · 实时推理" : "离线样例模式（未调用 API）"}
                <br />
                <span style={{ opacity: 0.75 }}>
                  {info.mode === "live" ? info.model_main : "设置 MOCK_LLM=0 接真模型"}
                </span>
              </span>
            </div>
          ) : null}
          {user ? (
            <div className="row spread" style={{ padding: "0 4px" }}>
              <div style={{ minWidth: 0 }}>
                <div style={{ fontSize: 13, fontWeight: 600, overflow: "hidden", textOverflow: "ellipsis" }}>
                  {user.display_name}
                </div>
                <div className="muted small">{user.role === "hr" ? "HR" : "求职者"}</div>
              </div>
              <button
                className="btn btn-sm btn-ghost"
                onClick={() => {
                  logout();
                  navigate("/login");
                }}
              >
                退出
              </button>
            </div>
          ) : null}
        </div>
      </aside>

      <main className="main">{children}</main>
    </div>
  );
}