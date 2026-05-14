from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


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


AgentIntent = Literal[
    "start_payment",
    "check_kyc_status",
    "show_audit",
    "show_verification_link",
    "unknown",
]


class GeminiIntent(BaseModel):
    intent: AgentIntent
    amount: float | None = None
    currency: str = "USD"
    recipient: str | None = None
    user_id: str | None = None
    jurisdiction: str | None = None
    verification_id: str | None = None
    reasoning_log_id: str | None = None
    confidence: float = Field(ge=0, le=1)

    @field_validator("amount")
    @classmethod
    def amount_must_be_positive(cls, value: float | None) -> float | None:
        if value is not None and value <= 0:
            raise ValueError("amount must be positive")
        return value

    @field_validator("currency", mode="before")
    @classmethod
    def default_currency(cls, value: object) -> str:
        if value is None or value == "":
            return "USD"
        if not isinstance(value, str):
            raise ValueError("currency must be a string")
        return value.upper()


class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1)
    user_id: str = Field(min_length=1)
    jurisdiction: str = Field(min_length=1)
    verification_url: str | None = None
    verification_id: str | None = None
    reasoning_log_id: str | None = None
    amount: float | None = None
    currency: str | None = None
    recipient: str | None = None

    @field_validator("amount")
    @classmethod
    def request_amount_must_be_positive(cls, value: float | None) -> float | None:
        if value is not None and value <= 0:
            raise ValueError("amount must be positive")
        return value


class AgentChatResponse(BaseModel):
    reply: str
    intent: AgentIntent
    requires_kyc: bool
    amount: float | None = None
    currency: str | None = None
    recipient: str | None = None
    verification_url: str | None = None
    verification_id: str | None = None
    reasoning_log_id: str | None = None
    kyc_result: str | None = None
    policy_result: str | None = None
    vendor_status: str | None = None
    mock_payment_status: str | None = None
    audit_summary: str | None = None
    raw_tool_result: dict[str, Any] = Field(default_factory=dict)
