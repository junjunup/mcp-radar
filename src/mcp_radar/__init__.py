"""mcp-radar: A diagnostic & testing CLI toolkit for MCP servers."""

__version__ = "0.1.0"

from mcp_radar.exceptions import (
    BenchmarkError,
    ConnectionError,
    McpRadarError,
    ReportError,
    TestError,
    TimeoutError,
    TransportError,
)

__all__ = [
    "BenchmarkError",
    "ConnectionError",
    "McpRadarError",
    "ReportError",
    "TestError",
    "TimeoutError",
    "TransportError",
    "__version__",
]
