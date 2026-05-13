from fastapi import APIRouter, Depends, HTTPException

from app.agent.compliance_agent import ComplianceAgent
from app.config import get_settings
from app.mcp.vela_mcp_client import VelaMcpClient
from app.schemas import (
    AuditLogResponse,
    KycStartResponse,
    KycStatusResponse,
    StartKycRequest,
)

router = APIRouter()


def get_compliance_agent() -> ComplianceAgent:
    settings = get_settings()
    vela_client = VelaMcpClient(
        mcp_url=settings.vela_mcp_url,
        agent_token=settings.vela_agent_token,
    )
    return ComplianceAgent(vela_client=vela_client)


@router.post("/kyc/start", response_model=KycStartResponse)
async def start_kyc(
    request: StartKycRequest,
    compliance_agent: ComplianceAgent = Depends(get_compliance_agent),
) -> KycStartResponse:
    try:
        return await compliance_agent.start_kyc(
            user_id=request.user_id,
            jurisdiction=request.jurisdiction,
            idempotency_key=request.idempotency_key,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/kyc/status/{verification_id}", response_model=KycStatusResponse)
async def get_kyc_status(
    verification_id: str,
    compliance_agent: ComplianceAgent = Depends(get_compliance_agent),
) -> KycStatusResponse:
    try:
        return await compliance_agent.check_kyc_status(verification_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/audit/{reasoning_log_id}", response_model=AuditLogResponse)
async def get_audit_log(
    reasoning_log_id: str,
    compliance_agent: ComplianceAgent = Depends(get_compliance_agent),
) -> AuditLogResponse:
    try:
        return await compliance_agent.get_audit_log(reasoning_log_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
