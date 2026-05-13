"use client";

import type { KycStartResponse, KycStatusResponse } from "@/lib/api";

type KycStatusCardProps = {
  error: string | null;
  isLoading: boolean;
  onCheckLatest: () => Promise<void>;
  startResponse: KycStartResponse | null;
  statusResponse: KycStatusResponse | null;
};

export function KycStatusCard({
  error,
  isLoading,
  onCheckLatest,
  startResponse,
  statusResponse,
}: KycStatusCardProps) {
  const source = statusResponse?.raw_response ?? startResponse?.raw_response ?? {};
  const verificationId =
    statusResponse?.verification_id ??
    startResponse?.verification_id ??
    readString(source, "verification_id");
  const reasoningLogId =
    startResponse?.reasoning_log_id ?? readString(source, "reasoning_log_id");
  const verificationUrl =
    startResponse?.verification_url ?? readString(source, "verification_url");
  const status =
    statusResponse?.status ?? startResponse?.status ?? readString(source, "status");
  const result = readDisplayValue(source, "result") ?? status;
  const policyResult = readDisplayValue(source, "policy_result");
  const vendorStatus = readDisplayValue(source, "vendor_status");

  return (
    <section className="panel" aria-labelledby="kyc-status-title">
      <div className="panel-heading">
        <p className="panel-kicker">Didit + Policy Decision</p>
        <h2 id="kyc-status-title">KYC Session</h2>
      </div>

      <div className="badge-row">
        <StatusBadge label="Result" value={result ?? "pending"} />
        <StatusBadge label="Policy" value={policyResult ?? "pending"} />
      </div>

      <dl className="result-list">
        <ResultRow label="Vendor status" value={vendorStatus} />
        <ResultRow label="Verification ID" value={verificationId} />
        <ResultRow label="Reasoning log ID" value={reasoningLogId} />
      </dl>

      <div className="url-box">
        <span>Verification URL</span>
        <p>{verificationUrl || "Start KYC to generate a hosted Didit link."}</p>
      </div>

      <div className="button-row">
        {verificationUrl ? (
          <a
            className="button"
            href={verificationUrl}
            rel="noreferrer"
            target="_blank"
          >
            Open Didit Verification
          </a>
        ) : null}
        <button
          className="button secondary"
          disabled={!verificationId || isLoading}
          onClick={onCheckLatest}
          type="button"
        >
          {isLoading ? "Checking..." : "Check Latest Result"}
        </button>
      </div>
      {error ? <p className="error-text">{error}</p> : null}
    </section>
  );
}

function StatusBadge({
  label,
  value,
}: {
  label: string;
  value: string | null | undefined;
}) {
  const displayValue = value || "pending";

  return (
    <div className={`status-badge ${getStatusTone(displayValue)}`}>
      <span>{label}</span>
      <strong>{displayValue}</strong>
    </div>
  );
}

function ResultRow({
  label,
  value,
}: {
  label: string;
  value: string | null | undefined;
}) {
  return (
    <>
      <dt>{label}</dt>
      <dd>{value || "Not available yet"}</dd>
    </>
  );
}

function readString(source: Record<string, unknown>, key: string): string | null {
  const value = source[key];
  return typeof value === "string" ? value : null;
}

function readDisplayValue(
  source: Record<string, unknown>,
  key: string,
): string | null {
  const value = source[key];

  if (value === null || value === undefined) {
    return null;
  }

  if (typeof value === "string") {
    return value;
  }

  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }

  return JSON.stringify(value);
}

function getStatusTone(value: string): string {
  const normalized = value.toLowerCase();

  if (
    normalized.includes("approved") ||
    normalized.includes("allowed") ||
    normalized.includes("pass")
  ) {
    return "status-good";
  }

  if (
    normalized.includes("rejected") ||
    normalized.includes("blocked") ||
    normalized.includes("fail") ||
    normalized.includes("denied")
  ) {
    return "status-bad";
  }

  if (
    normalized.includes("review") ||
    normalized.includes("pending") ||
    normalized.includes("manual")
  ) {
    return "status-watch";
  }

  return "status-neutral";
}
