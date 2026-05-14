# Vela Customer Demo

Barebone customer-side demo app for the Vela Phase 1 MCP server.

This repository contains only the demo customer app skeleton:

- `frontend/`: Next.js UI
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

Open `http://localhost:3000`, submit `customer_123` and `US`, open the returned
verification URL, then use the result and audit buttons after completing hosted
KYC.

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
