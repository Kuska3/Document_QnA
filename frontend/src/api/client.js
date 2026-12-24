const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

function createSessionId() {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return `sess-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

// Ephemeral in-memory session ID: refreshing or closing the tab starts clean.
let currentSessionId = createSessionId();

export function getSessionId() {
  return currentSessionId;
}

export function resetSessionId() {
  currentSessionId = createSessionId();
  return currentSessionId;
}

async function request(path, options = {}) {
  const headers = {
    "X-Session-Id": currentSessionId,
    ...(options.headers || {}),
  };

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 204) {
    return null;
  }

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || `Request failed (${response.status})`);
  }
  return data;
}

export async function uploadDocument(file) {
  const formData = new FormData();
  formData.append("file", file);
  return request("/documents/upload", {
    method: "POST",
    body: formData,
  });
}

export async function listDocuments() {
  const data = await request("/documents");
  return data.documents || [];
}

export async function deleteDocument(documentId) {
  return request(`/documents/${documentId}`, {
    method: "DELETE",
  });
}

export async function askQuestion(question, documentIds = null) {
  return request("/chat/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      question,
      document_ids: documentIds && documentIds.length > 0 ? documentIds : null,
    }),
  });
}

export async function clearSession() {
  await request("/session", { method: "DELETE" });
  return resetSessionId();
}
