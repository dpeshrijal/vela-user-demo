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

export type AgentIntent =
  | "start_payment"
  | "check_kyc_status"
  | "show_audit"
  | "show_verification_link"
  | "unknown";

export type AgentChatPayload = {
  message: string;
  user_id: string;
  jurisdiction: string;
  verification_url?: string;
  verification_id?: string;
  reasoning_log_id?: string;
  amount?: number;
  currency?: string;
  recipient?: string;
};

export type AgentChatResponse = {
  reply: string;
  intent: AgentIntent;
  requires_kyc: boolean;
  amount: number | null;
  currency: string | null;
  recipient: string | null;
  verification_url: string | null;
  verification_id: string | null;
  reasoning_log_id: string | null;
  kyc_result: string | null;
  policy_result: string | null;
  vendor_status: string | null;
  mock_payment_status: string | null;
  audit_summary: string | null;
  raw_tool_result: JsonObject;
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

export async function sendAgentMessage(
  payload: AgentChatPayload,
): Promise<AgentChatResponse> {
  return request<AgentChatResponse>("/agent/chat", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });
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
