export function formatIntent(value: string): string {
  const labels: Record<string, string> = {
    start_payment: "Payment request",
    show_verification_link: "Verification link",
    check_kyc_status: "Status check",
    show_audit: "Audit review",
    unknown: "Needs clarification",
  };

  return labels[value] ?? formatTitle(value);
}

export function formatKycResult(value: string | null): string {
  if (!value) {
    return "Verification pending";
  }

  const labels: Record<string, string> = {
    review: "Verification pending",
    manual_review: "Verification pending",
    approved: "Verified",
    allowed: "Verified",
    passed: "Verified",
    rejected: "Rejected",
    blocked: "Rejected",
    failed: "Rejected",
  };

  return labels[value.toLowerCase()] ?? formatTitle(value);
}

export function formatPolicyResult(value: string | null): string {
  if (!value) {
    return "Review required";
  }

  const labels: Record<string, string> = {
    manual_review: "Review required",
    review: "Review required",
    allowed: "Policy allowed",
    approved: "Policy allowed",
    blocked: "Blocked",
    rejected: "Blocked",
    failed: "Blocked",
  };

  return labels[value.toLowerCase()] ?? formatTitle(value);
}

export function formatVendorStatus(value: string | null): string {
  if (!value) {
    return "Awaiting user";
  }

  const labels: Record<string, string> = {
    "not started": "Awaiting user",
    pending: "Awaiting user",
    started: "In progress",
    in_progress: "In progress",
    approved: "Approved",
    completed: "Completed",
    rejected: "Rejected",
    failed: "Failed",
  };

  return labels[value.toLowerCase()] ?? formatTitle(value);
}

export function formatPaymentStatus(value: string | null): string {
  if (!value) {
    return "Payment queued";
  }

  const labels: Record<string, string> = {
    blocked_until_kyc_approved: "Payment queued",
    blocked_kyc_failed: "Payment stopped",
    ready_to_mock_send: "Ready to proceed",
    mock_sent: "Ready to proceed",
    not_started: "Not started",
    needs_payment_details: "Needs payment details",
  };

  return labels[value.toLowerCase()] ?? formatTitle(value);
}

export function statusTone(value: string): string {
  const normalized = value.toLowerCase();

  if (
    normalized.includes("verified") ||
    normalized.includes("allowed") ||
    normalized.includes("ready") ||
    normalized.includes("cleared") ||
    normalized.includes("complete")
  ) {
    return "success";
  }

  if (
    normalized.includes("rejected") ||
    normalized.includes("blocked") ||
    normalized.includes("failed") ||
    normalized.includes("stopped")
  ) {
    return "danger";
  }

  if (
    normalized.includes("review") ||
    normalized.includes("pending") ||
    normalized.includes("queued") ||
    normalized.includes("awaiting") ||
    normalized.includes("paused")
  ) {
    return "warning";
  }

  return "neutral";
}

export function formatTime(date: Date): string {
  return new Intl.DateTimeFormat("en", {
    hour: "numeric",
    minute: "2-digit",
  }).format(date);
}

function formatTitle(value: string): string {
  return value
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}
