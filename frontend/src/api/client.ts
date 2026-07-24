import axios from "axios";

// No default Content-Type here on purpose: axios sets "application/json" automatically
// for plain object payloads, and sets its own multipart boundary automatically for
// FormData (document uploads) — a hardcoded default would break the latter.
export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000",
});
