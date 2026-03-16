import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const api = axios.create({
  baseURL: `${API_URL}/api`,
  headers: { "Content-Type": "application/json" },
});

// Attach token from localStorage
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("leadforge_token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// ─── Lead API ────────────────────────────────────────────────────────────────

export const leadsApi = {
  list: (params?: Record<string, unknown>) =>
    api.get("/leads", { params }).then((r) => r.data),

  get: (id: string) => api.get(`/leads/${id}`).then((r) => r.data),

  update: (id: string, data: Record<string, unknown>) =>
    api.patch(`/leads/${id}`, data).then((r) => r.data),

  delete: (id: string) => api.delete(`/leads/${id}`),

  search: (params: { city: string; country: string; business_type: string }) =>
    api.post("/leads/search", params).then((r) => r.data),

  getJob: (jobId: string) =>
    api.get(`/leads/search/${jobId}`).then((r) => r.data),

  listJobs: () => api.get("/leads/search").then((r) => r.data),
};

// ─── Campaign API ─────────────────────────────────────────────────────────────

export const campaignsApi = {
  list: () => api.get("/campaigns").then((r) => r.data),

  get: (id: string) => api.get(`/campaigns/${id}`).then((r) => r.data),

  create: (data: Record<string, unknown>) =>
    api.post("/campaigns", data).then((r) => r.data),

  update: (id: string, data: Record<string, unknown>) =>
    api.patch(`/campaigns/${id}`, data).then((r) => r.data),

  sendEmails: (campaignId: string, leadIds: string[]) =>
    api
      .post(`/campaigns/${campaignId}/send`, { lead_ids: leadIds, campaign_id: campaignId })
      .then((r) => r.data),

  getEmails: (campaignId: string) =>
    api.get(`/campaigns/${campaignId}/emails`).then((r) => r.data),

  getQuota: () => api.get("/campaigns/quota/today").then((r) => r.data),
};

// ─── Analytics API ────────────────────────────────────────────────────────────

export const analyticsApi = {
  dashboard: () => api.get("/analytics/dashboard").then((r) => r.data),
  leadsOverTime: () => api.get("/analytics/leads-over-time").then((r) => r.data),
};

// ─── Export API ───────────────────────────────────────────────────────────────

export const exportApi = {
  csv: (params?: Record<string, unknown>) => {
    const url = new URL(`${API_URL}/api/exports/leads.csv`);
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== null) url.searchParams.set(k, String(v));
      });
    }
    window.open(url.toString(), "_blank");
  },

  excel: (params?: Record<string, unknown>) => {
    const url = new URL(`${API_URL}/api/exports/leads.xlsx`);
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v !== undefined && v !== null) url.searchParams.set(k, String(v));
      });
    }
    window.open(url.toString(), "_blank");
  },
};

// ─── Auth API ─────────────────────────────────────────────────────────────────

export const authApi = {
  register: (data: { email: string; password: string; full_name?: string }) =>
    api.post("/auth/register", data).then((r) => r.data),

  login: (email: string, password: string) => {
    const form = new FormData();
    form.append("username", email);
    form.append("password", password);
    return api
      .post("/auth/token", form, {
        headers: { "Content-Type": "multipart/form-data" },
      })
      .then((r) => r.data);
  },

  me: () => api.get("/auth/me").then((r) => r.data),
};
