const configuredBase = import.meta.env.VITE_API_URL?.trim();
const base = (configuredBase || (import.meta.env.DEV ? "http://127.0.0.1:5000" : "")).replace(/\/$/, "");

function getBaseUrl() {
  if (!base) throw new Error("VITE_API_URL is not configured for this deployment.");
  if (import.meta.env.PROD && window.location.protocol === "https:" && base.startsWith("http://")) {
    throw new Error("The production API URL must use HTTPS.");
  }
  return base;
}

export async function api(path, options = {}) {
  let response;
  try {
    response = await fetch(`${getBaseUrl()}${path}`, {
      ...options,
      headers: {
        Accept: "application/json",
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...options.headers,
      },
    });
  } catch {
    throw new Error("Cannot reach the CampusConnect API. Check the Render service URL and CORS settings.");
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.error || `Request failed (${response.status})`);
  return body;
}
