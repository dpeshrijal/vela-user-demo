import json
from typing import Any

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


class VelaMcpClient:
    """MCP client for the deployed Vela Streamable HTTP server."""

    def __init__(self, mcp_url: str, agent_token: str) -> None:
        self._mcp_url = mcp_url
        self._agent_token = agent_token

    async def verify_identity(self, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._call_tool("vela_compliance_verify_identity", payload)

    async def get_identity_result(self, verification_id: str) -> dict[str, Any]:
        return await self._call_tool(
            "vela_compliance_get_identity_result",
            {"verification_id": verification_id},
        )

    async def get_reasoning_log(self, reasoning_log_id: str) -> dict[str, Any]:
        return await self._call_tool(
            "vela_audit_get_reasoning",
            {"reasoning_log_id": reasoning_log_id},
        )

    async def _call_tool(
        self,
        tool_name: str,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        headers = {"x-agent-token": self._agent_token}

        try:
            async with httpx.AsyncClient(
                headers=headers,
                timeout=httpx.Timeout(30.0, read=120.0),
                follow_redirects=True,
            ) as http_client:
                async with streamable_http_client(
                    self._mcp_url,
                    http_client=http_client,
                ) as streams:
                    read_stream = streams[0]
                    write_stream = streams[1]
                    async with ClientSession(read_stream, write_stream) as session:
                        await session.initialize()
                        result = await session.call_tool(tool_name, arguments)
                        serialized = self._serialize_tool_result(result)
                        if getattr(result, "isError", False):
                            raise RuntimeError(
                                f"Vela MCP tool returned an error: {serialized}"
                            )
                        return serialized
        except RuntimeError:
            raise
        except Exception as exc:
            raise RuntimeError(
                f"Vela MCP tool call failed: {tool_name}: {exc!r}"
            ) from exc

    def _serialize_tool_result(self, result: Any) -> dict[str, Any]:
        if hasattr(result, "structuredContent") and result.structuredContent:
            return dict(result.structuredContent)

        if hasattr(result, "structured_content") and result.structured_content:
            return dict(result.structured_content)

        content = getattr(result, "content", None)
        if not content:
            return {"content": []}

        parsed_content: list[Any] = []
        for item in content:
            text = getattr(item, "text", None)
            if text is not None:
                parsed_content.append(self._parse_text_content(text))
                continue

            if hasattr(item, "model_dump"):
                parsed_content.append(item.model_dump())
                continue

            parsed_content.append(str(item))

        if len(parsed_content) == 1 and isinstance(parsed_content[0], dict):
            return parsed_content[0]

        return {"content": parsed_content}

    def _parse_text_content(self, text: str) -> Any:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return text
