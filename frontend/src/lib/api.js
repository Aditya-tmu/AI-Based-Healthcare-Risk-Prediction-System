const API_BASE = (import.meta.env.VITE_API_BASE || "http://localhost:8000").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message, status, detail) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

async function request(path, { method = "GET", token = null, body = null, isForm = false } = {}) {
  const headers = {};
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  if (body && !isForm) {
    headers["Content-Type"] = "application/json";
  }

  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
    });
  } catch (err) {
    throw new ApiError(
      "The prediction service isn't running or is unreachable.",
      0,
      String(err)
    );
  }

  let data = null;
  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    data = await res.json();
  } else {
    data = await res.text();
  }

  if (!res.ok) {
    const detail = typeof data === "object" && data?.detail ? data.detail : String(data || res.statusText);
    throw new ApiError(detail, res.status, data);
  }
  return data;
}

export const api = {
  health: () => request("/api/health"),
  listModels: () => request("/api/models"),
  extractReport: (modelKey, file) => {
    const form = new FormData();
    form.append("model_key", modelKey);
    form.append("file", file);
    return request("/api/extract", { method: "POST", body: form, isForm: true });
  },
  whatIf: (payload) => request("/api/whatif", { method: "POST", body: payload }),
  predict: (token, payload) => request("/api/predict", { method: "POST", token, body: payload }),
  listAssessments: (token, { disease = "", limit = 25, offset = 0 } = {}) => {
    const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
    if (disease) params.set("disease", disease);
    return request(`/api/assessments?${params.toString()}`, { token });
  },
  getAssessment: (token, id) => request(`/api/assessments/${id}`, { token }),
  attachFile: (token, id, file) => {
    const form = new FormData();
    form.append("file", file);
    return request(`/api/assessments/${id}/file`, {
      method: "POST",
      token,
      body: form,
      isForm: true,
    });
  },
  getFileUrl: (token, id) => request(`/api/assessments/${id}/file-url`, { token }),
  deleteAssessment: (token, id) => request(`/api/assessments/${id}`, { method: "DELETE", token }),
  submitFeedback: (token, id, payload) =>
    request(`/api/assessments/${id}/feedback`, { method: "POST", token, body: payload }),
  getTrends: (token, disease = "") => {
    const qs = disease ? `?disease=${encodeURIComponent(disease)}` : "";
    return request(`/api/trends${qs}`, { token });
  },
  getProfile: (token) => request("/api/me", { token }),
  updateProfile: (token, payload) => request("/api/me", { method: "PUT", token, body: payload }),
  getStorage: (token) => request("/api/me/storage", { token }),
  deleteKeptFile: (token, id) => request(`/api/me/files/${id}`, { method: "DELETE", token }),
  exportData: (token) => request("/api/me/export", { token }),
  eraseAccount: (token) => request("/api/me", { method: "DELETE", token }),
};
