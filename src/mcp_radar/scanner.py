"""Scanner — discover and diagnose MCP server capabilities."""

from __future__ import annotations

import logging
import time
from typing import Any

from mcp_radar.client import McpClient
from mcp_radar.models import (
    Issue,
    PromptInfo,
    ResourceInfo,
    ScanResult,
    Severity,
    ToolInfo,
)

logger = logging.getLogger(__name__)


async def scan(client: McpClient) -> ScanResult:
    """Perform a full scan of the connected MCP server.

    Discovers all tools, resources, and prompts and runs basic health checks.

    Args:
        client: A connected :class:`McpClient`.

    Returns:
        A :class:`ScanResult` with all discovered components and diagnostics.
    """
    start = time.monotonic()
    result = ScanResult()

    # 1. Server info
    result.server = await client.get_server_info()
    logger.info("Server: %s v%s", result.server.name, result.server.version)

    issues: list[Issue] = []

    # 2. Discover tools
    raw_tools = await client.list_tools()
    for t in raw_tools:
        tool = ToolInfo(
            name=t["name"],
            description=t.get("description", ""),
            input_schema=t.get("inputSchema", {}),
        )
        result.tools.append(tool)
        issues.extend(_check_tool(tool))

    # 3. Discover resources
    raw_resources = await client.list_resources()
    for r in raw_resources:
        resource = ResourceInfo(
            uri=r["uri"],
            name=r.get("name", ""),
            description=r.get("description", ""),
            mime_type=r.get("mimeType", ""),
        )
        result.resources.append(resource)
        issues.extend(_check_resource(resource))

    # 4. Discover prompts
    raw_prompts = await client.list_prompts()
    for p in raw_prompts:
        prompt = PromptInfo(
            name=p["name"],
            description=p.get("description", ""),
            arguments=p.get("arguments", []),
        )
        result.prompts.append(prompt)
        issues.extend(_check_prompt(prompt))

    # 5. Overall health checks
    if not result.tools and not result.resources and not result.prompts:
        issues.append(
            Issue(
                severity=Severity.WARNING,
                message="Server exposes no tools, resources, or prompts",
                component="server",
            )
        )

    if not result.server.name:
        issues.append(
            Issue(
                severity=Severity.INFO,
                message="Server did not provide a name",
                component="server",
            )
        )

    result.issues = issues
    result.healthy = not any(
        i.severity in (Severity.CRITICAL, Severity.ERROR) for i in issues
    )
    result.latency_ms = (time.monotonic() - start) * 1000

    logger.info(
        "Scan complete: %d tools, %d resources, %d prompts, %d issues (%.1fms)",
        len(result.tools),
        len(result.resources),
        len(result.prompts),
        len(issues),
        result.latency_ms,
    )

    return result


# ---------------------------------------------------------------------------
# Diagnostic checks
# ---------------------------------------------------------------------------


def _check_tool(tool: ToolInfo) -> list[Issue]:
    """Run diagnostic checks on a tool."""
    issues: list[Issue] = []
    component = f"tool:{tool.name}"

    if not tool.description:
        issues.append(
            Issue(
                severity=Severity.WARNING,
                message=f"Tool '{tool.name}' has no description",
                component=component,
            )
        )

    if not tool.input_schema:
        issues.append(
            Issue(
                severity=Severity.INFO,
                message=f"Tool '{tool.name}' has no input schema",
                component=component,
            )
        )
    else:
        schema = tool.input_schema
        if schema.get("type") != "object":
            issues.append(
                Issue(
                    severity=Severity.WARNING,
                    message=(
                        f"Tool '{tool.name}' input schema type is "
                        f"'{schema.get('type')}', expected 'object'"
                    ),
                    component=component,
                )
            )

    return issues


def _check_resource(resource: ResourceInfo) -> list[Issue]:
    """Run diagnostic checks on a resource."""
    issues: list[Issue] = []
    component = f"resource:{resource.uri}"

    if not resource.description and not resource.name:
        issues.append(
            Issue(
                severity=Severity.INFO,
                message=f"Resource '{resource.uri}' has no name or description",
                component=component,
            )
        )

    return issues


def _check_prompt(prompt: PromptInfo) -> list[Issue]:
    """Run diagnostic checks on a prompt."""
    issues: list[Issue] = []
    component = f"prompt:{prompt.name}"

    if not prompt.description:
        issues.append(
            Issue(
                severity=Severity.INFO,
                message=f"Prompt '{prompt.name}' has no description",
                component=component,
            )
        )

    return issues


def format_scan_summary(result: ScanResult) -> dict[str, Any]:
    """Convert a ScanResult into a display-friendly summary dict.

    Args:
        result: The scan result.

    Returns:
        A dict suitable for rendering in the TUI or reports.
    """
    return {
        "server": {
            "name": result.server.name,
            "version": result.server.version,
            "transport": result.server.transport.value,
            "capabilities": result.server.capabilities,
        },
        "counts": {
            "tools": len(result.tools),
            "resources": len(result.resources),
            "prompts": len(result.prompts),
        },
        "tools": [{"name": t.name, "description": t.description} for t in result.tools],
        "resources": [
            {"uri": r.uri, "name": r.name, "mimeType": r.mime_type}
            for r in result.resources
        ],
        "prompts": [
            {"name": p.name, "description": p.description} for p in result.prompts
        ],
        "health": {
            "healthy": result.healthy,
            "issues": [
                {
                    "severity": i.severity.value,
                    "message": i.message,
                    "component": i.component,
                }
                for i in result.issues
            ],
        },
        "latency_ms": round(result.latency_ms, 2),
    }
