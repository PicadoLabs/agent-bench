from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from app.agents.tools import ToolRegistry
from app.api.system import system_doctor
from app.providers.base import LLMMessage, ToolDefinition
from app.providers.ollama_provider import OllamaProvider
from app.providers.openai_provider import OpenAIProvider
from app.sandbox.local_sandbox import LocalSandbox, SecurityError


@pytest.mark.asyncio
async def test_search_files_continues_after_security_error():
    sandbox = MagicMock()
    sandbox.list_files = AsyncMock(return_value=["escape.py", "ok.py"])

    async def fake_read(path: str) -> str:
        if path == "escape.py":
            raise SecurityError("Path traversal blocked")
        return "needle = 1\n"

    sandbox.read_file = AsyncMock(side_effect=fake_read)
    res = await ToolRegistry.execute_tool(sandbox=sandbox, tool_name="search_files", arguments={"query": "needle"})
    assert res.success is True
    assert res.output["count"] == 1
    assert res.output["matches"][0]["file"] == "ok.py"


@pytest.mark.asyncio
async def test_search_files_continues_after_runtime_error():
    sandbox = MagicMock()
    sandbox.list_files = AsyncMock(return_value=["loop.py", "ok.py"])

    async def fake_read(path: str) -> str:
        if path == "loop.py":
            raise RuntimeError("Symlink loop from '/workspace/loop.py'")
        return "needle = 1\n"

    sandbox.read_file = AsyncMock(side_effect=fake_read)
    res = await ToolRegistry.execute_tool(sandbox=sandbox, tool_name="search_files", arguments={"query": "needle"})
    assert res.success is True
    assert res.output["count"] == 1
    assert res.output["matches"][0]["file"] == "ok.py"


@pytest.mark.asyncio
@pytest.mark.parametrize("error_mode", ["null_models", "invalid_url", "recursion_error", "missing_socksio"])
async def test_system_doctor_handles_ollama_errors(error_mode: str):
    class FakeClient:
        def __init__(self, *args, **kwargs):
            if error_mode == "missing_socksio":
                raise ImportError("Using SOCKS proxy, but the 'socksio' package is not installed.")

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, url: str):
            if error_mode == "invalid_url":
                raise httpx.InvalidURL("Invalid port")
            resp = MagicMock()
            resp.status_code = 200
            if error_mode == "recursion_error":
                resp.json.side_effect = RecursionError("maximum recursion depth exceeded")
            else:
                resp.json.return_value = {"models": None}
            return resp

    with (
        patch("app.api.system.httpx.AsyncClient", FakeClient),
        patch("app.api.system.is_docker_available", return_value=False),
    ):
        report = await system_doctor()
    assert report["ollama_available"] is False
    assert report["status"] == "healthy"


def test_ollama_extract_json_skips_recursion_error():
    import json

    provider = OllamaProvider()
    tools = [ToolDefinition(name="list_files", description="list", parameters={})]
    valid = '{"name": "list_files", "arguments": {"path": "."}}'
    text = f"<tool_call>{{}}</tool_call><tool_call>{valid}</tool_call>"
    real_loads = json.loads
    calls_seen = 0

    def flaky_loads(s, *args, **kwargs):
        nonlocal calls_seen
        calls_seen += 1
        if calls_seen == 1:
            raise RecursionError("maximum recursion depth exceeded")
        return real_loads(s, *args, **kwargs)

    with patch("app.providers.ollama_provider.json.loads", side_effect=flaky_loads):
        calls = provider._extract_json_tool_calls(text, tools)
    assert len(calls) == 1
    assert calls[0].name == "list_files"


@pytest.mark.asyncio
async def test_openai_tool_arg_json_decoder_fallback():
    provider = OpenAIProvider(api_key="test-key")
    raw_args = '{"n": ' + "9" * 5000 + "}"

    def make_payload(args: str) -> dict:
        return {
            "choices": [
                {
                    "message": {
                        "content": None,
                        "tool_calls": [
                            {"id": "call_1", "function": {"name": "list_files", "arguments": args}}
                        ],
                    }
                }
            ],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1},
        }

    class FakeClient:
        def __init__(self, payload: dict):
            self._payload = payload

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, *args, **kwargs):
            resp = MagicMock()
            resp.raise_for_status.return_value = None
            resp.json.return_value = self._payload
            return resp

    with patch("app.providers.openai_provider.httpx.AsyncClient", lambda *a, **k: FakeClient(make_payload(raw_args))):
        out = await provider.generate(messages=[LLMMessage(role="user", content="hi")])
    assert len(out.tool_calls) == 1
    assert out.tool_calls[0].arguments == {"raw": raw_args}

    nested_args = "[" * 1200 + "]" * 1200
    with (
        patch("app.providers.openai_provider.httpx.AsyncClient", lambda *a, **k: FakeClient(make_payload(nested_args))),
        patch("app.providers.openai_provider.json.loads", side_effect=RecursionError("maximum recursion depth exceeded")),
    ):
        out = await provider.generate(messages=[LLMMessage(role="user", content="hi")])
    assert len(out.tool_calls) == 1
    assert out.tool_calls[0].arguments == {"raw": nested_args}


@pytest.mark.asyncio
async def test_local_sandbox_cleanup_handles_recursion_error(tmp_path):
    sandbox = LocalSandbox(workspace_path=str(tmp_path), run_id="rec-test")
    with patch("app.sandbox.local_sandbox.shutil.rmtree", side_effect=RecursionError("too deep")):
        await sandbox.cleanup()


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["null_models", "json_array", "recursion_error", "invalid_url"])
async def test_ollama_is_available_handles_malformed_responses(mode: str):
    provider = OllamaProvider()

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, url: str):
            if mode == "invalid_url":
                raise httpx.InvalidURL("Invalid port")
            resp = MagicMock()
            resp.status_code = 200
            if mode == "null_models":
                resp.json.return_value = {"models": None}
            elif mode == "json_array":
                resp.json.return_value = []
            elif mode == "recursion_error":
                resp.json.side_effect = RecursionError("maximum recursion depth exceeded")
            return resp

    with patch("app.providers.ollama_provider.httpx.AsyncClient", FakeClient):
        assert await provider.is_available() is False


@pytest.mark.asyncio
async def test_openai_is_available_handles_invalid_url():
    provider = OpenAIProvider(api_key="test-key", base_url="http://localhost:bad/v1")

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, url: str, headers=None):
            raise httpx.InvalidURL("Invalid port")

    with patch("app.providers.openai_provider.httpx.AsyncClient", FakeClient):
        assert await provider.is_available() is False


def test_cli_doctor_handles_missing_socksio_and_continues():
    from app.cli.main import doctor_cmd

    init_db_mock = MagicMock()
    with (
        patch("httpx.get", side_effect=ImportError("Using SOCKS proxy, but the 'socksio' package is not installed.")),
        patch("app.cli.main.is_docker_available", return_value=False),
        patch("app.cli.main.init_db", init_db_mock),
    ):
        doctor_cmd()
    init_db_mock.assert_called_once()
