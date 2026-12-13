import type { CSSProperties, ReactNode } from "react";
import type { Dimension } from "../types";

export function Card({
  children,
  className = "",
  style,
}: {
  children: ReactNode;
  className?: string;
  style?: CSSProperties;
}) {
  return (
    <div className={`card ${className}`} style={style}>
      {children}
    </div>
  );
}

export function SectionTitle({ children, sub }: { children: ReactNode; sub?: string }) {
  return (
    <div className="card-title">
      {children}
      {sub ? <span className="sub">{sub}</span> : null}
    </div>
  );
}

export function Spinner({ dark = false }: { dark?: boolean }) {
  return <span className={`spinner ${dark ? "spinner-dark" : ""}`} aria-hidden />;
}

export function Empty({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="empty">
      <div style={{ fontSize: 26 }}>🗂️</div>
      <div style={{ fontWeight: 600, marginTop: 8, color: "var(--ink-2)" }}>{title}</div>
      {hint ? <div className="muted" style={{ marginTop: 4 }}>{hint}</div> : null}
    </div>
  );
}

export function PriorityChip({ priority }: { priority: string }) {
  const cls = priority === "P0" ? "chip chip-p0" : priority === "P1" ? "chip chip-warn" : "chip";
  return <span className={cls}>{priority}</span>;
}

/** 匹配度环形进度 */
export function ScoreRing({ score, size = 128 }: { score: number; size?: number }) {
  const radius = (size - 14) / 2;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, score));
  const offset = circumference * (1 - clamped / 100);
  const color = clamped >= 75 ? "#0e9f6e" : clamped >= 50 ? "#4f46e5" : "#d97706";
  return (
    <div className="score-ring" style={{ width: size, height: size, flexBasis: size }}>
      <svg width={size} height={size}>
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="#eef0f8" strokeWidth={10} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={10}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{ transition: "stroke-dashoffset 0.8s ease" }}
        />
      </svg>
      <div className="score-center">
        <div>
          <div className="score-num" style={{ color }}>
            {Math.round(clamped)}
          </div>
          <div className="score-cap">匹配度</div>
        </div>
      </div>
    </div>
  );
}

/** 五维雷达图（纯 SVG，零依赖） */
export function RadarChart({
  dimensions,
  size = 240,
}: {
  dimensions: Dimension[];
  size?: number;
}) {
  const items = dimensions.slice(0, 6);
  if (items.length < 3) return null;
  const cx = size / 2;
  const cy = size / 2;
  const r = size / 2 - 34;
  const angle = (index: number) => (Math.PI * 2 * index) / items.length - Math.PI / 2;
  const point = (index: number, ratio: number) => {
    const a = angle(index);
    return [cx + Math.cos(a) * r * ratio, cy + Math.sin(a) * r * ratio];
  };

  const rings = [0.25, 0.5, 0.75, 1];
  const valuePoints = items.map((d, i) => point(i, Math.max(0.05, d.score / 100)));
  const polygon = valuePoints.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ");

  return (
    <svg width={size} height={size} role="img" aria-label="五维能力雷达图">
      {rings.map((ratio) => (
        <polygon
          key={ratio}
          points={items.map((_, i) => point(i, ratio).map((v) => v.toFixed(1)).join(",")).join(" ")}
          fill="none"
          stroke="#e8eaf5"
          strokeWidth={1}
        />
      ))}
      {items.map((_, i) => {
        const [x, y] = point(i, 1);
        return <line key={i} x1={cx} y1={cy} x2={x} y2={y} stroke="#e8eaf5" strokeWidth={1} />;
      })}
      <polygon points={polygon} fill="rgba(79,70,229,0.16)" stroke="#4f46e5" strokeWidth={2} />
      {valuePoints.map(([x, y], i) => (
        <circle key={i} cx={x} cy={y} r={3.5} fill="#4f46e5" />
      ))}
      {items.map((d, i) => {
        const [x, y] = point(i, 1.16);
        return (
          <text
            key={d.key}
            x={x}
            y={y}
            fontSize={11}
            fill="#4b4f6b"
            textAnchor={x > cx + 6 ? "start" : x < cx - 6 ? "end" : "middle"}
            dominantBaseline="middle"
          >
            {d.label}
          </text>
        );
      })}
    </svg>
  );
}

export function DimensionBars({ dimensions }: { dimensions: Dimension[] }) {
  return (
    <div style={{ display: "grid", gap: 10 }}>
      {dimensions.map((d) => (
        <div key={d.key}>
          <div className="bar-row">
            <span style={{ color: "var(--ink-2)" }}>{d.label}</span>
            <div className="bar">
              <i style={{ width: `${Math.max(3, Math.min(100, d.score))}%` }} />
            </div>
            <span className="mono" style={{ textAlign: "right" }}>
              {Math.round(d.score)}
            </span>
          </div>
          <div className="muted small" style={{ paddingLeft: 86 }}>
            {d.reason} · 权重 {Math.round(d.weight * 100)}%
          </div>
        </div>
      ))}
    </div>
  );
}