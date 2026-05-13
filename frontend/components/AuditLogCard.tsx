"use client";

import type { AuditLogResponse } from "@/lib/api";

type AuditLogCardProps = {
  auditLog: AuditLogResponse | null;
  error: string | null;
  isLoading: boolean;
  onViewAuditLog: () => Promise<void>;
  reasoningLogId: string | null;
};

export function AuditLogCard({
  auditLog,
  error,
  isLoading,
  onViewAuditLog,
  reasoningLogId,
}: AuditLogCardProps) {
  return (
    <section className="panel" aria-labelledby="audit-log-title">
      <h2 id="audit-log-title">Audit log</h2>
      {auditLog ? (
        <pre className="json-block">
          {JSON.stringify(auditLog.raw_response, null, 2)}
        </pre>
      ) : (
        <p>No reasoning log is available yet.</p>
      )}
      <div className="button-row">
        <button
          className="button secondary"
          disabled={!reasoningLogId || isLoading}
          onClick={onViewAuditLog}
          type="button"
        >
          {isLoading ? "Loading..." : "View Audit Log"}
        </button>
      </div>
      {reasoningLogId ? (
        <p className="muted-text">reasoning_log_id: {reasoningLogId}</p>
      ) : null}
      {error ? <p className="error-text">{error}</p> : null}
    </section>
  );
}
