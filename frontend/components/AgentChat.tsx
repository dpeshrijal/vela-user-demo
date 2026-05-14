"use client";

import { useMemo, useState } from "react";
import { ChatMessage, ThinkingMessage } from "@/components/ChatMessage";
import { Composer } from "@/components/Composer";
import type { AgentSession, ChatMessage as ChatMessageType, Role } from "@/components/agentTypes";
import {
  sendAgentMessage,
  type AgentChatPayload,
  type AgentChatResponse,
} from "@/lib/api";

const DEFAULT_USER_ID = "customer_123";
const DEFAULT_JURISDICTION = "US";

const INITIAL_SESSION: AgentSession = {
  verificationUrl: null,
  verificationId: null,
  reasoningLogId: null,
  amount: null,
  currency: "USD",
  recipient: null,
  mockPaymentStatus: null,
};

export function AgentChat() {
  const [messages, setMessages] = useState<ChatMessageType[]>([
    buildMessage(
      "assistant",
      "hi, I am momo, your payment agent.",
    ),
  ]);
  const [session, setSession] = useState<AgentSession>(INITIAL_SESSION);
  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canAskAudit = Boolean(session.reasoningLogId);
  const placeholder = useMemo(
    () => "Ask the agent to send a payment or check verification status...",
    [],
  );

  async function submitMessage(message: string) {
    const trimmedMessage = message.trim();
    if (!trimmedMessage || isSending) {
      return;
    }

    setMessages((currentMessages) => [
      ...currentMessages,
      buildMessage("user", trimmedMessage),
    ]);
    setInput("");
    setError(null);
    setIsSending(true);

    try {
      const response = await sendAgentMessage(buildPayload(trimmedMessage, session));
      setMessages((currentMessages) => [
        ...currentMessages,
        buildMessage("assistant", response.reply, response),
      ]);
      setSession((currentSession) => mergeSession(currentSession, response));
    } catch (requestError) {
      setError(readError(requestError));
    } finally {
      setIsSending(false);
    }
  }

  return (
    <section className="chat-shell" aria-label="AI payment agent conversation">
      <div className="conversation">
        {messages.map((message) => (
          <ChatMessage
            canAskAudit={canAskAudit}
            key={message.id}
            message={message}
            onPrompt={submitMessage}
          />
        ))}
        {isSending ? <ThinkingMessage /> : null}
      </div>

      <Composer
        error={error}
        input={input}
        isSending={isSending}
        onInputChange={setInput}
        onPrompt={submitMessage}
        onSubmit={() => submitMessage(input)}
        placeholder={placeholder}
      />
    </section>
  );
}

function buildPayload(message: string, session: AgentSession): AgentChatPayload {
  const payload: AgentChatPayload = {
    message,
    user_id: DEFAULT_USER_ID,
    jurisdiction: DEFAULT_JURISDICTION,
  };

  if (session.verificationUrl) {
    payload.verification_url = session.verificationUrl;
  }

  if (session.verificationId) {
    payload.verification_id = session.verificationId;
  }

  if (session.reasoningLogId) {
    payload.reasoning_log_id = session.reasoningLogId;
  }

  if (session.amount !== null) {
    payload.amount = session.amount;
  }

  if (session.currency) {
    payload.currency = session.currency;
  }

  if (session.recipient) {
    payload.recipient = session.recipient;
  }

  return payload;
}

function buildMessage(
  role: Role,
  text: string,
  response?: AgentChatResponse,
): ChatMessageType {
  return {
    id: crypto.randomUUID(),
    role,
    text,
    response,
    createdAt: new Date(),
  };
}

function mergeSession(
  currentSession: AgentSession,
  response: AgentChatResponse,
): AgentSession {
  return {
    verificationUrl: response.verification_url ?? currentSession.verificationUrl,
    verificationId: response.verification_id ?? currentSession.verificationId,
    reasoningLogId: response.reasoning_log_id ?? currentSession.reasoningLogId,
    amount: response.amount ?? currentSession.amount,
    currency: response.currency ?? currentSession.currency,
    recipient: response.recipient ?? currentSession.recipient,
    mockPaymentStatus:
      response.mock_payment_status ?? currentSession.mockPaymentStatus,
  };
}

function readError(error: unknown): string {
  return error instanceof Error ? error.message : "Request failed";
}
