"use client";

import { useState } from "react";
import type { AgentChatResponse } from "@/lib/api";
import {
  formatPaymentStatus,
  formatPolicyResult,
  formatVendorStatus,
} from "@/components/agentFormatters";

export function VerificationCard({
  compact = false,
  response,
}: {
  compact?: boolean;
  response: AgentChatResponse;
}) {
  const [copyLabel, setCopyLabel] = useState("Copy link");

  async function copyVerificationLink() {
    if (!response.verification_url) {
      return;
    }

    try {
      await navigator.clipboard.writeText(response.verification_url);
      setCopyLabel("Copied");
    } catch {
      setCopyLabel("Copy unavailable");
    }
  }

  return (
    <div className={`embedded-card verification-card ${compact ? "compact" : ""}`}>
      {!compact ? (
        <>
          <span className="card-overline">Verification required</span>
          <h3>Secure verification session ready</h3>
          <p>
            Complete identity verification to satisfy policy requirements and
            allow this payment to proceed.
          </p>
        </>
      ) : null}

      <div className="card-actions">
        <a
          className="primary-card-action"
          href={response.verification_url ?? "#"}
          rel="noreferrer"
          target="_blank"
        >
          Complete verification
        </a>
        <button
          className="text-card-action"
          onClick={copyVerificationLink}
          type="button"
        >
          {copyLabel}
        </button>
      </div>

      {!compact ? (
        <dl className="verification-meta">
          <MetaItem label="Payment" value={formatPaymentStatus(response.mock_payment_status)} />
          <MetaItem label="Policy" value={formatPolicyResult(response.policy_result)} />
          <MetaItem label="Vendor" value="Didit" />
          <MetaItem label="Status" value={formatVendorStatus(response.vendor_status)} />
        </dl>
      ) : null}
    </div>
  );
}

function MetaItem({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt>{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}
