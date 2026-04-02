"""Data models for mcp-radar scan, test, and benchmark results."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class TransportType(str, Enum):
    """MCP transport type."""

    STDIO = "stdio"
    SSE = "sse"
    HTTP = "http"


class TestStatus(str, Enum):
    """Status of a single test case."""

    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


class Severity(str, Enum):
    """Issue severity levels."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


# ---------------------------------------------------------------------------
# Server information
# ---------------------------------------------------------------------------


@dataclass
class ServerInfo:
    """Basic information about an MCP server."""

    name: str = ""
    version: str = ""
    protocol_version: str = ""
    capabilities: dict[str, Any] = field(default_factory=dict)
    transport: TransportType = TransportType.STDIO


# ---------------------------------------------------------------------------
# Tool / Resource / Prompt descriptors
# ---------------------------------------------------------------------------


@dataclass
class ToolInfo:
    """Describes a single MCP tool."""

    name: str
    description: str = ""
    input_schema: dict[str, Any] = field(default_factory=dict)


@dataclass
class ResourceInfo:
    """Describes a single MCP resource."""

    uri: str
    name: str = ""
    description: str = ""
    mime_type: str = ""


@dataclass
class PromptInfo:
    """Describes a single MCP prompt."""

    name: str
    description: str = ""
    arguments: list[dict[str, Any]] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Scan result
# ---------------------------------------------------------------------------


@dataclass
class ScanResult:
    """Aggregated result of scanning an MCP server."""

    server: ServerInfo = field(default_factory=ServerInfo)
    tools: list[ToolInfo] = field(default_factory=list)
    resources: list[ResourceInfo] = field(default_factory=list)
    prompts: list[PromptInfo] = field(default_factory=list)
    latency_ms: float = 0.0
    healthy: bool = True
    issues: list[Issue] = field(default_factory=list)
    scanned_at: float = field(default_factory=time.time)


@dataclass
class Issue:
    """A diagnostic issue found during scanning."""

    severity: Severity
    message: str
    component: str = ""  # e.g. "tool:my_tool" or "resource:file://x"


# ---------------------------------------------------------------------------
# Test results
# ---------------------------------------------------------------------------


@dataclass
class TestCase:
    """Result of testing a single tool / resource / prompt."""

    name: str
    component_type: str  # "tool" | "resource" | "prompt"
    status: TestStatus = TestStatus.SKIPPED
    duration_ms: float = 0.0
    request: dict[str, Any] = field(default_factory=dict)
    response: dict[str, Any] = field(default_factory=dict)
    error_message: str = ""


@dataclass
class TestSuite:
    """Aggregated test results for an MCP server."""

    server: ServerInfo = field(default_factory=ServerInfo)
    cases: list[TestCase] = field(default_factory=list)
    total_duration_ms: float = 0.0

    @property
    def passed(self) -> int:
        return sum(1 for c in self.cases if c.status == TestStatus.PASSED)

    @property
    def failed(self) -> int:
        return sum(1 for c in self.cases if c.status == TestStatus.FAILED)

    @property
    def errors(self) -> int:
        return sum(1 for c in self.cases if c.status == TestStatus.ERROR)

    @property
    def skipped(self) -> int:
        return sum(1 for c in self.cases if c.status == TestStatus.SKIPPED)

    @property
    def total(self) -> int:
        return len(self.cases)

    @property
    def success_rate(self) -> float:
        if not self.cases:
            return 0.0
        return self.passed / self.total * 100


# ---------------------------------------------------------------------------
# Benchmark results
# ---------------------------------------------------------------------------


@dataclass
class LatencyStats:
    """Latency statistics for a benchmark run."""

    min_ms: float = 0.0
    max_ms: float = 0.0
    mean_ms: float = 0.0
    median_ms: float = 0.0
    p90_ms: float = 0.0
    p95_ms: float = 0.0
    p99_ms: float = 0.0
    std_dev_ms: float = 0.0


@dataclass
class BenchmarkResult:
    """Result of benchmarking a single tool."""

    tool_name: str
    iterations: int = 0
    concurrency: int = 1
    latency: LatencyStats = field(default_factory=LatencyStats)
    throughput_rps: float = 0.0
    error_count: int = 0
    error_rate: float = 0.0


@dataclass
class BenchmarkSuite:
    """Aggregated benchmark results for an MCP server."""

    server: ServerInfo = field(default_factory=ServerInfo)
    results: list[BenchmarkResult] = field(default_factory=list)
    total_duration_ms: float = 0.0
