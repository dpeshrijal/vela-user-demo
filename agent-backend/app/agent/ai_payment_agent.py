import asyncio
import json
import logging
from typing import Any

from pydantic import ValidationError

from app.agent.compliance_agent import ComplianceAgent
from app.schemas import AgentChatRequest, AgentChatResponse, GeminiIntent

logger = logging.getLogger(__name__)


class MissingGoogleApiKeyError(RuntimeError):
    """Raised when the AI agent is called without Gemini credentials."""


class AIPaymentAgent:
    """Controlled AI payment/compliance agent.

    Gemini classifies intent and extracts fields. Deterministic Python code owns
    validation, tool choice, Vela MCP calls, and all user-facing results.
    """

    def __init__(
        self,
        compliance_agent: ComplianceAgent,
        google_api_key: str | None,
        gemini_model: str,
    ) -> None:
        self._compliance_agent = compliance_agent
        self._google_api_key = google_api_key
        self._gemini_model = gemini_model

    async def handle_chat(self, request: AgentChatRequest) -> AgentChatResponse:
        intent = self._pre_route_intent(request)
        if intent is None:
            if not self._google_api_key:
                intent = self._fallback_intent(request)
                if intent is None:
                    raise MissingGoogleApiKeyError(
                        "GOOGLE_API_KEY is not configured for the agent backend."
                    )
            else:
                intent = await self._classify_intent(request)
        if intent is None:
            intent = self._fallback_intent(request)
        if intent is None:
            return self._safe_rephrase_response(request)

        intent = self._apply_request_defaults(intent, request)
        logger.info("AI agent detected intent=%s", intent.intent)

        if intent.intent == "start_payment":
            return await self._handle_start_payment(intent)

        if intent.intent == "check_kyc_status":
            return await self._handle_check_kyc_status(intent)

        if intent.intent == "show_audit":
            return await self._handle_show_audit(intent)

        return AgentChatResponse(
            reply=(
                "I can help with a mock payment that goes through KYC first. "
                "Try something like: Send $100 to Alice."
            ),
            intent="unknown",
            requires_kyc=False,
            mock_payment_status="not_started",
        )

    async def _handle_start_payment(self, intent: GeminiIntent) -> AgentChatResponse:
        missing_fields = self._missing_fields(
            {
                "amount": intent.amount,
                "recipient": intent.recipient,
                "user_id": intent.user_id,
                "jurisdiction": intent.jurisdiction,
            }
        )
        if missing_fields:
            return AgentChatResponse(
                reply=(
                    "I can start a mock payment after KYC, but I need "
                    f"{self._format_missing_fields(missing_fields)} first."
                ),
                intent="start_payment",
                requires_kyc=True,
                mock_payment_status="needs_payment_details",
            )

        logger.info("AI agent calling Vela MCP tool via start_kyc")
        start_response = await self._compliance_agent.start_kyc(
            user_id=str(intent.user_id),
            jurisdiction=str(intent.jurisdiction),
        )
        raw_result = start_response.raw_response

        return AgentChatResponse(
            reply=(
                f"I can prepare a mock {intent.currency} "
                f"{intent.amount:.2f} payment to {intent.recipient}, but KYC "
                "must be completed before it can proceed. I created a hosted "
                "Didit verification session through Vela MCP. No real payment "
                "has been sent."
            ),
            intent="start_payment",
            requires_kyc=True,
            verification_url=start_response.verification_url,
            verification_id=start_response.verification_id,
            reasoning_log_id=start_response.reasoning_log_id,
            kyc_result=self._first_display_value(raw_result, ["result", "kyc_result"])
            or start_response.status,
            policy_result=self._first_display_value(raw_result, ["policy_result"]),
            vendor_status=self._first_display_value(raw_result, ["vendor_status"]),
            mock_payment_status="blocked_until_kyc_approved",
            raw_tool_result=raw_result,
        )

    async def _handle_check_kyc_status(
        self,
        intent: GeminiIntent,
    ) -> AgentChatResponse:
        if not intent.verification_id:
            return AgentChatResponse(
                reply="Please provide a verification_id so I can check KYC status.",
                intent="check_kyc_status",
                requires_kyc=True,
                mock_payment_status="blocked_until_kyc_approved",
            )

        logger.info("AI agent calling Vela MCP tool via check_kyc_status")
        status_response = await self._compliance_agent.check_kyc_status(
            verification_id=intent.verification_id
        )
        raw_result = status_response.raw_response
        kyc_result = (
            self._first_display_value(raw_result, ["result", "kyc_result"])
            or status_response.status
        )
        policy_result = self._first_display_value(raw_result, ["policy_result"])
        vendor_status = self._first_display_value(raw_result, ["vendor_status"])
        decision_text = " ".join(
            value
            for value in [kyc_result, policy_result, vendor_status]
            if value is not None
        )

        if self._is_blocked(decision_text):
            reply = "KYC failed or was blocked, so the mock payment cannot proceed."
            mock_payment_status = "blocked_kyc_failed"
        elif self._is_approved(decision_text):
            if intent.amount is not None and intent.recipient:
                reply = (
                    f"KYC is approved. This demo marks the mock "
                    f"{intent.currency} {intent.amount:.2f} payment to "
                    f"{intent.recipient} as sent. No real payment was executed."
                )
                mock_payment_status = "mock_sent"
            else:
                reply = (
                    "KYC is approved and the demo payment is ready for a mock "
                    "send. No real payment has been executed."
                )
                mock_payment_status = "ready_to_mock_send"
        else:
            reply = (
                "KYC is still pending or in review, so the mock payment remains "
                "blocked until approval."
            )
            mock_payment_status = "blocked_until_kyc_approved"

        return AgentChatResponse(
            reply=reply,
            intent="check_kyc_status",
            requires_kyc=True,
            verification_id=status_response.verification_id,
            reasoning_log_id=self._first_display_value(raw_result, ["reasoning_log_id"]),
            kyc_result=kyc_result,
            policy_result=policy_result,
            vendor_status=vendor_status,
            mock_payment_status=mock_payment_status,
            raw_tool_result=raw_result,
        )

    async def _handle_show_audit(self, intent: GeminiIntent) -> AgentChatResponse:
        if not intent.reasoning_log_id:
            return AgentChatResponse(
                reply="Please provide a reasoning_log_id so I can retrieve the audit log.",
                intent="show_audit",
                requires_kyc=False,
                mock_payment_status="not_started",
            )

        logger.info("AI agent calling Vela MCP tool via get_audit_log")
        audit_response = await self._compliance_agent.get_audit_log(
            reasoning_log_id=intent.reasoning_log_id
        )
        audit_summary = self._summarize_audit(audit_response.raw_response)
        return AgentChatResponse(
            reply=audit_summary,
            intent="show_audit",
            requires_kyc=False,
            verification_id=self._first_display_value(
                audit_response.raw_response, ["verification_id"]
            ),
            reasoning_log_id=audit_response.reasoning_log_id,
            kyc_result=self._first_display_value(
                audit_response.raw_response, ["result", "kyc_result", "final_result"]
            ),
            policy_result=self._first_display_value(
                audit_response.raw_response, ["policy_result"]
            ),
            vendor_status=self._first_display_value(
                audit_response.raw_response, ["vendor_status", "status"]
            ),
            mock_payment_status="not_started",
            audit_summary=audit_summary,
            raw_tool_result=audit_response.raw_response,
        )

    async def _classify_intent(
        self,
        request: AgentChatRequest,
    ) -> GeminiIntent | None:
        prompt = self._build_intent_prompt(request)
        try:
            raw_response = await self._generate_gemini_text(prompt)
            parsed = self._parse_json_response(raw_response)
            return GeminiIntent.model_validate(parsed)
        except (json.JSONDecodeError, ValidationError, ValueError) as exc:
            logger.warning("Gemini intent parsing failed: %s", exc)
            return None
        except Exception as exc:
            logger.warning("Gemini intent classification failed: %s", exc)
            return None

    async def _generate_gemini_text(self, prompt: str) -> str:
        return await asyncio.to_thread(self._generate_gemini_text_sync, prompt)

    def _generate_gemini_text_sync(self, prompt: str) -> str:
        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise RuntimeError(
                "The google-genai package is not installed in the backend environment."
            ) from exc

        client = genai.Client(api_key=self._google_api_key)
        response = client.models.generate_content(
            model=self._gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0,
                response_mime_type="application/json",
            ),
        )
        text = getattr(response, "text", None)
        if not text:
            raise ValueError("Gemini returned an empty response.")
        return text

    def _build_intent_prompt(self, request: AgentChatRequest) -> str:
        context = {
            "message": request.message,
            "request_defaults": {
                "user_id": request.user_id,
                "jurisdiction": request.jurisdiction,
                "verification_id": request.verification_id,
                "reasoning_log_id": request.reasoning_log_id,
                "amount": request.amount,
                "recipient": request.recipient,
            },
        }
        return (
            "You are only an intent classifier and field extractor for a demo "
            "customer payment/compliance agent.\n"
            "Return JSON only. Do not answer the user directly. Do not call "
            "tools. Do not invent KYC results. Do not claim payment was sent. "
            "Classify unsupported messages as unknown.\n"
            "Supported intents: start_payment, check_kyc_status, show_audit, "
            "unknown.\n"
            "Return exactly these JSON fields: intent, amount, currency, "
            "recipient, user_id, jurisdiction, verification_id, "
            "reasoning_log_id, confidence.\n"
            "Use null for missing optional values. Default currency to USD. "
            "Confidence must be between 0 and 1.\n"
            f"Input context:\n{json.dumps(context, separators=(',', ':'))}"
        )

    def _pre_route_intent(self, request: AgentChatRequest) -> GeminiIntent | None:
        normalized_message = self._normalize_message(request.message)

        if request.verification_id and self._is_status_like(normalized_message):
            logger.info("AI agent pre-routed intent=check_kyc_status")
            return GeminiIntent(
                intent="check_kyc_status",
                amount=request.amount,
                recipient=request.recipient,
                user_id=request.user_id,
                jurisdiction=request.jurisdiction,
                verification_id=request.verification_id,
                reasoning_log_id=request.reasoning_log_id,
                confidence=1,
            )

        if request.reasoning_log_id and self._is_audit_like(normalized_message):
            logger.info("AI agent pre-routed intent=show_audit")
            return GeminiIntent(
                intent="show_audit",
                amount=request.amount,
                recipient=request.recipient,
                user_id=request.user_id,
                jurisdiction=request.jurisdiction,
                verification_id=request.verification_id,
                reasoning_log_id=request.reasoning_log_id,
                confidence=1,
            )

        return None

    def _fallback_intent(self, request: AgentChatRequest) -> GeminiIntent | None:
        if request.verification_id:
            logger.info("AI agent used fallback intent=check_kyc_status")
            return GeminiIntent(
                intent="check_kyc_status",
                amount=request.amount,
                recipient=request.recipient,
                user_id=request.user_id,
                jurisdiction=request.jurisdiction,
                verification_id=request.verification_id,
                reasoning_log_id=request.reasoning_log_id,
                confidence=0,
            )

        if request.reasoning_log_id:
            logger.info("AI agent used fallback intent=show_audit")
            return GeminiIntent(
                intent="show_audit",
                amount=request.amount,
                recipient=request.recipient,
                user_id=request.user_id,
                jurisdiction=request.jurisdiction,
                verification_id=request.verification_id,
                reasoning_log_id=request.reasoning_log_id,
                confidence=0,
            )

        return None

    def _normalize_message(self, message: str) -> str:
        return " ".join(message.lower().strip().split())

    def _is_status_like(self, normalized_message: str) -> bool:
        status_phrases = [
            "kyc status",
            "verification status",
            "status",
            "check status",
            "is it done",
            "is it approved",
            "approved yet",
            "completed",
            "result",
            "passed",
            "failed",
            "did verification pass",
        ]
        return any(phrase in normalized_message for phrase in status_phrases)

    def _is_audit_like(self, normalized_message: str) -> bool:
        audit_phrases = [
            "audit",
            "log",
            "reasoning",
            "reason",
            "why",
            "decision",
            "explain",
        ]
        return any(phrase in normalized_message for phrase in audit_phrases)

    def _parse_json_response(self, raw_response: str) -> dict[str, Any]:
        text = raw_response.strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()

        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            raise ValueError("Gemini response must be a JSON object.")
        return parsed

    def _apply_request_defaults(
        self,
        intent: GeminiIntent,
        request: AgentChatRequest,
    ) -> GeminiIntent:
        return intent.model_copy(
            update={
                "user_id": intent.user_id or request.user_id,
                "jurisdiction": intent.jurisdiction or request.jurisdiction,
                "verification_id": intent.verification_id or request.verification_id,
                "reasoning_log_id": intent.reasoning_log_id
                or request.reasoning_log_id,
                "amount": intent.amount if intent.amount is not None else request.amount,
                "recipient": intent.recipient or request.recipient,
            }
        )

    def _safe_rephrase_response(self, request: AgentChatRequest) -> AgentChatResponse:
        if request.verification_id:
            reply = (
                "I could not safely understand that request. You can ask me to "
                "check KYC status for the current verification."
            )
        elif request.reasoning_log_id:
            reply = (
                "I could not safely understand that request. You can ask me to "
                "show the audit log for the current reasoning log."
            )
        else:
            reply = (
                "I could not safely understand that request. Please rephrase it "
                "as a payment or KYC instruction, such as: Send $100 to Alice."
            )

        return AgentChatResponse(
            reply=reply,
            intent="unknown",
            requires_kyc=False,
            mock_payment_status="not_started",
        )

    def _missing_fields(self, fields: dict[str, object | None]) -> list[str]:
        return [name for name, value in fields.items() if value is None or value == ""]

    def _format_missing_fields(self, fields: list[str]) -> str:
        if len(fields) == 1:
            return fields[0]
        return ", ".join(fields[:-1]) + f", and {fields[-1]}"

    def _first_display_value(
        self,
        payload: dict[str, Any],
        keys: list[str],
    ) -> str | None:
        for key in keys:
            value = self._find_value(payload, key)
            if value is None:
                continue
            if isinstance(value, str):
                return value
            if isinstance(value, (bool, int, float)):
                return str(value)
            return json.dumps(value, separators=(",", ":"))
        return None

    def _find_value(self, payload: dict[str, Any], key: str) -> Any:
        if key in payload:
            return payload[key]

        for value in payload.values():
            if isinstance(value, dict):
                found = self._find_value(value, key)
                if found is not None:
                    return found
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        found = self._find_value(item, key)
                        if found is not None:
                            return found

        return None

    def _is_approved(self, decision_text: str) -> bool:
        normalized = decision_text.lower()
        approved_markers = ["approved", "allowed", "pass", "passed", "completed"]
        return any(marker in normalized for marker in approved_markers)

    def _is_blocked(self, decision_text: str) -> bool:
        normalized = decision_text.lower()
        blocked_markers = ["rejected", "blocked", "failed", "denied", "declined"]
        return any(marker in normalized for marker in blocked_markers)

    def _summarize_audit(self, payload: dict[str, Any]) -> str:
        policy_result = self._first_display_value(payload, ["policy_result"])
        kyc_result = self._first_display_value(
            payload, ["result", "kyc_result", "final_result"]
        )
        vendor_status = self._first_display_value(payload, ["vendor_status", "status"])
        verification_id = self._first_display_value(payload, ["verification_id"])
        reasoning = self._first_display_value(
            payload,
            ["reasoning", "reason", "summary", "decision_reason"],
        )

        parts = ["Vela returned the audit log for this KYC decision."]
        if verification_id:
            parts.append(f"Verification ID: {verification_id}.")
        if kyc_result:
            parts.append(f"KYC result: {kyc_result}.")
        if policy_result:
            parts.append(f"Policy result: {policy_result}.")
        if vendor_status:
            parts.append(f"Vendor status: {vendor_status}.")
        if reasoning:
            parts.append(f"Reasoning: {reasoning}.")
        return " ".join(parts)
