import logging

from fastapi import APIRouter, Depends, HTTPException

from app.agent.ai_payment_agent import AIPaymentAgent, MissingGoogleApiKeyError
from app.agent.compliance_agent import ComplianceAgent
from app.api.routes import get_compliance_agent
from app.config import get_settings
from app.schemas import AgentChatRequest, AgentChatResponse

logger = logging.getLogger(__name__)

router = APIRouter()


def get_ai_payment_agent(
    compliance_agent: ComplianceAgent = Depends(get_compliance_agent),
) -> AIPaymentAgent:
    settings = get_settings()
    return AIPaymentAgent(
        compliance_agent=compliance_agent,
        google_api_key=settings.google_api_key,
        gemini_model=settings.gemini_model,
    )


@router.post("/agent/chat", response_model=AgentChatResponse)
async def agent_chat(
    request: AgentChatRequest,
    ai_agent: AIPaymentAgent = Depends(get_ai_payment_agent),
) -> AgentChatResponse:
    try:
        response = await ai_agent.handle_chat(request)
        logger.info("AI agent request succeeded with intent=%s", response.intent)
        return response
    except MissingGoogleApiKeyError as exc:
        logger.warning("AI agent configuration error: GOOGLE_API_KEY missing")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except RuntimeError as exc:
        logger.warning("AI agent request failed: %s", exc)
        raise HTTPException(status_code=502, detail=str(exc)) from exc
