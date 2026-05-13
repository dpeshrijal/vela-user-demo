from typing import Any

from pydantic import BaseModel, Field


class StartKycRequest(BaseModel):
    user_id: str
    jurisdiction: str
    idempotency_key: str | None = None


class KycStartResponse(BaseModel):
    verification_url: str | None = None
    verification_id: str | None = None
    reasoning_log_id: str | None = None
    status: str | None = None
    raw_response: dict[str, Any] = Field(default_factory=dict)


class KycStatusResponse(BaseModel):
    verification_id: str
    status: str | None = None
    raw_response: dict[str, Any] = Field(default_factory=dict)


class AuditLogResponse(BaseModel):
    reasoning_log_id: str
    raw_response: dict[str, Any] = Field(default_factory=dict)
