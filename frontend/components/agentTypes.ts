import type { AgentChatResponse } from "@/lib/api";

export type Role = "assistant" | "user";

export type ChatMessage = {
  id: string;
  role: Role;
  text: string;
  response?: AgentChatResponse;
  createdAt: Date;
};

export type AgentSession = {
  verificationUrl: string | null;
  verificationId: string | null;
  reasoningLogId: string | null;
  amount: number | null;
  currency: string | null;
  recipient: string | null;
  mockPaymentStatus: string | null;
};
