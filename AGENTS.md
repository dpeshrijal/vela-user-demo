# AGENTS.md

## Project Goal

Build a barebone customer-side demo app for the Vela Phase 1 MCP server.

This app represents a payment company / off-ramp provider using Vela’s MCP server for KYC compliance orchestration.

The demo should show this flow:

Next.js UI  
→ Python FastAPI agent backend  
→ MCP client  
→ deployed Vela MCP server  
→ Didit KYC session creation / status retrieval  
→ response returned to UI.

This is a demo customer app, not the Vela MCP server itself.

## Current Vela MCP Server

The deployed Vela MCP server URL is:

    https://vela-h2si.onrender.com/mcp

The MCP server currently exposes:

- `vela_compliance_verify_identity`
- `vela_compliance_get_identity_result`
- `vela_audit_get_reasoning`

The MCP server uses Streamable HTTP transport.

## Scope

Build only:

- Next.js frontend
- Python FastAPI backend
- MCP client in Python
- Simple deterministic customer agent workflow
- UI to start KYC
- UI to show Didit verification URL
- UI to check latest KYC result
- UI to show reasoning/audit log

Do not build:

- New Vela MCP server
- New KYC vendor integration
- Didit API integration directly
- Database
- Authentication/login
- Production user management
- Payments
- Wallets
- Liquidity
- Payout routing
- Travel Rule
- Dashboard complexity
- LangGraph complexity unless explicitly requested
- Real autonomous multi-step agent reasoning unless explicitly requested

## Important Architecture Rule

The frontend must not call the Vela MCP server directly.

The flow must be:

    Next.js UI
    → Python FastAPI agent backend
    → Python MCP client
    → Vela MCP server

The Python backend represents the customer’s payment agent.

## Hard Rules

- Do not put everything in one file.
- Keep frontend and backend separated.
- Keep modules small and focused.
- Do not duplicate Vela MCP server logic.
- Do not call Didit directly from this app.
- All compliance actions must go through the deployed Vela MCP server.
- Do not hardcode secrets.
- Use environment variables for configurable URLs/tokens.
- Keep the first version deterministic and simple.
- Do not over-engineer.
- After every change, summarize files changed and why.

## Required Folder Structure

Create and follow this structure:

    frontend/
      app/
        page.tsx
        layout.tsx
        globals.css
      components/
        KycDemoForm.tsx
        KycStatusCard.tsx
        AuditLogCard.tsx
      lib/
        api.ts
      package.json
      next.config.ts
      tsconfig.json

    agent-backend/
      app/
        main.py
        config.py
        schemas.py
        api/
          routes.py
        agent/
          compliance_agent.py
        mcp/
          vela_mcp_client.py
      requirements.txt
      README.md

    README.md
    .gitignore
    .env.example

## Frontend Responsibilities

The frontend should provide one simple page with:

- User ID input
- Jurisdiction input
- Document type input
- Button: Start KYC
- Display returned verification URL
- Button: Open verification URL
- Button: Check Latest Result
- Display latest result
- Button: View Audit Log
- Display audit log

The UI should call only the Python FastAPI backend.

## Backend Responsibilities

The Python backend should expose:

- `POST /kyc/start`
- `GET /kyc/status/{verification_id}`
- `GET /audit/{reasoning_log_id}`

The backend should use an MCP client to call the deployed Vela MCP server.

## Environment Variables

Use these env vars:

    VELA_MCP_URL=https://vela-h2si.onrender.com/mcp
    VELA_AGENT_TOKEN=demo_agent_token
    FRONTEND_ORIGIN=http://localhost:3000

## Demo Flow

1. User enters basic KYC details in frontend.
2. Frontend calls Python backend `POST /kyc/start`.
3. Python backend calls Vela MCP tool `vela_compliance_verify_identity`.
4. Vela returns `verification_url`, `verification_id`, `reasoning_log_id`, and status.
5. Frontend displays the verification URL.
6. User opens Didit URL and completes KYC.
7. Frontend calls `GET /kyc/status/{verification_id}`.
8. Python backend calls Vela MCP tool `vela_compliance_get_identity_result`.
9. Frontend displays latest KYC result.
10. Frontend calls `GET /audit/{reasoning_log_id}`.
11. Python backend calls Vela MCP tool `vela_audit_get_reasoning`.
12. Frontend displays audit trail.

## Coding Style

- Use TypeScript for frontend.
- Use Python for backend.
- Use FastAPI for backend.
- Use official MCP Python SDK if possible.
- Prefer explicit types.
- Keep error messages clear.
- Keep UI simple and clean.
- Keep code easy for another engineer to extend.
- Do not add unnecessary abstractions.

## Product Boundary

This demo app is not the product.

The product is the deployed Vela MCP server.

This demo app only shows how a customer’s payment agent would interact with the Vela MCP server.