/**
 * API client with JWT authentication.
 * Handles:
 * - Safe base URL normalization (relative `/api`, full `https://...`, or bare Render hostname)
 * - JWT access token injection
 * - Single-flight refresh token rotation (prevents concurrent 401 logouts)
 */

import axios from "axios";

function normalizeApiBase(raw) {
  const val = (raw || "").trim();
  if (!val) return "/api";
  if (val.startsWith("/")) return val.replace(/\/+$/, "") || "/api";

  // Bare hostname (e.g. Render `property: host`) -> prefix https://
  const withScheme = /^https?:\/\//i.test(val) ? val : `https://${val}`;
  const trimmed = withScheme.replace(/\/+$/, "");
  return trimmed.includes("/api") ? trimmed : `${trimmed}/api`;
}

export const API_BASE = normalizeApiBase(import.meta.env.VITE_API_BASE_URL);

const client = axios.create({
  baseURL: API_BASE,
  headers: { "Content-Type": "application/json" },
  timeout: 20000,
});

// Single-flight refresh lock shared across concurrent failing requests
let refreshPromise = null;

function clearAuthAndRedirect() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
  if (window.location.pathname !== "/login") {
    window.location.href = "/login";
  }
}

async function performTokenRefresh() {
  const refresh = localStorage.getItem("refresh_token");
  if (!refresh) {
    throw new Error("No refresh token available");
  }
  const res = await axios.post(`${API_BASE}/auth/refresh/`, { refresh }, { timeout: 10000 });
  const newAccess = res.data.access;
  localStorage.setItem("access_token", newAccess);
  if (res.data.refresh) {
    localStorage.setItem("refresh_token", res.data.refresh);
  }
  return newAccess;
}

// Inject JWT access token into every request
client.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle 401 — serialize refresh across parallel requests
client.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const requestUrl = originalRequest?.url || "";

    const isAuthEndpoint =
      requestUrl.includes("/auth/login/") ||
      requestUrl.includes("/auth/refresh/") ||
      requestUrl.includes("/auth/logout/");

    if (
      error.response?.status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      !isAuthEndpoint
    ) {
      originalRequest._retry = true;
      const refresh = localStorage.getItem("refresh_token");
      if (!refresh) {
        return Promise.reject(error);
      }

      try {
        if (!refreshPromise) {
          refreshPromise = performTokenRefresh().finally(() => {
            refreshPromise = null;
          });
        }
        const newAccess = await refreshPromise;
        originalRequest.headers.Authorization = `Bearer ${newAccess}`;
        return client(originalRequest);
      } catch (refreshError) {
        clearAuthAndRedirect();
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

export default client;
