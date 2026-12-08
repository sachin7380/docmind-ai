export const API_URL = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, options);
  } catch {
    throw new Error("Can't reach the server. It may still be waking up. Try again in a moment.");
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    const message = Array.isArray(detail)
      ? detail.map((d) => d.msg).join(", ")
      : detail || `Request failed (${response.status})`;
    throw new Error(message);
  }
  return data;
}

const json = (body) => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const checkHealth = () => request("/health");
export const listDocuments = () => request("/documents/");
export const ask = (question, topK = 4) => request("/ask/", json({ question, top_k: topK }));
export const search = (query, topK = 5) => request("/search/", json({ query, top_k: topK }));

export function uploadDocument(file) {
  const form = new FormData();
  form.append("file", file);
  return request("/documents/upload", { method: "POST", body: form });
}
