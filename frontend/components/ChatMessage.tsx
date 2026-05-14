import type { AgentChatResponse } from "@/lib/api";
import { AuditDecisionCard } from "@/components/AuditDecisionCard";
import { formatTime } from "@/components/agentFormatters";
import type { ChatMessage as ChatMessageType } from "@/components/agentTypes";
import { StatusSummaryCard } from "@/components/StatusSummaryCard";
import { VerificationCard } from "@/components/VerificationCard";

export function ChatMessage({
  canAskAudit,
  message,
  onPrompt,
}: {
  canAskAudit: boolean;
  message: ChatMessageType;
  onPrompt: (message: string) => Promise<void>;
}) {
  return (
    <article className={`message-row ${message.role}`}>
      {message.role === "assistant" ? <AssistantAvatar /> : null}
      <div className={`message-bubble ${message.role}`}>
        <p>{message.text}</p>
        <time>{formatTime(message.createdAt)}</time>

        {message.response ? (
          <AssistantCards
            canAskAudit={canAskAudit}
            onPrompt={onPrompt}
            response={message.response}
          />
        ) : null}
      </div>
    </article>
  );
}

export function ThinkingMessage() {
  return (
    <article className="message-row assistant">
      <AssistantAvatar />
      <div className="message-bubble assistant thinking">
        <span className="typing-dot" />
        <span className="typing-dot" />
        <span className="typing-dot" />
      </div>
    </article>
  );
}

function AssistantCards({
  canAskAudit,
  onPrompt,
  response,
}: {
  canAskAudit: boolean;
  onPrompt: (message: string) => Promise<void>;
  response: AgentChatResponse;
}) {
  return (
    <div className="assistant-card-stack">
      {response.verification_url ? (
        <VerificationCard
          compact={response.intent === "show_verification_link"}
          response={response}
        />
      ) : null}

      {shouldShowStatusCard(response) ? (
        <StatusSummaryCard
          canAskAudit={canAskAudit}
          onPrompt={onPrompt}
          response={response}
        />
      ) : null}

      {response.audit_summary ? (
        <>
          <p className="audit-summary">{response.audit_summary}</p>
          <AuditDecisionCard response={response} />
        </>
      ) : null}
    </div>
  );
}

function AssistantAvatar() {
  return (
    <span className="assistant-avatar" aria-hidden="true">
      V
    </span>
  );
}

function shouldShowStatusCard(response: AgentChatResponse): boolean {
  if (
    response.intent === "start_payment" ||
    response.intent === "show_verification_link"
  ) {
    return false;
  }

  return Boolean(
    response.kyc_result ||
      response.policy_result ||
      response.vendor_status ||
      response.mock_payment_status,
  );
}
