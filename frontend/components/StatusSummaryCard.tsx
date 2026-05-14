import type { AgentChatResponse } from "@/lib/api";
import {
  formatKycResult,
  formatPaymentStatus,
  formatPolicyResult,
  statusTone,
} from "@/components/agentFormatters";

export function StatusSummaryCard({
  canAskAudit,
  onPrompt,
  response,
}: {
  canAskAudit: boolean;
  onPrompt: (message: string) => Promise<void>;
  response: AgentChatResponse;
}) {
  const items = [
    {
      label: formatKycResult(response.kyc_result),
      sublabel: response.kyc_result ? "Identity check" : "Identity pending",
      tone: statusTone(formatKycResult(response.kyc_result)),
    },
    {
      label: formatPolicyResult(response.policy_result),
      sublabel:
        response.policy_result?.toLowerCase() === "manual_review"
          ? "Review required"
          : "Policy decision",
      tone: statusTone(formatPolicyResult(response.policy_result)),
    },
    {
      label: formatPaymentStatus(response.mock_payment_status),
      sublabel: "Payment flow",
      tone: statusTone(formatPaymentStatus(response.mock_payment_status)),
    },
    {
      label: canAskAudit ? "Audit trail available" : "Audit trail pending",
      sublabel: canAskAudit ? "Decision record" : "Awaiting reference",
      tone: canAskAudit ? "neutral" : "warning",
    },
  ];

  return (
    <div className="embedded-card status-summary-card">
      <div className="status-summary-grid">
        {items.map((item) => (
          <div className="summary-item" key={item.label}>
            <span className={`summary-icon ${item.tone}`} aria-hidden="true" />
            <div>
              <strong>{item.label}</strong>
              <span>{item.sublabel}</span>
            </div>
          </div>
        ))}
      </div>

      {canAskAudit ? (
        <button
          className="audit-link-button"
          onClick={() => onPrompt("Why was this decision made?")}
          type="button"
        >
          View audit trail
        </button>
      ) : null}
    </div>
  );
}
