# Vela Customer Demo Agent Backend

Minimal FastAPI backend for the Vela customer-side demo app.

This backend represents the customer's payment/compliance agent. The
deterministic KYC routes and the AI chat route both call the deployed Vela MCP
server through the MCP Python SDK using Streamable HTTP transport.

The AI agent uses Gemini only to classify intent and extract fields. Python code
validates the structured output, decides which compliance method to call, and
executes the Vela MCP tool through the existing backend MCP client. Payment
execution is mocked only.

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
- `GOOGLE_API_KEY`
- `GEMINI_MODEL` (defaults to `gemma-4-31b-it`)

## Smoke test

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

Expected behavior:

- Gemini returns structured intent JSON for `start_payment`.
- The backend validates the parsed intent with Pydantic.
- The backend calls Vela MCP through `ComplianceAgent.start_kyc`.
- Vela orchestrates compliance and returns a hosted Didit verification URL.
- The response includes `mock_payment_status:
  "blocked_until_kyc_approved"`.
- No real payment is executed.
