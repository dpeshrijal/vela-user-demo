import asyncio
import json
import logging
import re
from typing import Any

from pydantic import ValidationError

from app.agent.compliance_agent import ComplianceAgent
from app.schemas import AgentChatRequest, AgentChatResponse, GeminiIntent

logger = logging.getLogger(__name__)


class ParsedPayment:
    def __init__(self, amount: float, currency: str, recipient: str) -> None:
        self.amount = amount
        self.currency = currency
        self.recipient = recipient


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
        logger.info(
            "AI agent detected intent=%s amount=%s recipient=%s",
            intent.intent,
            intent.amount,
            intent.recipient,
        )

        if intent.intent == "start_payment":
            return await self._handle_start_payment(intent)

        if intent.intent == "check_kyc_status":
            return await self._handle_check_kyc_status(intent)

        if intent.intent == "show_audit":
            return await self._handle_show_audit(intent)

        if intent.intent == "show_verification_link":
            return self._handle_show_verification_link(intent, request)

        return AgentChatResponse(
            reply=(
                "I can help start a payment flow that includes identity verification. "
                "Try something like: Send $100 to Ram."
            ),
            intent="unknown",
            requires_kyc=False,
            amount=request.amount,
            currency=request.currency,
            recipient=request.recipient,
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
                    "I can start the payment flow, but I need "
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
                f"I've queued the {intent.currency} {intent.amount:.2f} payment "
                f"to {self._format_recipient(intent.recipient)}. Identity "
                "verification is required before it can move forward, so I opened "
                "a secure verification session."
            ),
            intent="start_payment",
            requires_kyc=True,
            amount=intent.amount,
            currency=intent.currency,
            recipient=intent.recipient,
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
            reply="I need a verification reference before I can check the latest status.",
            intent="check_kyc_status",
            requires_kyc=True,
            amount=intent.amount,
            currency=intent.currency,
            recipient=intent.recipient,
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
            reply = (
                "Identity verification was not approved, so the payment cannot "
                "proceed under the current policy."
            )
            mock_payment_status = "blocked_kyc_failed"
        elif self._is_approved(decision_text):
            reply = (
                "Identity verification is approved. The payment is cleared by "
                "policy and ready to proceed."
            )
            mock_payment_status = "ready_to_mock_send"
        else:
            reply = (
                "Identity verification is still pending, so the payment remains "
                "paused until the compliance check is complete."
            )
            mock_payment_status = "blocked_until_kyc_approved"

        return AgentChatResponse(
            reply=reply,
            intent="check_kyc_status",
            requires_kyc=True,
            amount=intent.amount,
            currency=intent.currency,
            recipient=intent.recipient,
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
            reply="I need an audit trail reference before I can explain the decision.",
            intent="show_audit",
            requires_kyc=False,
            amount=intent.amount,
            currency=intent.currency,
            recipient=intent.recipient,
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
            amount=intent.amount,
            currency=intent.currency,
            recipient=intent.recipient,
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

    def _handle_show_verification_link(
        self,
        intent: GeminiIntent,
        request: AgentChatRequest,
    ) -> AgentChatResponse:
        if not request.verification_url:
            return AgentChatResponse(
                reply=(
                    "I do not have a verification link yet. Ask me to start a "
                    "payment first, and I will open the verification session."
                ),
                intent="show_verification_link",
                requires_kyc=True,
                amount=intent.amount,
                currency=intent.currency,
                recipient=intent.recipient,
                verification_id=intent.verification_id,
                reasoning_log_id=intent.reasoning_log_id,
                mock_payment_status="blocked_until_kyc_approved",
            )

        return AgentChatResponse(
            reply=(
                "Here's the secure verification link again. Once completed, "
                "I'll check the result and continue the payment flow."
            ),
            intent="show_verification_link",
            requires_kyc=True,
            amount=intent.amount,
            currency=intent.currency,
            recipient=intent.recipient,
            verification_url=request.verification_url,
            verification_id=intent.verification_id,
            reasoning_log_id=intent.reasoning_log_id,
            mock_payment_status="blocked_until_kyc_approved",
        )

    async def _classify_intent(
        self,
        request: AgentChatRequest,
    ) -> GeminiIntent | None:
        prompt = self._build_intent_prompt(request)
        try:
            raw_response = await self._generate_gemini_text(prompt)
            parsed = self._parse_json_response(raw_response)
            intent = GeminiIntent.model_validate(parsed)
            logger.info(
                "AI agent classified via Gemini intent=%s amount=%s recipient=%s",
                intent.intent,
                intent.amount,
                intent.recipient,
            )
            return intent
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
                "verification_url": request.verification_url,
                "reasoning_log_id": request.reasoning_log_id,
                "amount": request.amount,
                "currency": request.currency,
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
            "show_verification_link, unknown.\n"
            "Return exactly these JSON fields: intent, amount, currency, "
            "recipient, user_id, jurisdiction, verification_id, "
            "reasoning_log_id, confidence.\n"
            "Use null for missing optional values. Default currency to USD. "
            "Confidence must be between 0 and 1.\n"
            "Examples: 'send 100 dollars to ram', 'pay ram 100', 'transfer "
            "100 usd to ram', and 'make a mock payment to ram' are "
            "start_payment. 'where is the link' and 'show the verification "
            "link' are show_verification_link when a verification_url exists. "
            "'has kyc been approved' and 'did verification pass' are "
            "check_kyc_status. 'why was this decision made' and 'explain the "
            "result' are show_audit.\n"
            f"Input context:\n{json.dumps(context, separators=(',', ':'))}"
        )

    def _pre_route_intent(self, request: AgentChatRequest) -> GeminiIntent | None:
        normalized_message = self._normalize_message(request.message)

        payment = self._extract_payment(request.message)
        if payment is not None:
            logger.info(
                "AI agent pre-routed payment amount=%s recipient=%s",
                payment.amount,
                payment.recipient,
            )
            return self._build_payment_intent(request, payment, confidence=0.85)

        if request.verification_url and self._is_link_like(normalized_message):
            logger.info("AI agent pre-routed intent=show_verification_link")
            return GeminiIntent(
                intent="show_verification_link",
                amount=request.amount,
                currency=request.currency or "USD",
                recipient=request.recipient,
                user_id=request.user_id,
                jurisdiction=request.jurisdiction,
                verification_id=request.verification_id,
                reasoning_log_id=request.reasoning_log_id,
                confidence=1,
            )

        if request.verification_id and self._is_status_like(normalized_message):
            logger.info("AI agent pre-routed intent=check_kyc_status")
            return GeminiIntent(
                intent="check_kyc_status",
                amount=request.amount,
                currency=request.currency or "USD",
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
                currency=request.currency or "USD",
                recipient=request.recipient,
                user_id=request.user_id,
                jurisdiction=request.jurisdiction,
                verification_id=request.verification_id,
                reasoning_log_id=request.reasoning_log_id,
                confidence=1,
            )

        return None

    def _fallback_intent(self, request: AgentChatRequest) -> GeminiIntent | None:
        payment = self._extract_payment(request.message)
        if payment is not None:
            logger.info(
                "AI agent used payment fallback amount=%s recipient=%s",
                payment.amount,
                payment.recipient,
            )
            return self._build_payment_intent(request, payment, confidence=0.85)

        if request.verification_url:
            logger.info("AI agent used fallback intent=show_verification_link")
            return GeminiIntent(
                intent="show_verification_link",
                amount=request.amount,
                currency=request.currency or "USD",
                recipient=request.recipient,
                user_id=request.user_id,
                jurisdiction=request.jurisdiction,
                verification_id=request.verification_id,
                reasoning_log_id=request.reasoning_log_id,
                confidence=0,
            )

        if request.verification_id:
            logger.info("AI agent used fallback intent=check_kyc_status")
            return GeminiIntent(
                intent="check_kyc_status",
                amount=request.amount,
                currency=request.currency or "USD",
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
                currency=request.currency or "USD",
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

    def _extract_payment(self, message: str) -> ParsedPayment | None:
        normalized_message = self._normalize_message(message)

        amount_first_patterns = [
            r"\b(?:can you\s+)?(?:please\s+)?(?:i want to\s+)?(?:send|transfer)\s+"
            r"(?P<amount>\$?\d+(?:\.\d{1,2})?)\s*"
            r"(?P<currency>usd|dollars?|bucks?)?\s+to\s+(?P<recipient>[a-z][a-z .'-]*)",
            r"\bmake\s+a\s+mock\s+payment\s+(?:of\s+)?"
            r"(?P<amount>\$?\d+(?:\.\d{1,2})?)\s*"
            r"(?P<currency>usd|dollars?|bucks?)?\s+to\s+(?P<recipient>[a-z][a-z .'-]*)",
        ]
        recipient_first_patterns = [
            r"\b(?:pay|send)\s+(?P<recipient>[a-z][a-z .'-]*?)\s+"
            r"(?P<amount>\$?\d+(?:\.\d{1,2})?)\s*"
            r"(?P<currency>usd|dollars?|bucks?)?\b",
        ]

        for pattern in amount_first_patterns + recipient_first_patterns:
            match = re.search(pattern, normalized_message)
            if match is None:
                continue

            amount = self._parse_amount(match.group("amount"))
            recipient = self._clean_recipient(match.group("recipient"))
            currency = self._normalize_currency(match.groupdict().get("currency"))

            if amount is None or recipient is None:
                continue

            return ParsedPayment(amount=amount, currency=currency, recipient=recipient)

        return None

    def _build_payment_intent(
        self,
        request: AgentChatRequest,
        payment: ParsedPayment,
        confidence: float,
    ) -> GeminiIntent:
        return GeminiIntent(
            intent="start_payment",
            amount=payment.amount,
            currency=payment.currency,
            recipient=payment.recipient,
            user_id=request.user_id,
            jurisdiction=request.jurisdiction,
            verification_id=request.verification_id,
            reasoning_log_id=request.reasoning_log_id,
            confidence=confidence,
        )

    def _parse_amount(self, raw_amount: str) -> float | None:
        try:
            amount = float(raw_amount.replace("$", ""))
        except ValueError:
            return None

        return amount if amount > 0 else None

    def _normalize_currency(self, raw_currency: str | None) -> str:
        if raw_currency is None:
            return "USD"

        normalized_currency = raw_currency.lower()
        if normalized_currency in {"dollar", "dollars", "buck", "bucks"}:
            return "USD"

        return normalized_currency.upper()

    def _clean_recipient(self, raw_recipient: str) -> str | None:
        recipient = raw_recipient.strip(" .?!,;:'\"")
        recipient = re.sub(r"\s+", " ", recipient)
        if not recipient:
            return None

        blocked_words = {"me", "my", "status", "kyc", "verification"}
        if recipient in blocked_words:
            return None

        return recipient

    def _is_status_like(self, normalized_message: str) -> bool:
        status_phrases = [
            "kyc status",
            "verification status",
            "status",
            "check status",
            "is it done",
            "is it approved",
            "has kyc been approved",
            "approved yet",
            "i completed it",
            "completed it",
            "done",
            "completed",
            "result",
            "passed",
            "failed",
            "did verification pass",
            "is my verification done",
            "what happened with my kyc",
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
            "why was i blocked",
            "why is it pending",
            "explain the result",
        ]
        return any(phrase in normalized_message for phrase in audit_phrases)

    def _is_link_like(self, normalized_message: str) -> bool:
        link_phrases = [
            "where is the link",
            "send me the link again",
            "show the verification link",
            "open the kyc link",
            "give me the hosted verification link",
            "verification link",
            "kyc link",
            "link again",
            "where's the link",
        ]
        return any(phrase in normalized_message for phrase in link_phrases)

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
                "currency": intent.currency or request.currency or "USD",
                "recipient": intent.recipient or request.recipient,
            }
        )

    def _safe_rephrase_response(self, request: AgentChatRequest) -> AgentChatResponse:
        if request.verification_id:
            reply = (
                "I could not safely understand that request. You can ask me to "
                "check KYC status for the current verification."
            )
        elif request.verification_url:
            reply = (
                "I could not safely understand that request. You can ask me to "
                "show the hosted verification link again."
            )
        elif request.reasoning_log_id:
            reply = (
                "I could not safely understand that request. You can ask me to "
                "show the audit log for the current reasoning log."
            )
        else:
            reply = (
                "I could not safely understand that request. Please rephrase it "
                "as a payment or verification instruction, such as: Send $100 to Ram."
            )

        return AgentChatResponse(
            reply=reply,
            intent="unknown",
            requires_kyc=False,
            amount=request.amount,
            currency=request.currency,
            recipient=request.recipient,
            mock_payment_status="not_started",
        )

    def _missing_fields(self, fields: dict[str, object | None]) -> list[str]:
        return [name for name, value in fields.items() if value is None or value == ""]

    def _format_missing_fields(self, fields: list[str]) -> str:
        if len(fields) == 1:
            return fields[0]
        return ", ".join(fields[:-1]) + f", and {fields[-1]}"

    def _format_recipient(self, recipient: str | None) -> str:
        if not recipient:
            return "the recipient"
        return recipient.title()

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
        decision_text = " ".join(
            value
            for value in [kyc_result, policy_result, vendor_status]
            if value is not None
        )

        if self._is_approved(decision_text):
            return (
                "Vela checked the latest verification result, normalized the "
                "vendor response, and applied the customer policy. Identity "
                "verification is approved, so the payment is cleared to proceed."
            )

        if self._is_blocked(decision_text):
            return (
                "Vela checked the verification result and applied the customer "
                "policy. The identity check did not clear, so the payment remains "
                "stopped under the current compliance policy."
            )

        return (
            "Vela created a verification session and recorded the decision trail. "
            "The current status is awaiting user completion, so policy keeps the "
            "payment paused until verification is complete."
        )
