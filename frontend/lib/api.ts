const API_BASE_URL =
  process.env.NEXT_PUBLIC_AGENT_API_URL ?? "http://localhost:8000";

export function getAgentApiBaseUrl(): string {
  return API_BASE_URL;
}
