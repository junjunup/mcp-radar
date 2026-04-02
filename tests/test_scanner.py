"""Tests for mcp_radar.scanner module."""

from __future__ import annotations

import pytest

from mcp_radar.models import Severity
from mcp_radar.scanner import format_scan_summary, scan


class TestScan:
    @pytest.mark.asyncio
    async def test_scan_discovers_tools(self, mock_client):
        result = await scan(mock_client)
        assert len(result.tools) == 1
        assert result.tools[0].name == "echo"

    @pytest.mark.asyncio
    async def test_scan_discovers_resources(self, mock_client):
        result = await scan(mock_client)
        assert len(result.resources) == 1
        assert result.resources[0].uri == "file:///test.txt"

    @pytest.mark.asyncio
    async def test_scan_discovers_prompts(self, mock_client):
        result = await scan(mock_client)
        assert len(result.prompts) == 1
        assert result.prompts[0].name == "greeting"

    @pytest.mark.asyncio
    async def test_scan_server_info(self, mock_client):
        result = await scan(mock_client)
        assert result.server.name == "test-server"
        assert result.server.version == "1.0.0"

    @pytest.mark.asyncio
    async def test_scan_healthy(self, mock_client):
        result = await scan(mock_client)
        assert result.healthy is True

    @pytest.mark.asyncio
    async def test_scan_latency(self, mock_client):
        result = await scan(mock_client)
        assert result.latency_ms > 0

    @pytest.mark.asyncio
    async def test_scan_empty_server_warning(self, mock_client):
        from unittest.mock import AsyncMock

        from tests.conftest import (
            MockListPromptsResult,
            MockListResourcesResult,
            MockListToolsResult,
        )

        mock_client._session.list_tools = AsyncMock(
            return_value=MockListToolsResult(tools=[])
        )
        mock_client._session.list_resources = AsyncMock(
            return_value=MockListResourcesResult(resources=[])
        )
        mock_client._session.list_prompts = AsyncMock(
            return_value=MockListPromptsResult(prompts=[])
        )

        result = await scan(mock_client)
        warnings = [i for i in result.issues if i.severity == Severity.WARNING]
        assert any("no tools, resources, or prompts" in i.message for i in warnings)

    @pytest.mark.asyncio
    async def test_scan_tool_no_description_warning(self, mock_client):
        from unittest.mock import AsyncMock

        from tests.conftest import MockListToolsResult, MockTool

        tool = MockTool(name="bare_tool", description="")
        mock_client._session.list_tools = AsyncMock(
            return_value=MockListToolsResult(tools=[tool])
        )

        result = await scan(mock_client)
        assert any("no description" in i.message for i in result.issues)


class TestFormatScanSummary:
    def test_format(self, sample_scan_result):
        summary = format_scan_summary(sample_scan_result)
        assert summary["server"]["name"] == "test-server"
        assert summary["counts"]["tools"] == 2
        assert summary["counts"]["resources"] == 1
        assert summary["counts"]["prompts"] == 1
        assert summary["health"]["healthy"] is True

    def test_format_tools(self, sample_scan_result):
        summary = format_scan_summary(sample_scan_result)
        assert len(summary["tools"]) == 2
        assert summary["tools"][0]["name"] == "echo"

    def test_format_latency(self, sample_scan_result):
        summary = format_scan_summary(sample_scan_result)
        assert summary["latency_ms"] == 42.5
