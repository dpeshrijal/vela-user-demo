"use client";

import { useState } from "react";
import { AuditLogCard } from "@/components/AuditLogCard";
import { KycDemoForm } from "@/components/KycDemoForm";
import { KycStatusCard } from "@/components/KycStatusCard";
import {
  getAuditLog,
  getKycStatus,
  startKyc,
  type AuditLogResponse,
  type KycStartResponse,
  type KycStatusResponse,
  type StartKycPayload,
} from "@/lib/api";

export default function Home() {
  const [startResponse, setStartResponse] = useState<KycStartResponse | null>(
    null,
  );
  const [statusResponse, setStatusResponse] = useState<KycStatusResponse | null>(
    null,
  );
  const [auditLog, setAuditLog] = useState<AuditLogResponse | null>(null);
  const [startError, setStartError] = useState<string | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);
  const [auditError, setAuditError] = useState<string | null>(null);
  const [isStarting, setIsStarting] = useState(false);
  const [isCheckingStatus, setIsCheckingStatus] = useState(false);
  const [isLoadingAudit, setIsLoadingAudit] = useState(false);

  const verificationId =
    statusResponse?.verification_id ?? startResponse?.verification_id ?? null;
  const reasoningLogId = startResponse?.reasoning_log_id ?? null;

  async function handleStartKyc(payload: StartKycPayload) {
    setIsStarting(true);
    setStartError(null);
    setStatusError(null);
    setAuditError(null);
    setStatusResponse(null);
    setAuditLog(null);

    try {
      const response = await startKyc(payload);
      setStartResponse(response);
    } catch (error) {
      setStartError(readError(error));
    } finally {
      setIsStarting(false);
    }
  }

  async function handleCheckLatestResult() {
    if (!verificationId) {
      return;
    }

    setIsCheckingStatus(true);
    setStatusError(null);

    try {
      const response = await getKycStatus(verificationId);
      setStatusResponse(response);
    } catch (error) {
      setStatusError(readError(error));
    } finally {
      setIsCheckingStatus(false);
    }
  }

  async function handleViewAuditLog() {
    if (!reasoningLogId) {
      return;
    }

    setIsLoadingAudit(true);
    setAuditError(null);

    try {
      const response = await getAuditLog(reasoningLogId);
      setAuditLog(response);
    } catch (error) {
      setAuditError(readError(error));
    } finally {
      setIsLoadingAudit(false);
    }
  }

  return (
    <main className="page-shell">
      <section className="hero-section">
        <p className="eyebrow">VELA PHASE 1 MCP</p>
        <h1>Agentic KYC Orchestration Demo</h1>
        <p>
          A customer-side payment agent starts KYC through Vela&apos;s MCP
          server, receives a hosted Didit verification URL, polls the latest
          result, and retrieves the audit trail.
        </p>
      </section>

      <section className="flow-strip" aria-label="KYC orchestration flow">
        {[
          "Customer UI",
          "Python Agent Backend",
          "Vela MCP Server",
          "Didit",
          "Policy + Audit",
        ].map((step, index, steps) => (
          <div className="flow-item" key={step}>
            <span>{step}</span>
            {index < steps.length - 1 ? (
              <span aria-hidden="true" className="flow-arrow">
                →
              </span>
            ) : null}
          </div>
        ))}
      </section>

      <div className="demo-grid">
        <KycDemoForm
          error={startError}
          isLoading={isStarting}
          onStart={handleStartKyc}
        />
        <KycStatusCard
          error={statusError}
          isLoading={isCheckingStatus}
          onCheckLatest={handleCheckLatestResult}
          startResponse={startResponse}
          statusResponse={statusResponse}
        />
        <AuditLogCard
          auditLog={auditLog}
          error={auditError}
          isLoading={isLoadingAudit}
          onViewAuditLog={handleViewAuditLog}
          reasoningLogId={reasoningLogId}
        />
      </div>

      <section className="behind-scenes" aria-labelledby="behind-scenes-title">
        <div>
          <p className="section-kicker">Behind the scenes</p>
          <h2 id="behind-scenes-title">What happens in the demo flow</h2>
        </div>
        <ol className="steps-list">
          <li>UI asks the customer agent to start KYC.</li>
          <li>Customer agent calls Vela MCP tool.</li>
          <li>Vela creates a Didit hosted session.</li>
          <li>End-user completes KYC on Didit.</li>
          <li>Customer agent checks latest result through Vela MCP.</li>
          <li>Vela returns normalized result, policy decision, and audit log.</li>
        </ol>
      </section>
    </main>
  );
}

function readError(error: unknown): string {
  return error instanceof Error ? error.message : "Request failed";
}
