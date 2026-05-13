export type JsonObject = Record<string, unknown>;

export type StartKycPayload = {
  user_id: string;
  jurisdiction: string;
  idempotency_key?: string;
};

export type KycStartResponse = {
  verification_url: string | null;
  verification_id: string | null;
  reasoning_log_id: string | null;
  status: string | null;
  raw_response: JsonObject;
};

export type KycStatusResponse = {
  verification_id: string;
  status: string | null;
  raw_response: JsonObject;
};

export type AuditLogResponse = {
  reasoning_log_id: string;
  raw_response: JsonObject;
};

const API_BASE_URL =
  process.env.NEXT_PUBLIC_AGENT_BACKEND_URL ?? "http://localhost:8000";

export async function startKyc(
  payload: StartKycPayload,
): Promise<KycStartResponse> {
  return request<KycStartResponse>("/kyc/start", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });
}

export async function getKycStatus(
  verificationId: string,
): Promise<KycStatusResponse> {
  return request<KycStatusResponse>(
    `/kyc/status/${encodeURIComponent(verificationId)}`,
  );
}

export async function getAuditLog(
  reasoningLogId: string,
): Promise<AuditLogResponse> {
  return request<AuditLogResponse>(
    `/audit/${encodeURIComponent(reasoningLogId)}`,
  );
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, init);
  const data = (await response.json().catch(() => null)) as unknown;

  if (!response.ok) {
    throw new Error(readErrorMessage(data) ?? `Request failed: ${response.status}`);
  }

  return data as T;
}

function readErrorMessage(data: unknown): string | null {
  if (!data || typeof data !== "object") {
    return null;
  }

  const detail = (data as { detail?: unknown }).detail;
  if (typeof detail === "string") {
    return detail;
  }

  return null;
}
