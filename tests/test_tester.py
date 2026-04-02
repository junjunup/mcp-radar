"""Tests for mcp_radar.tester module."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from mcp_radar.models import TestStatus
from mcp_radar.tester import _generate_value, generate_test_args, run_tests


class TestRunTests:
    @pytest.mark.asyncio
    async def test_run_tests_basic(self, mock_client):
        suite = await run_tests(mock_client)
        assert suite.total > 0
        assert suite.total_duration_ms > 0

    @pytest.mark.asyncio
    async def test_run_tests_counts(self, mock_client):
        suite = await run_tests(mock_client)
        # 1 tool + 1 resource + 1 prompt = 3 test cases
        assert suite.total == 3

    @pytest.mark.asyncio
    async def test_run_tests_all_pass(self, mock_client):
        suite = await run_tests(mock_client)
        assert suite.passed == 3
        assert suite.failed == 0
        assert suite.errors == 0

    @pytest.mark.asyncio
    async def test_run_tests_success_rate(self, mock_client):
        suite = await run_tests(mock_client)
        assert suite.success_rate == 100.0

    @pytest.mark.asyncio
    async def test_run_tests_tool_error(self, mock_client):
        mock_client._session.call_tool = AsyncMock(
            side_effect=RuntimeError("explosion")
        )
        suite = await run_tests(mock_client)
        tool_cases = [c for c in suite.cases if c.component_type == "tool"]
        assert all(c.status == TestStatus.ERROR for c in tool_cases)

    @pytest.mark.asyncio
    async def test_run_tests_skip_tools(self, mock_client):
        suite = await run_tests(mock_client, test_tools=False)
        tool_cases = [c for c in suite.cases if c.component_type == "tool"]
        assert len(tool_cases) == 0

    @pytest.mark.asyncio
    async def test_run_tests_skip_resources(self, mock_client):
        suite = await run_tests(mock_client, test_resources=False)
        resource_cases = [c for c in suite.cases if c.component_type == "resource"]
        assert len(resource_cases) == 0

    @pytest.mark.asyncio
    async def test_run_tests_skip_prompts(self, mock_client):
        suite = await run_tests(mock_client, test_prompts=False)
        prompt_cases = [c for c in suite.cases if c.component_type == "prompt"]
        assert len(prompt_cases) == 0

    @pytest.mark.asyncio
    async def test_run_tests_tool_returns_error(self, mock_client):
        from tests.conftest import MockCallToolResult

        mock_client._session.call_tool = AsyncMock(
            return_value=MockCallToolResult(isError=True)
        )
        suite = await run_tests(mock_client)
        tool_cases = [c for c in suite.cases if c.component_type == "tool"]
        # isError=True should be marked FAILED (honest reporting)
        assert all(c.status == TestStatus.FAILED for c in tool_cases)
        assert all("isError=true" in c.error_message for c in tool_cases)


class TestGenerateTestArgs:
    def test_empty_schema(self):
        assert generate_test_args({}) == {}

    def test_non_object_schema(self):
        assert generate_test_args({"type": "string"}) == {}

    def test_required_string(self):
        schema = {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
        }
        args = generate_test_args(schema)
        assert args == {"name": "test"}

    def test_required_integer(self):
        schema = {
            "type": "object",
            "properties": {"count": {"type": "integer"}},
            "required": ["count"],
        }
        args = generate_test_args(schema)
        assert args == {"count": 0}

    def test_optional_skipped(self):
        schema = {
            "type": "object",
            "properties": {
                "required_field": {"type": "string"},
                "optional_field": {"type": "string"},
            },
            "required": ["required_field"],
        }
        args = generate_test_args(schema)
        assert "required_field" in args
        assert "optional_field" not in args

    def test_enum_value(self):
        schema = {
            "type": "object",
            "properties": {"mode": {"type": "string", "enum": ["fast", "slow"]}},
            "required": ["mode"],
        }
        args = generate_test_args(schema)
        assert args["mode"] == "fast"

    def test_default_value(self):
        schema = {
            "type": "object",
            "properties": {"port": {"type": "integer", "default": 8080}},
            "required": ["port"],
        }
        args = generate_test_args(schema)
        assert args["port"] == 8080


class TestGenerateValue:
    def test_string(self):
        assert _generate_value({"type": "string"}) == "test"

    def test_string_uri(self):
        assert (
            _generate_value({"type": "string", "format": "uri"})
            == "https://example.com"
        )

    def test_string_email(self):
        assert (
            _generate_value({"type": "string", "format": "email"}) == "test@example.com"
        )

    def test_integer(self):
        assert _generate_value({"type": "integer"}) == 0

    def test_integer_minimum(self):
        assert _generate_value({"type": "integer", "minimum": 5}) == 5

    def test_number(self):
        assert _generate_value({"type": "number"}) == 0.0

    def test_boolean(self):
        assert _generate_value({"type": "boolean"}) is False

    def test_array(self):
        result = _generate_value({"type": "array", "items": {"type": "string"}})
        assert result == ["test"]

    def test_with_example(self):
        assert _generate_value({"type": "string", "example": "hello"}) == "hello"

    def test_with_examples(self):
        assert _generate_value({"type": "string", "examples": ["a", "b"]}) == "a"

    def test_unknown_type(self):
        assert _generate_value({"type": "null"}) == "test"
