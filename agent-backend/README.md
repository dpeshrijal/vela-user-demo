# Vela Customer Demo Agent Backend

Minimal FastAPI backend for the Vela customer-side demo app.

This backend represents the customer's deterministic payment/compliance agent
and calls the deployed Vela MCP server through the MCP Python SDK using
Streamable HTTP transport.

## Local setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Environment

The backend reads:

- `VELA_MCP_URL`
- `VELA_AGENT_TOKEN`
- `FRONTEND_ORIGIN`

## Smoke test

```bash
curl -X POST http://localhost:8000/kyc/start \
  -H "Content-Type: application/json" \
  -d '{"user_id":"customer_123","jurisdiction":"US"}'
```
