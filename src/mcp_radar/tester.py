"""Tester — automated functional testing of MCP server tools, resources, and prompts."""

from __future__ import annotations

import logging
import time
from typing import Any

from mcp_radar.client import McpClient
from mcp_radar.exceptions import TimeoutError as RadarTimeout
from mcp_radar.models import (
    PromptInfo,
    ResourceInfo,
    TestCase,
    TestStatus,
    TestSuite,
    ToolInfo,
)
from mcp_radar.scanner import scan

logger = logging.getLogger(__name__)


async def run_tests(
    client: McpClient,
    *,
    timeout_per_tool: float = 30.0,
    test_tools: bool = True,
    test_resources: bool = True,
    test_prompts: bool = True,
) -> TestSuite:
    """Run automated tests against all components of an MCP server.

    Args:
        client: A connected :class:`McpClient`.
        timeout_per_tool: Timeout in seconds for each tool call.
        test_tools: Whether to test tools.
        test_resources: Whether to test resources.
        test_prompts: Whether to test prompts.

    Returns:
        A :class:`TestSuite` with all test results.
    """
    suite_start = time.monotonic()

    # First scan to discover components
    scan_result = await scan(client)

    suite = TestSuite(server=scan_result.server)

    # Test tools
    if test_tools:
        for tool_info in scan_result.tools:
            case = await _test_tool(client, tool_info, timeout_per_tool)
            suite.cases.append(case)

    # Test resources
    if test_resources:
        for resource_info in scan_result.resources:
            case = await _test_resource(client, resource_info)
            suite.cases.append(case)

    # Test prompts
    if test_prompts:
        for prompt_info in scan_result.prompts:
            case = await _test_prompt(client, prompt_info)
            suite.cases.append(case)

    suite.total_duration_ms = (time.monotonic() - suite_start) * 1000

    logger.info(
        "Tests complete: %d passed, %d failed, %d errors, %d skipped (%.1fms)",
        suite.passed,
        suite.failed,
        suite.errors,
        suite.skipped,
        suite.total_duration_ms,
    )

    return suite


async def _test_tool(client: McpClient, tool: ToolInfo, timeout: float) -> TestCase:
    """Test a single tool by calling it with generated arguments."""
    case = TestCase(name=tool.name, component_type="tool")
    start = time.monotonic()

    try:
        # Generate minimal test arguments from schema
        test_args = generate_test_args(tool.input_schema)
        case.request = {"name": tool.name, "arguments": test_args}

        result = await client.call_tool(tool.name, test_args, timeout=timeout)
        case.response = result
        case.duration_ms = (time.monotonic() - start) * 1000

        # Check if server reports an error
        if result.get("isError"):
            # The tool executed but returned an error — mark as FAILED.
            # This may be expected for tools that need real data, but we
            # report it honestly and let the user judge.
            case.status = TestStatus.FAILED
            case.error_message = "Tool returned isError=true (may need real input)"
        else:
            case.status = TestStatus.PASSED

    except RadarTimeout as exc:
        case.status = TestStatus.ERROR
        case.error_message = str(exc)
        case.duration_ms = (time.monotonic() - start) * 1000
    except Exception as exc:
        case.status = TestStatus.ERROR
        case.error_message = f"{type(exc).__name__}: {exc}"
        case.duration_ms = (time.monotonic() - start) * 1000

    return case


async def _test_resource(client: McpClient, resource: ResourceInfo) -> TestCase:
    """Test a single resource by reading it."""
    case = TestCase(name=resource.uri, component_type="resource")
    start = time.monotonic()

    try:
        case.request = {"uri": resource.uri}
        result = await client.read_resource(resource.uri)
        case.response = result
        case.duration_ms = (time.monotonic() - start) * 1000
        case.status = TestStatus.PASSED

    except Exception as exc:
        case.status = TestStatus.ERROR
        case.error_message = f"{type(exc).__name__}: {exc}"
        case.duration_ms = (time.monotonic() - start) * 1000

    return case


async def _test_prompt(client: McpClient, prompt: PromptInfo) -> TestCase:
    """Test a single prompt by retrieving it."""
    case = TestCase(name=prompt.name, component_type="prompt")
    start = time.monotonic()

    try:
        # Generate minimal arguments for required parameters
        test_args = {}
        for arg in prompt.arguments or []:
            if isinstance(arg, dict) and arg.get("required"):
                test_args[arg["name"]] = "test"
            elif hasattr(arg, "required") and arg.required:
                test_args[arg.name] = "test"

        case.request = {"name": prompt.name, "arguments": test_args}
        result = await client.get_prompt(prompt.name, test_args)
        case.response = result
        case.duration_ms = (time.monotonic() - start) * 1000
        case.status = TestStatus.PASSED

    except Exception as exc:
        case.status = TestStatus.ERROR
        case.error_message = f"{type(exc).__name__}: {exc}"
        case.duration_ms = (time.monotonic() - start) * 1000

    return case


# ---------------------------------------------------------------------------
# Test argument generation
# ---------------------------------------------------------------------------


def generate_test_args(schema: dict[str, Any]) -> dict[str, Any]:
    """Generate minimal test arguments from a JSON Schema.

    Only generates values for required properties, using sensible defaults.

    Args:
        schema: The tool's input JSON Schema.

    Returns:
        A dict of generated arguments.
    """
    if not schema or schema.get("type") != "object":
        return {}

    properties = schema.get("properties", {})
    required = set(schema.get("required", []))
    args: dict[str, Any] = {}

    for name, prop in properties.items():
        if name not in required:
            continue
        args[name] = _generate_value(prop)

    return args


def _generate_value(prop: dict[str, Any]) -> Any:
    """Generate a single test value from a JSON Schema property definition."""
    # Use default/example if available
    if "default" in prop:
        return prop["default"]
    if prop.get("examples"):
        return prop["examples"][0]
    if "example" in prop:
        return prop["example"]

    # Use enum first value
    if "enum" in prop:
        return prop["enum"][0]

    prop_type = prop.get("type", "string")

    match prop_type:
        case "string":
            fmt = prop.get("format", "")
            if fmt == "uri":
                return "https://example.com"
            if fmt == "email":
                return "test@example.com"
            if fmt == "date":
                return "2026-01-01"
            if prop.get("minLength", 0) > 0:
                return "test" * max(1, prop["minLength"] // 4)
            return "test"
        case "integer":
            return prop.get("minimum", 0)
        case "number":
            return prop.get("minimum", 0.0)
        case "boolean":
            return False
        case "array":
            items = prop.get("items", {})
            return [_generate_value(items)]
        case "object":
            return generate_test_args(prop)
        case _:
            return "test"
