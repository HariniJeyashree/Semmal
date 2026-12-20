export type RoleMode = "candidate" | "recruiter";

export interface User {
  id: string;
  email: string;
  full_name?: string | null;
  role_mode: RoleMode;
  target_role?: string | null;
  experience_level: string;
  onboarding_completed: boolean;
}

export interface OnboardingPayload {
  full_name?: string;
  role_mode: RoleMode;
  target_role?: string;
  experience_level: string;
  onboarding_completed: boolean;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface RankingResult {
  id?: string;
  session_id?: string;
  candidate_id: string;
  candidate_name: string;
  score: number;
  reasoning: string;
  bias_flag: boolean;
  bias_details?: string | null;
  interview_plan?: string | null;
}

export interface ResourceLink {
  title: string;
  url: string;
  type: string;
}

export interface SkillGap {
  skill: string;
  importance: string;
  resources: ResourceLink[];
}

export interface SkillGapAnalysis {
  missing_skills: SkillGap[];
  matching_skills: string[];
  llm_provider?: string;
}

export interface ResumeOptimization {
  overall_feedback: string;
  rewritten_resume: string;
  llm_provider?: string;
}

export interface JobPortalLink {
  portal_name: string;
  url: string;
  message: string;
}

export interface TargetRole {
  title: string;
  search_keywords: string;
  match_reasoning: string;
  links: JobPortalLink[];
}

export interface JobFinderResult {
  market_insights: string;
  target_roles: TargetRole[];
  llm_provider?: string;
}

export interface JobSession {
  id: string;
  user_id?: string;
  job_title: string;
  job_description?: string;
  created_at: string;
}

export interface SessionDetailResponse {
  session: JobSession;
  results: RankingResult[];
}

export interface InterviewAnswer {
  id: string;
  session_id: string;
  question_text: string;
  user_answer_text: string;
  ai_feedback: string;
  score: number;
  created_at: string;
}
