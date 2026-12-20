import { AxiosInstance } from "axios";
import { api } from "../ApiClient";
import {
  InterviewAnswer,
  JobFinderResult,
  JobSession,
  RankingResult,
  ResumeOptimization,
  SessionDetailResponse,
  SkillGapAnalysis,
} from "../types";

export class HiringService {
  constructor(private readonly http: AxiosInstance = api) {}

  private buildMultipartPayload(files: File[], fields: Record<string, string>): FormData {
    const formData = new FormData();
    Object.entries(fields).forEach(([key, value]) => {
      formData.append(key, value);
    });
    files.forEach((file) => {
      formData.append("files", file);
    });
    return formData;
  }

  async analyzeCandidates(jobDescription: string, files: File[]): Promise<RankingResult[]> {
    const formData = this.buildMultipartPayload(files, { job_description: jobDescription });
    const response = await this.http.post<RankingResult[]>("/analyze", formData);
    return response.data;
  }

  async analyzeSkillGap(jobDescription: string, files: File[]): Promise<SkillGapAnalysis> {
    const formData = this.buildMultipartPayload(files, { job_description: jobDescription });
    const response = await this.http.post<SkillGapAnalysis>("/skill-gap", formData);
    return response.data;
  }

  async optimizeResume(jobDescription: string, files: File[]): Promise<ResumeOptimization> {
    const formData = this.buildMultipartPayload(files, { job_description: jobDescription });
    const response = await this.http.post<ResumeOptimization>("/optimize", formData);
    return response.data;
  }

  async findJobs(files: File[], location: string, experienceLevel: string): Promise<JobFinderResult> {
    const formData = this.buildMultipartPayload(files, {
      location,
      experience_level: experienceLevel,
    });
    const response = await this.http.post<JobFinderResult>("/jobs", formData);
    return response.data;
  }

  async exportResumePdf(markdown: string): Promise<Blob> {
    const response = await this.http.post<Blob>(
      "/export/pdf",
      { markdown },
      { responseType: "blob" }
    );
    return response.data;
  }

  async getSessions(): Promise<JobSession[]> {
    const response = await this.http.get<JobSession[]>("/sessions/");
    return response.data;
  }

  async getSessionDetails(sessionId: string): Promise<SessionDetailResponse> {
    const response = await this.http.get<SessionDetailResponse>(`/sessions/${sessionId}`);
    return response.data;
  }

  async deleteSession(sessionId: string): Promise<void> {
    await this.http.delete(`/sessions/${sessionId}`);
  }

  async submitInterviewAnswer(
    sessionId: string,
    questionText: string,
    userAnswerText: string
  ): Promise<InterviewAnswer> {
    const response = await this.http.post<InterviewAnswer>("/interview/submit", {
      session_id: sessionId,
      question_text: questionText,
      user_answer_text: userAnswerText,
    });
    return response.data;
  }

  async getInterviewHistory(sessionId: string): Promise<InterviewAnswer[]> {
    const response = await this.http.get<InterviewAnswer[]>(`/interview/session/${sessionId}`);
    return response.data;
  }
}

export const hiringService = new HiringService();
