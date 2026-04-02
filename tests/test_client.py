"""Tests for mcp_radar.client module."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from mcp_radar.client import (
    detect_transport,
    parse_stdio_args,
)
from mcp_radar.exceptions import ConnectionError, TimeoutError
from mcp_radar.models import TransportType

# ---------------------------------------------------------------------------
# detect_transport
# ---------------------------------------------------------------------------


class TestDetectTransport:
    def test_stdio_simple_command(self):
        assert detect_transport("uvx some-server") == TransportType.STDIO

    def test_stdio_python_module(self):
        assert detect_transport("python -m my_server") == TransportType.STDIO

    def test_http_url(self):
        assert detect_transport("https://example.com/mcp") == TransportType.HTTP

    def test_http_url_no_path(self):
        assert detect_transport("http://localhost:8080") == TransportType.HTTP

    def test_sse_url(self):
        assert detect_transport("https://example.com/sse") == TransportType.SSE

    def test_sse_url_trailing_slash(self):
        assert detect_transport("http://localhost:3000/sse/") == TransportType.SSE

    def test_http_url_with_sse_in_path(self):
        # /sse-events should NOT match SSE pattern
        assert detect_transport("https://example.com/sse-events") == TransportType.HTTP


# ---------------------------------------------------------------------------
# parse_stdio_args
# ---------------------------------------------------------------------------


class TestParseStdioArgs:
    def test_empty_raises(self):
        with pytest.raises(ConnectionError, match="Empty"):
            parse_stdio_args("")

    def test_command_not_found(self):
        with pytest.raises(ConnectionError, match="not found"):
            parse_stdio_args("nonexistent_command_xyz_123")

    @patch("shutil.which", return_value="/usr/bin/python")
    def test_simple_command(self, _):
        cmd, args = parse_stdio_args("python -m my_server")
        assert cmd == "python"
        assert args == ["-m", "my_server"]

    @patch("shutil.which", return_value="/usr/bin/uvx")
    def test_single_command(self, _):
        cmd, args = parse_stdio_args("uvx")
        assert cmd == "uvx"
        assert args == []

    @patch("shutil.which", return_value="/usr/bin/npx")
    def test_command_with_flags(self, _):
        cmd, args = parse_stdio_args("npx @scope/server --port 3000")
        assert cmd == "npx"
        assert args == ["@scope/server", "--port", "3000"]


# ---------------------------------------------------------------------------
# McpClient
# ---------------------------------------------------------------------------


class TestMcpClient:
    @pytest.mark.asyncio
    async def test_get_server_info(self, mock_client):
        info = await mock_client.get_server_info()
        assert info.name == "test-server"
        assert info.version == "1.0.0"
        assert info.transport == TransportType.STDIO

    @pytest.mark.asyncio
    async def test_list_tools(self, mock_client):
        tools = await mock_client.list_tools()
        assert len(tools) == 1
        assert tools[0]["name"] == "echo"
        assert tools[0]["description"] == "Echoes the input back"

    @pytest.mark.asyncio
    async def test_list_resources(self, mock_client):
        resources = await mock_client.list_resources()
        assert len(resources) == 1
        assert resources[0]["uri"] == "file:///test.txt"

    @pytest.mark.asyncio
    async def test_list_prompts(self, mock_client):
        prompts = await mock_client.list_prompts()
        assert len(prompts) == 1
        assert prompts[0]["name"] == "greeting"

    @pytest.mark.asyncio
    async def test_call_tool(self, mock_client):
        result = await mock_client.call_tool("echo", {"message": "hi"})
        assert "content" in result
        assert result["content"][0]["text"] == "Hello, World!"
        assert result["isError"] is False

    @pytest.mark.asyncio
    async def test_call_tool_timeout(self, mock_client):
        async def _slow(*args, **kwargs):
            await asyncio.sleep(100)

        mock_client._session.call_tool = _slow
        with pytest.raises(TimeoutError, match="timed out"):
            await mock_client.call_tool("slow", timeout=0.01)

    @pytest.mark.asyncio
    async def test_read_resource(self, mock_client):
        result = await mock_client.read_resource("file:///test.txt")
        assert "contents" in result
        assert result["contents"][0]["text"] == "file content"

    @pytest.mark.asyncio
    async def test_get_prompt(self, mock_client):
        result = await mock_client.get_prompt("greeting", {"name": "Alice"})
        assert "messages" in result

    @pytest.mark.asyncio
    async def test_list_tools_exception(self, mock_client):
        mock_client._session.list_tools = AsyncMock(side_effect=RuntimeError("boom"))
        tools = await mock_client.list_tools()
        assert tools == []

    @pytest.mark.asyncio
    async def test_list_resources_exception(self, mock_client):
        mock_client._session.list_resources = AsyncMock(
            side_effect=RuntimeError("boom")
        )
        resources = await mock_client.list_resources()
        assert resources == []

    @pytest.mark.asyncio
    async def test_list_prompts_exception(self, mock_client):
        mock_client._session.list_prompts = AsyncMock(side_effect=RuntimeError("boom"))
        prompts = await mock_client.list_prompts()
        assert prompts == []
