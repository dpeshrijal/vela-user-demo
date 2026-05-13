# Vela Customer Demo

Barebone customer-side demo app for the Vela Phase 1 MCP server.

This repository contains only the demo customer app skeleton:

- `frontend/`: Next.js UI
- `agent-backend/`: Python FastAPI backend representing the customer's payment agent

The backend represents the customer's deterministic payment/compliance agent.
It calls Vela through MCP and relies on hosted KYC, where document and liveness
capture happen inside the returned Didit verification URL.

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

## Environment

Copy `.env.example` to `.env` when implementation begins and adjust values as
needed for local development.
