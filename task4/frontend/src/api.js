import axios from "axios";

const raw = import.meta.env.VITE_API_URL || "http://localhost:8000";

export const api = axios.create({
  baseURL: raw.replace(/\/$/, ""),
});

export function setAuthToken(token) {
  if (token) {
    api.defaults.headers.common.Authorization = `Bearer ${token}`;
    localStorage.setItem("fd_token", token);
  } else {
    delete api.defaults.headers.common.Authorization;
    localStorage.removeItem("fd_token");
  }
}

export function loadStoredToken() {
  const t = localStorage.getItem("fd_token");
  if (t) api.defaults.headers.common.Authorization = `Bearer ${t}`;
  return t;
}

export function wsStreamUrl(token) {
  const baseWs = raw.startsWith("https")
    ? raw.replace(/^https/, "wss")
    : raw.replace(/^http/, "ws");
  const u = new URL("/ws/stream", baseWs.endsWith("/") ? baseWs : `${baseWs}/`);
  u.searchParams.set("token", token);
  return u.toString();
}
