import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Card, Empty, SectionTitle, Spinner } from "../components/ui";
import { ApiError, api } from "../lib/api";
import type { Resume } from "../types";

export function ResumesPage() {
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement>(null);
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [over, setOver] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  function refresh() {
    api.listResumes().then(setResumes).catch(() => setResumes([]));
  }

  useEffect(refresh, []);

  async function upload(file: File) {
    setBusy(true);
    setError("");
    try {
      const resume = await api.uploadResume(file);
      refresh();
      if (resume.parse_status !== "ok") {
        setError(resume.parse_error || "简历已保存，但结构化没有成功，可稍后重试。");
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "上传失败，请确认后端服务在运行");
    } finally {
      setBusy(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  }

  async function remove(id: number) {
    await fetch(`/api/v1/resumes/${id}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${localStorage.getItem("creerlens_token")}` },
    });
    refresh();
  }

  return (
    <div>
      <div className="page-head">
        <div>
          <h1 className="page-title">我的简历</h1>
          <p className="page-desc">
            支持 PDF / DOCX / TXT，上传后自动抽取文本并结构化。扫描版 PDF 抽不到字时会明确提示，
            不会拿空内容去忽悠模型。
          </p>
        </div>
      </div>

      <Card style={{ marginBottom: 18 }}>
        <div
          className={`dropzone ${over ? "over" : ""}`}
          onDragOver={(e) => {
            e.preventDefault();
            setOver(true);
          }}
          onDragLeave={() => setOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setOver(false);
            const file = e.dataTransfer.files?.[0];
            if (file) upload(file);
          }}
          onClick={() => inputRef.current?.click()}
        >
          <div className="dropzone-icon">{busy ? <Spinner dark /> : "⬆️"}</div>
          <div style={{ fontWeight: 650, marginTop: 8 }}>
            {busy ? "正在解析简历并结构化…" : "拖拽简历到这里，或点击选择文件"}
          </div>
          <div className="muted small" style={{ marginTop: 4 }}>
            单个文件 ≤ 10MB；建议上传可复制文字的 PDF 或 DOCX
          </div>
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,.docx,.txt,.md"
            hidden
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) upload(file);
            }}
          />
        </div>
        {error ? <div className="banner banner-error" style={{ marginTop: 12 }}>{error}</div> : null}
      </Card>

      {resumes.length === 0 ? (
        <Card>
          <Empty title="还没有简历" hint="上传一份，10 秒内就能看到结构化画像" />
        </Card>
      ) : (
        <div style={{ display: "grid", gap: 14 }}>
          {resumes.map((resume) => (
            <Card key={resume.id}>
              <div className="row spread" style={{ alignItems: "flex-start" }}>
                <div>
                  <SectionTitle sub={`${(resume.size_bytes / 1024).toFixed(1)} KB · ${new Date(resume.created_at).toLocaleString()}`}>
                    {resume.filename}
                  </SectionTitle>
                  <div className="row" style={{ marginTop: 8 }}>
                    {resume.parse_status === "ok" ? (
                      <span className="chip chip-ok">已结构化</span>
                    ) : (
                      <span className="chip chip-warn">{resume.parse_status}</span>
                    )}
                    {resume.profile_json?.years_of_experience ? (
                      <span className="chip">{resume.profile_json.years_of_experience} 年经验</span>
                    ) : null}
                    {resume.profile_json?.educations?.[0]?.degree ? (
                      <span className="chip">{resume.profile_json.educations[0].degree}</span>
                    ) : null}
                  </div>
                </div>
                <div className="row">
                  <button className="btn btn-sm" onClick={() => navigate(`/jobs?resume=${resume.id}`)}>
                    拿它去匹配岗位 →
                  </button>
                  <button className="btn btn-sm btn-ghost" onClick={() => remove(resume.id)}>
                    删除
                  </button>
                </div>
              </div>

              {resume.profile_json ? (
                <div style={{ marginTop: 14 }}>
                  <div className="muted small" style={{ marginBottom: 6 }}>
                    {resume.profile_json.headline || resume.profile_json.summary}
                  </div>
                  <div className="row">
                    {(resume.profile_json.skills || []).slice(0, 12).map((s) => (
                      <span key={s.name} className="chip chip-outline" title={s.evidence}>
                        {s.name}
                      </span>
                    ))}
                  </div>
                </div>
              ) : null}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}