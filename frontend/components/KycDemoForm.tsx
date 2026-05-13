export function KycDemoForm() {
  return (
    <section className="panel" aria-labelledby="kyc-demo-form-title">
      <h2 id="kyc-demo-form-title">Start KYC</h2>
      <form className="form-stack">
        <div className="field">
          <label htmlFor="user-id">User ID</label>
          <input id="user-id" name="userId" placeholder="customer_123" />
        </div>
        <div className="field">
          <label htmlFor="jurisdiction">Jurisdiction</label>
          <input id="jurisdiction" name="jurisdiction" placeholder="US" />
        </div>
        <div className="field">
          <label htmlFor="document-type">Document type</label>
          <input id="document-type" name="documentType" placeholder="passport" />
        </div>
        <div className="button-row">
          <button className="button" disabled type="button">
            Start KYC
          </button>
          <button className="button secondary" disabled type="button">
            Open verification URL
          </button>
        </div>
      </form>
    </section>
  );
}
