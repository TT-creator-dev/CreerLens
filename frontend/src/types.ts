export interface User {
  id: number;
  email: string;
  display_name: string;
  role: "candidate" | "hr";
}

export interface Requirement {
  name: string;
  must_have: boolean;
  weight: number;
}

export interface Job {
  id: number;
  title: string;
  dept: string;
  level: string;
  location: string;
  salary_range: string;
  description: string;
  requirements_json: Requirement[];
  weights_json: Record<string, number>;
  is_seed: boolean;
  created_at: string;
}

export interface Skill {
  name: string;
  level: string;
  years: number | null;
  evidence: string;
}

export interface ResumeProfile {
  name: string;
  headline: string;
  years_of_experience: number;
  educations: { school: string; major: string; degree: string; start: string; end: string }[];
  experiences: { company: string; title: string; start: string; end: string; summary: string }[];
  projects: { name: string; role: string; tech: string[]; summary: string }[];
  skills: Skill[];
  certificates: string[];
  languages: string[];
  summary: string;
}

export interface Resume {
  id: number;
  filename: string;
  size_bytes: number;
  parse_status: string;
  parse_error: string;
  profile_json: ResumeProfile | null;
  created_at: string;
}

export interface Application {
  id: number;
  job_id: number;
  resume_id: number;
  status: string;
  created_at: string;
  job_title: string;
  match_score: number | null;
}

export interface Dimension {
  key: string;
  label: string;
  weight: number;
  score: number;
  reason: string;
}

export interface SkillGap {
  name: string;
  priority: "P0" | "P1" | "P2";
  why: string;
  jd_evidence: string;
}

export interface Evidence {
  claim: string;
  quote: string;
  strength: "strong" | "medium" | "weak";
}

export interface MatchReport {
  score: number;
  verdict: string;
  dimensions: Dimension[];
  matched_skills: string[];
  missing_skills: SkillGap[];
  strengths: Evidence[];
  risks: string[];
  advice: string;
}

export interface Analysis {
  id: number;
  application_id: number;
  report_json: MatchReport;
  model: string;
  prompt_version: string;
  cached: boolean;
  mock: boolean;
  duration_ms: number;
  created_at: string;
}

export interface PlanTask {
  title: string;
  type: string;
  est_hours: number;
  resource: { name: string; search_hint: string; kind: string } | null;
  deliverable: string;
}

export interface PlanPhase {
  name: string;
  goal: string;
  weeks: number;
  tasks: PlanTask[];
  milestone: { name: string; check: string };
}

export interface LearningPlan {
  summary: string;
  total_weeks: number;
  total_hours: number;
  weekly_hours: number;
  phases: PlanPhase[];
  portfolio_project: string;
  review_points: string[];
  disclaimer: string;
}

export interface Plan {
  id: number;
  analysis_id: number;
  plan_json: LearningPlan;
  params_json: Record<string, unknown>;
  model: string;
  cached: boolean;
  mock: boolean;
  duration_ms: number;
  created_at: string;
}

export interface LLMInfo {
  mode: "mock" | "live";
  provider: string;
  base_url: string;
  model_main: string;
  model_fast: string;
  api_key_configured: boolean;
  prompts: Record<string, string>;
}

export interface GapRequirementOut {
  gap_name: string;
  requirement: string;
  model: string;
  mock: boolean;
}

export interface UsageRow {
  id: number;
  step: string;
  model: string;
  request_id: string;
  total_tokens: number;
  latency_ms: number;
  mock: boolean;
  ok: boolean;
  error: string;
  created_at: string;
}

export interface UsageSummary {
  total_calls: number;
  live_calls: number;
  mock_calls: number;
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
  by_model: Record<string, number>;
  recent: UsageRow[];
}