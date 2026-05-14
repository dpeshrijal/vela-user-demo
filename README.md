# Vela Customer Demo

Barebone customer-side demo app for the Vela Phase 1 MCP server.

This repository contains only the demo customer app:

- `frontend/`: Next.js AI payment agent chat UI
- `agent-backend/`: Python FastAPI backend representing the customer's payment agent

The backend represents the customer's payment/compliance agent. Its KYC routes
are deterministic, and its `/agent/chat` route uses Gemini only to classify user
intent and extract fields. The backend still calls Vela through MCP and relies
on hosted KYC, where document and liveness capture happen inside the returned
Didit verification URL.

## Frontend setup

```bash
cd frontend
npm install
npm run dev
```

## Backend setup

```bash
cd agent-backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Backend smoke test

```bash
curl -X POST http://localhost:8000/kyc/start \
  -H "Content-Type: application/json" \
  -d '{"user_id":"customer_123","jurisdiction":"US"}'
```

## AI agent chat test

```bash
curl -X POST http://localhost:8000/agent/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Send $100 to Alice","user_id":"customer_123","jurisdiction":"US"}'
```

The expected response includes a plain-English reply, `intent:
"start_payment"`, a Didit `verification_url`, Vela IDs, and
`mock_payment_status: "blocked_until_kyc_approved"`. The AI agent never calls
Didit directly and never executes a real payment.

## Frontend AI agent demo

The homepage is a single AI Payment Agent conversation surface. The chat calls
only the FastAPI backend at `NEXT_PUBLIC_AGENT_BACKEND_URL`.

1. Start the backend with `GOOGLE_API_KEY` configured.
2. Start the frontend with `npm run dev`.
3. Open `http://localhost:3000`.
4. Send `Send $100 to Ram`.
5. Use `Complete KYC` to open the hosted Didit verification.
6. Ask `Where is the link?` to recall the same hosted verification link.
7. Ask `What is my KYC status?`.
8. Ask `Why was this decision made?`.

The chat keeps the latest `verification_url`, `verification_id`,
`reasoning_log_id`, amount, recipient, and mock payment status locally and sends
the relevant context back to `/agent/chat` for follow-ups.

## Run the full demo

Start the backend:

```bash
cd agent-backend
source .venv/bin/activate
uvicorn app.main:app --reload
```

Start the frontend in another terminal:

```bash
cd frontend
npm run dev
```

Open `http://localhost:3000` and use the AI Payment Agent chat. The old manual
KYC tool demo is not shown on the homepage.

## Environment

Copy `.env.example` to `.env` when implementation begins and adjust values as
needed for local development.

Backend variables:

- `VELA_MCP_URL=https://vela-h2si.onrender.com/mcp`
- `VELA_AGENT_TOKEN=demo_agent_token`
- `FRONTEND_ORIGIN=http://localhost:3000`
- `GOOGLE_API_KEY=<Google AI Studio API key>`
- `GEMINI_MODEL=gemma-4-31b-it`

Frontend variable:

- `NEXT_PUBLIC_AGENT_BACKEND_URL=http://localhost:8000`

## AI agent boundary

Gemini is constrained to structured intent classification and field extraction.
Pydantic validates the model output, and deterministic Python code decides
whether to call `start_kyc`, `check_kyc_status`, or `get_audit_log`.

Vela MCP performs compliance orchestration. Didit performs hosted KYC through
the returned verification URL. Payment execution is mocked only.
