import axios, { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from "axios";

export interface TokenStorage {
  getAccessToken(): string | null;
  setAccessToken(token: string): void;
  clearAccessToken(): void;
}

export class LocalTokenStorage implements TokenStorage {
  constructor(private readonly storageKey: string = "access_token") {}

  getAccessToken(): string | null {
    if (typeof window === "undefined") return null;
    return window.localStorage.getItem(this.storageKey);
  }

  setAccessToken(token: string): void {
    if (typeof window === "undefined") return;
    window.localStorage.setItem(this.storageKey, token);
  }

  clearAccessToken(): void {
    if (typeof window === "undefined") return;
    window.localStorage.removeItem(this.storageKey);
  }
}

interface RetryableConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

export function resolveApiBaseUrl(configuredUrl?: string): string {
  const host = typeof window !== "undefined" ? window.location.origin : "http://localhost:8000";
  const raw = configuredUrl || `${host}/api/v1`;
  return raw.replace(/\/analyze\/?$/, "");
}

export function resolveBackendRootUrl(configuredUrl?: string): string {
  return resolveApiBaseUrl(configuredUrl).replace(/\/api\/v1\/?$/, "");
}

export function extractApiErrorMessage(
  error: unknown,
  fallbackMessage: string = "An unexpected error occurred."
): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as { detail?: unknown; message?: string } | undefined;
    if (typeof data?.detail === "string" && data.detail.trim()) {
      return data.detail;
    }
    if (Array.isArray(data?.detail) && data.detail.length > 0) {
      const first = data.detail[0] as { msg?: string };
      if (first?.msg) return first.msg;
    }
    if (typeof data?.message === "string" && data.message.trim()) {
      return data.message;
    }
    if (error.message) return error.message;
  }
  if (error instanceof Error && error.message) {
    return error.message;
  }
  return fallbackMessage;
}

/**
 * Reusable OOP HTTP client with JWT attachment, coalesced refresh-token recovery,
 * and transient GET network retry handling.
 */
export class ApiClient {
  public readonly client: AxiosInstance;
  private refreshPromise: Promise<string | null> | null = null;

  constructor(
    baseURL: string = resolveApiBaseUrl(process.env.NEXT_PUBLIC_API_URL),
    private readonly tokenStorage: TokenStorage = new LocalTokenStorage(),
    private readonly onAuthFailure?: () => void
  ) {
    this.client = axios.create({
      baseURL,
      withCredentials: true,
    });
    this.installInterceptors();
  }

  private installInterceptors(): void {
    this.client.interceptors.request.use((config) => {
      const token = this.tokenStorage.getAccessToken();
      if (token) {
        if (config.headers && typeof config.headers.set === "function") {
          config.headers.set("Authorization", `Bearer ${token}`);
        } else {
          config.headers = config.headers || {};
          config.headers.Authorization = `Bearer ${token}`;
        }
      }
      return config;
    });

    this.client.interceptors.response.use(
      (response) => response,
      async (error: AxiosError) => {
        const originalRequest = error.config as RetryableConfig | undefined;
        if (!originalRequest || originalRequest._retry) {
          return Promise.reject(error);
        }

        if (originalRequest.method === "get" && (!error.response || error.code === "ERR_NETWORK")) {
          originalRequest._retry = true;
          await new Promise((resolve) => setTimeout(resolve, 1000));
          return this.client(originalRequest);
        }

        if (error.response?.status === 401) {
          const url = originalRequest.url || "";
          if (url.includes("/auth/refresh") || url.includes("/auth/login")) {
            return Promise.reject(error);
          }

          originalRequest._retry = true;
          try {
            const freshToken = await this.coalescedRefresh();
            if (freshToken) {
              originalRequest.headers.Authorization = `Bearer ${freshToken}`;
              return this.client(originalRequest);
            }
          } catch (refreshError) {
            this.handleRefreshFailure();
            return Promise.reject(refreshError);
          }
        }

        return Promise.reject(error);
      }
    );
  }

  private async coalescedRefresh(): Promise<string | null> {
    if (!this.refreshPromise) {
      this.refreshPromise = axios
        .post<{ access_token?: string }>(
          `${this.client.defaults.baseURL}/auth/refresh`,
          {},
          { withCredentials: true }
        )
        .then((res) => {
          const nextToken = res.data?.access_token ?? null;
          if (nextToken) {
            this.tokenStorage.setAccessToken(nextToken);
          }
          return nextToken;
        })
        .finally(() => {
          this.refreshPromise = null;
        });
    }
    return this.refreshPromise;
  }

  private handleRefreshFailure(): void {
    this.tokenStorage.clearAccessToken();
    if (this.onAuthFailure) {
      this.onAuthFailure();
      return;
    }
    if (typeof window !== "undefined") {
      const path = window.location.pathname;
      if (!path.startsWith("/login") && !path.startsWith("/register") && path !== "/") {
        window.location.href = "/login/";
      }
    }
  }
}

export const tokenStorage = new LocalTokenStorage();
export const apiClient = new ApiClient(resolveApiBaseUrl(process.env.NEXT_PUBLIC_API_URL), tokenStorage);
export const api = apiClient.client;
