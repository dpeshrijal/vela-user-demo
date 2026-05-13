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
  const rawResponse = auditLog?.raw_response ?? null;
  const timelineItems = rawResponse
    ? [
        {
          label: "tool_called",
          value: readAuditValue(rawResponse, ["tool_called", "tool_name", "tool"]),
        },
        {
          label: "agent_id",
          value: readAuditValue(rawResponse, ["agent_id", "agent"]),
        },
        {
          label: "vendor_used",
          value: readAuditValue(rawResponse, ["vendor_used", "vendor"]),
        },
        {
          label: "vendor_status",
          value: readAuditValue(rawResponse, ["vendor_status", "status"]),
        },
        {
          label: "normalized result",
          value: readAuditValue(rawResponse, ["normalized_result", "result"]),
        },
        {
          label: "policy result",
          value: readAuditValue(rawResponse, ["policy_result"]),
        },
        {
          label: "final result",
          value: readAuditValue(rawResponse, ["final_result", "decision"]),
        },
        {
          label: "reason",
          value: readAuditValue(rawResponse, ["reason", "reasoning", "summary"]),
        },
      ]
    : [];

  return (
    <section className="panel" aria-labelledby="audit-log-title">
      <div className="panel-heading">
        <p className="panel-kicker">Reasoning Evidence</p>
        <h2 id="audit-log-title">Audit Trail</h2>
      </div>
      {auditLog ? (
        <>
          <ol className="audit-timeline">
            {timelineItems.map((item) => (
              <li key={item.label}>
                <span>{item.label}</span>
                <strong>{item.value || "Not returned"}</strong>
              </li>
            ))}
          </ol>
          <details className="raw-details">
            <summary>Raw audit payload</summary>
            <pre className="json-block">{JSON.stringify(rawResponse, null, 2)}</pre>
          </details>
        </>
      ) : (
        <p className="empty-state">
          Start KYC first, then retrieve the reasoning trail returned by Vela.
        </p>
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

function readAuditValue(
  source: Record<string, unknown>,
  keys: string[],
): string | null {
  for (const key of keys) {
    const value = findValueByKey(source, key);
    if (value !== null) {
      return formatAuditValue(value);
    }
  }

  return null;
}

function findValueByKey(source: unknown, targetKey: string): unknown | null {
  if (!source || typeof source !== "object") {
    return null;
  }

  if (Array.isArray(source)) {
    for (const item of source) {
      const nestedValue = findValueByKey(item, targetKey);
      if (nestedValue !== null) {
        return nestedValue;
      }
    }

    return null;
  }

  const record = source as Record<string, unknown>;
  if (targetKey in record) {
    return record[targetKey];
  }

  for (const value of Object.values(record)) {
    const nestedValue = findValueByKey(value, targetKey);
    if (nestedValue !== null) {
      return nestedValue;
    }
  }

  return null;
}

function formatAuditValue(value: unknown): string {
  if (value === null || value === undefined) {
    return "Not returned";
  }

  if (typeof value === "string") {
    return value;
  }

  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }

  return JSON.stringify(value);
}
