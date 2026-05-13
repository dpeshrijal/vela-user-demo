from uuid import uuid5, NAMESPACE_URL

from app.mcp.vela_mcp_client import VelaMcpClient
from app.schemas import AuditLogResponse, KycStartResponse, KycStatusResponse


class ComplianceAgent:
    """Deterministic customer compliance workflow wrapper."""

    def __init__(self, vela_client: VelaMcpClient) -> None:
        self._vela_client = vela_client

    async def start_kyc(
        self,
        user_id: str,
        jurisdiction: str,
        idempotency_key: str | None = None,
    ) -> KycStartResponse:
        payload = {
            "external_user_id": user_id,
            "jurisdiction": jurisdiction,
            "idempotency_key": idempotency_key or self._build_idempotency_key(user_id),
        }
        response = await self._vela_client.verify_identity(payload)

        return KycStartResponse(
            verification_url=self._get_string(response, "verification_url"),
            verification_id=self._get_string(response, "verification_id"),
            reasoning_log_id=self._get_string(response, "reasoning_log_id"),
            status=self._get_string(response, "status"),
            raw_response=response,
        )

    async def check_kyc_status(self, verification_id: str) -> KycStatusResponse:
        response = await self._vela_client.get_identity_result(verification_id)

        return KycStatusResponse(
            verification_id=verification_id,
            status=self._get_string(response, "status"),
            raw_response=response,
        )

    async def get_audit_log(self, reasoning_log_id: str) -> AuditLogResponse:
        response = await self._vela_client.get_reasoning_log(reasoning_log_id)

        return AuditLogResponse(
            reasoning_log_id=reasoning_log_id,
            raw_response=response,
        )

    def _get_string(self, payload: dict[str, object], key: str) -> str | None:
        value = payload.get(key)
        return value if isinstance(value, str) else None

    def _build_idempotency_key(self, user_id: str) -> str:
        stable_uuid = uuid5(NAMESPACE_URL, f"vela-user-demo:{user_id}")
        return f"kyc-demo-{stable_uuid}"
