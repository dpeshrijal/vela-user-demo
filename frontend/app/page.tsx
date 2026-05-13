import { AuditLogCard } from "@/components/AuditLogCard";
import { KycDemoForm } from "@/components/KycDemoForm";
import { KycStatusCard } from "@/components/KycStatusCard";

export default function Home() {
  return (
    <main className="page-shell">
      <section className="intro">
        <p className="eyebrow">Vela Phase 1 MCP</p>
        <h1>Customer KYC demo</h1>
        <p>
          Placeholder customer app shell. Business logic will be wired to the
          FastAPI backend in the next step.
        </p>
      </section>

      <div className="demo-grid">
        <KycDemoForm />
        <KycStatusCard />
        <AuditLogCard />
      </div>
    </main>
  );
}
