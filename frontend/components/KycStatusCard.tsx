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
      <h2 id="kyc-status-title">Latest KYC result</h2>
      <dl className="result-list">
        <ResultRow label="result" value={result} />
        <ResultRow label="policy_result" value={policyResult} />
        <ResultRow label="vendor_status" value={vendorStatus} />
        <ResultRow label="verification_id" value={verificationId} />
        <ResultRow label="reasoning_log_id" value={reasoningLogId} />
        <ResultRow label="verification_url" value={verificationUrl} />
      </dl>
      <div className="button-row">
        {verificationUrl ? (
          <a
            className="button secondary"
            href={verificationUrl}
            rel="noreferrer"
            target="_blank"
          >
            Open verification URL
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
