import { AxiosInstance } from "axios";
import { api, resolveBackendRootUrl } from "../ApiClient";
import { OnboardingPayload, TokenResponse, User } from "../types";

export class AuthService {
  constructor(private readonly http: AxiosInstance = api) {}

  async register(email: string, password: string, fullName?: string): Promise<User> {
    const response = await this.http.post<User>("/auth/register", {
      email,
      password,
      full_name: fullName || undefined,
    });
    return response.data;
  }

  async login(email: string, password: string): Promise<TokenResponse> {
    const formData = new URLSearchParams();
    formData.append("username", email);
    formData.append("password", password);

    const response = await this.http.post<TokenResponse>("/auth/login", formData, {
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
    });
    return response.data;
  }

  async getMe(explicitToken?: string): Promise<User> {
    const response = await this.http.get<User>(
      "/auth/me",
      explicitToken ? { headers: { Authorization: `Bearer ${explicitToken}` } } : undefined
    );
    return response.data;
  }

  async updateOnboarding(payload: OnboardingPayload): Promise<User> {
    const response = await this.http.patch<User>("/auth/onboarding", payload);
    return response.data;
  }

  async logout(): Promise<void> {
    await this.http.post("/auth/logout");
  }

  async changePassword(oldPassword: string, newPassword: string): Promise<void> {
    await this.http.post("/auth/change-password", {
      old_password: oldPassword,
      new_password: newPassword,
    });
  }

  async deleteAccount(): Promise<void> {
    await this.http.delete("/auth/account");
  }

  async checkHealth(): Promise<boolean> {
    try {
      const rootUrl = resolveBackendRootUrl(process.env.NEXT_PUBLIC_API_URL);
      const res = await fetch(`${rootUrl}/health`);
      return res.ok;
    } catch {
      return false;
    }
  }
}

export const authService = new AuthService();
