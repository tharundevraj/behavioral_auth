import axios from "axios";

const API = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "/api",
  headers: { "Content-Type": "application/json" },
});

API.interceptors.request.use((cfg) => {
  const token = localStorage.getItem("token");
  if (token) cfg.headers.Authorization = `Bearer ${token}`;
  return cfg;
});

API.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.clear();
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

export const authAPI = {
  register: (data) => API.post("/register", data),
  login:    (data) => API.post("/login", data),
  logout:   (sessionId) => API.post("/logout", { session_id: sessionId }),
};

export const behaviorAPI = {
  behavioralAuth: (features) => API.post("/behavioral-auth", { features }),
  continuousAuth: (sessionId, features) => API.post("/continuous-auth", { session_id: sessionId, features }),
  riskScore:      () => API.get("/risk-score"),
  dashboard:      () => API.get("/dashboard"),
  logs:           (limit = 50) => API.get(`/logs?limit=${limit}`),
};

export default API;