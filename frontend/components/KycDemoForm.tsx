"use client";

import { FormEvent, useState } from "react";
import type { StartKycPayload } from "@/lib/api";

type KycDemoFormProps = {
  error: string | null;
  isLoading: boolean;
  onStart: (payload: StartKycPayload) => Promise<void>;
};

export function KycDemoForm({ error, isLoading, onStart }: KycDemoFormProps) {
  const [userId, setUserId] = useState("customer_123");
  const [jurisdiction, setJurisdiction] = useState("US");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await onStart({
      user_id: userId.trim(),
      jurisdiction: jurisdiction.trim(),
    });
  }

  return (
    <section className="panel" aria-labelledby="kyc-demo-form-title">
      <div className="panel-heading">
        <p className="panel-kicker">Customer Agent</p>
        <h2 id="kyc-demo-form-title">Start KYC</h2>
      </div>
      <form className="form-stack" onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="user-id">User ID</label>
          <input
            id="user-id"
            name="userId"
            onChange={(event) => setUserId(event.target.value)}
            placeholder="customer_123"
            required
            value={userId}
          />
        </div>
        <div className="field">
          <label htmlFor="jurisdiction">Jurisdiction</label>
          <input
            id="jurisdiction"
            name="jurisdiction"
            onChange={(event) => setJurisdiction(event.target.value)}
            placeholder="US"
            required
            value={jurisdiction}
          />
        </div>
        <div className="button-row">
          <button className="button" disabled={isLoading} type="submit">
            {isLoading ? "Starting session..." : "Start KYC Session"}
          </button>
        </div>
        <p className="helper-text">
          This calls the customer agent backend, which calls Vela&apos;s MCP
          tool: <code>vela_compliance_verify_identity</code>.
        </p>
        {error ? <p className="error-text">{error}</p> : null}
      </form>
    </section>
  );
}
