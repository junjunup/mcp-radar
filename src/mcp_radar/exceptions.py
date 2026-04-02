"""Custom exception hierarchy for mcp-radar."""


class McpRadarError(Exception):
    """Base exception for all mcp-radar errors."""


class ConnectionError(McpRadarError):
    """Failed to connect to an MCP server."""


class TransportError(McpRadarError):
    """Transport layer error (stdio / SSE / HTTP)."""


class TestError(McpRadarError):
    """Error during test execution."""


class BenchmarkError(McpRadarError):
    """Error during benchmark execution."""


class ReportError(McpRadarError):
    """Error during report generation."""


class TimeoutError(McpRadarError):
    """Operation timed out."""
