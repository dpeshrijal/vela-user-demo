import type { AgentChatResponse } from "@/lib/api";
import {
  formatKycResult,
  formatPaymentStatus,
  formatPolicyResult,
  formatVendorStatus,
} from "@/components/agentFormatters";

export function AuditDecisionCard({
  response,
}: {
  response: AgentChatResponse;
}) {
  return (
    <div className="embedded-card audit-decision-card">
      <details>
        <summary>View decision details</summary>
        <dl className="decision-details">
          <Detail label="Verification" value={formatKycResult(response.kyc_result)} />
          <Detail label="Policy" value={formatPolicyResult(response.policy_result)} />
          <Detail label="Vendor" value="Didit" />
          <Detail label="Vendor status" value={formatVendorStatus(response.vendor_status)} />
          <Detail label="Payment" value={formatPaymentStatus(response.mock_payment_status)} />
        </dl>
      </details>
    </div>
  );
}

function Detail({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt>{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}
