"""
Configurable LLM provider adapters (OpenAI / OpenAI-compatible, Anthropic, Gemini).

Translates runtime-discovered MCP tool schemas into provider-specific tool
definitions and normalizes responses into a uniform TurnResult.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx


@dataclass
class ToolCallRequest:
    call_id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class TurnResult:
    text: str = ""
    tool_calls: list[ToolCallRequest] = field(default_factory=list)
    raw_assistant_message: Any = None


class LLMProvider(Protocol):
    async def complete(
        self,
        *,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> TurnResult: ...


def mcp_tool_to_dict(tool: Any) -> dict[str, Any]:
    """Converts an MCP Tool object (or dict) into canonical {name, description, parameters}."""
    if isinstance(tool, dict):
        return {
            "name": tool["name"],
            "description": tool.get("description") or "",
            "parameters": tool.get("inputSchema") or tool.get("parameters") or {"type": "object", "properties": {}},
        }
    schema = getattr(tool, "input_schema", None)
    if schema is None:
        schema = getattr(tool, "inputSchema", None)
    return {
        "name": tool.name,
        "description": tool.description or "",
        "parameters": schema or {"type": "object", "properties": {}},
    }


def _strip_unsupported_schema_keys(schema: Any) -> Any:
    """Recursively strips JSON Schema keywords rejected by Gemini functionDeclarations."""
    if isinstance(schema, list):
        return [_strip_unsupported_schema_keys(x) for x in schema]
    if not isinstance(schema, dict):
        return schema
    drop_keys = {"$schema", "additionalProperties", "default", "title"}
    out: dict[str, Any] = {}
    for k, v in schema.items():
        if k in drop_keys:
            continue
        if k == "anyOf" and isinstance(v, list):
            non_null = [item for item in v if not (isinstance(item, dict) and item.get("type") == "null")]
            if len(non_null) == 1 and isinstance(non_null[0], dict):
                out.update(_strip_unsupported_schema_keys(non_null[0]))
                continue
        out[k] = _strip_unsupported_schema_keys(v)
    return out


class OpenAICompatibleProvider:
    """Works with OpenAI, Groq, OpenRouter, DeepSeek, Ollama, vLLM, etc."""

    def __init__(self, *, api_key: str, model: str, base_url: str = "https://api.openai.com/v1"):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    async def complete(
        self,
        *,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> TurnResult:
        openai_tools = [
            {
                "type": "function",
                "function": {
                    "name": t["name"],
                    "description": t["description"],
                    "parameters": t["parameters"],
                },
            }
            for t in tools
        ]
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "system", "content": system_prompt}, *messages],
            "temperature": 0.1,
        }
        if openai_tools:
            payload["tools"] = openai_tools
            payload["tool_choice"] = "auto"

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        msg = data["choices"][0]["message"]
        calls: list[ToolCallRequest] = []
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function") or {}
            raw_args = fn.get("arguments") or "{}"
            try:
                parsed_args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
            except json.JSONDecodeError:
                parsed_args = {}
            calls.append(
                ToolCallRequest(
                    call_id=str(tc.get("id") or fn.get("name") or "call"),
                    name=str(fn.get("name") or ""),
                    arguments=parsed_args,
                )
            )
        return TurnResult(
            text=msg.get("content") or "",
            tool_calls=calls,
            raw_assistant_message=msg,
        )


class AnthropicProvider:
    """Anthropic Messages API adapter."""

    def __init__(self, *, api_key: str, model: str, base_url: str = "https://api.anthropic.com/v1"):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    async def complete(
        self,
        *,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> TurnResult:
        anthropic_messages: list[dict[str, Any]] = []
        for m in messages:
            role = m["role"]
            if role == "tool":
                anthropic_messages.append({
                    "role": "user",
                    "content": [{
                        "type": "tool_result",
                        "tool_use_id": m["tool_call_id"],
                        "content": m["content"],
                    }],
                })
            elif role == "assistant" and isinstance(m.get("_anthropic_content"), list):
                anthropic_messages.append({"role": "assistant", "content": m["_anthropic_content"]})
            else:
                anthropic_messages.append({"role": role, "content": m["content"]})

        anthropic_tools = [
            {
                "name": t["name"],
                "description": t["description"],
                "input_schema": t["parameters"],
            }
            for t in tools
        ]
        payload: dict[str, Any] = {
            "model": self.model,
            "max_tokens": 1024,
            "system": system_prompt,
            "messages": anthropic_messages,
        }
        if anthropic_tools:
            payload["tools"] = anthropic_tools

        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(f"{self.base_url}/messages", headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        blocks = data.get("content") or []
        texts = [b.get("text", "") for b in blocks if b.get("type") == "text"]
        calls = [
            ToolCallRequest(
                call_id=str(b["id"]),
                name=str(b["name"]),
                arguments=dict(b.get("input") or {}),
            )
            for b in blocks
            if b.get("type") == "tool_use"
        ]
        return TurnResult(
            text="\n".join(texts).strip(),
            tool_calls=calls,
            raw_assistant_message={"role": "assistant", "_anthropic_content": blocks, "content": "\n".join(texts)},
        )


class GeminiProvider:
    """Google Gemini REST generateContent adapter."""

    def __init__(self, *, api_key: str, model: str):
        self.api_key = api_key
        self.model = model

    async def complete(
        self,
        *,
        system_prompt: str,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> TurnResult:
        contents: list[dict[str, Any]] = []
        for m in messages:
            role = m["role"]
            if role == "user":
                contents.append({"role": "user", "parts": [{"text": m["content"]}]})
            elif role == "assistant":
                if "_gemini_parts" in m:
                    contents.append({"role": "model", "parts": m["_gemini_parts"]})
                else:
                    contents.append({"role": "model", "parts": [{"text": m.get("content") or ""}]})
            elif role == "tool":
                contents.append({
                    "role": "user",
                    "parts": [{
                        "functionResponse": {
                            "name": m["name"],
                            "response": {"result": m["content"]},
                        }
                    }],
                })

        payload: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": contents,
        }
        if tools:
            payload["tools"] = [{
                "functionDeclarations": [
                    {
                        "name": t["name"],
                        "description": t["description"],
                        "parameters": _strip_unsupported_schema_keys(t["parameters"]),
                    }
                    for t in tools
                ]
            }]

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, params={"key": self.api_key}, json=payload)
            resp.raise_for_status()
            data = resp.json()

        parts = data["candidates"][0]["content"].get("parts") or []
        texts = [p.get("text", "") for p in parts if "text" in p]
        calls: list[ToolCallRequest] = []
        for idx, p in enumerate(parts):
            if "functionCall" in p:
                fc = p["functionCall"]
                calls.append(
                    ToolCallRequest(
                        call_id=f"gemini_{idx}_{fc.get('name', 'tool')}",
                        name=str(fc["name"]),
                        arguments=dict(fc.get("args") or {}),
                    )
                )
        return TurnResult(
            text="\n".join(texts).strip(),
            tool_calls=calls,
            raw_assistant_message={"role": "assistant", "_gemini_parts": parts, "content": "\n".join(texts)},
        )


def build_llm_provider_from_env() -> LLMProvider:
    """Instantiates the configured LLM provider from environment variables."""
    provider = os.getenv("LLM_PROVIDER", "openai").strip().lower()
    model = os.getenv("LLM_MODEL", "gpt-4o-mini").strip()
    api_key = os.getenv("LLM_API_KEY", "").strip()
    base_url = os.getenv("LLM_BASE_URL", "").strip()

    if not api_key and provider not in ("ollama", "local", "openai_compatible"):
        raise RuntimeError(
            "LLM_API_KEY is required (or set LLM_PROVIDER=openai_compatible with LLM_BASE_URL for local models)."
        )

    if provider in ("openai", "openai_compatible", "groq", "openrouter", "ollama", "local"):
        default_url = "http://localhost:11434/v1" if provider in ("ollama", "local") else "https://api.openai.com/v1"
        return OpenAICompatibleProvider(
            api_key=api_key,
            model=model,
            base_url=base_url or default_url,
        )
    if provider == "anthropic":
        return AnthropicProvider(
            api_key=api_key,
            model=model,
            base_url=base_url or "https://api.anthropic.com/v1",
        )
    if provider == "gemini":
        return GeminiProvider(api_key=api_key, model=model)

    raise ValueError(f"Unsupported LLM_PROVIDER: {provider}")
