export function KycStatusCard() {
  return (
    <section className="panel" aria-labelledby="kyc-status-title">
      <h2 id="kyc-status-title">Latest KYC result</h2>
      <p>No verification has been started yet.</p>
      <div className="button-row">
        <button className="button secondary" disabled type="button">
          Check Latest Result
        </button>
      </div>
    </section>
  );
}
