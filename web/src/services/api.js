const API_BASE = import.meta.env.VITE_API_BASE || "/api";

export async function chat({
  question,
  variant = "L",
  limit = 5,
  summarize = false,
  mode = "mono",
  work = null,
  works = null,
}) {
  const res = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, variant, limit, summarize, mode, work, works }),
  });
  if (!res.ok) {
    throw new Error(`Erro ${res.status}: ${await res.text()}`);
  }
  return res.json();
}

export async function listVariants() {
  const res = await fetch(`${API_BASE}/variants`);
  if (!res.ok) {
    throw new Error(`Erro ${res.status}`);
  }
  return res.json();
}

export async function listWorks() {
  const res = await fetch(`${API_BASE}/works`);
  if (!res.ok) {
    throw new Error(`Erro ${res.status}`);
  }
  return res.json();
}

export async function health() {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) {
    throw new Error(`Erro ${res.status}`);
  }
  return res.json();
}
