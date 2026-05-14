import { AgentChat } from "@/components/AgentChat";

export default function Home() {
  return (
    <main className="app-shell">
      <header className="topbar">
        <div className="brand-lockup" aria-label="Vela Phase 1 MCP">
          <span className="brand-mark">V</span>
          <span>VELA PHASE 1 MCP</span>
        </div>
        <div className="topbar-divider" />
        <h1>AI Payment Agent</h1>
      </header>

      <AgentChat />
    </main>
  );
}
