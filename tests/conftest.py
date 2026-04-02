"""Shared test fixtures for mcp-radar tests."""

from __future__ import annotations

from dataclasses import dataclass, field
from unittest.mock import AsyncMock

import pytest

from mcp_radar.models import (
    BenchmarkResult,
    BenchmarkSuite,
    LatencyStats,
    PromptInfo,
    ResourceInfo,
    ScanResult,
    ServerInfo,
    TestCase,
    TestStatus,
    TestSuite,
    ToolInfo,
    TransportType,
)

# ---------------------------------------------------------------------------
# Mock MCP objects
# ---------------------------------------------------------------------------


@dataclass
class MockTool:
    name: str = "echo"
    description: str = "Echoes the input back"
    inputSchema: dict = field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "message": {"type": "string"},
            },
            "required": ["message"],
        }
    )


@dataclass
class MockResource:
    uri: str = "file:///test.txt"
    name: str = "test.txt"
    description: str = "A test file"
    mimeType: str = "text/plain"


@dataclass
class MockPrompt:
    name: str = "greeting"
    description: str = "A greeting prompt"
    arguments: list = field(
        default_factory=lambda: [
            MockPromptArg(name="name", description="User name", required=True),
        ]
    )


@dataclass
class MockPromptArg:
    name: str = "name"
    description: str = ""
    required: bool = False


@dataclass
class MockContent:
    type: str = "text"
    text: str = "Hello, World!"


@dataclass
class MockCallToolResult:
    content: list = field(default_factory=lambda: [MockContent()])
    isError: bool = False


@dataclass
class MockListToolsResult:
    tools: list = field(default_factory=lambda: [MockTool()])


@dataclass
class MockListResourcesResult:
    resources: list = field(default_factory=lambda: [MockResource()])


@dataclass
class MockListPromptsResult:
    prompts: list = field(default_factory=lambda: [MockPrompt()])


@dataclass
class MockReadResourceResult:
    contents: list = field(default_factory=lambda: [MockResourceContent()])


@dataclass
class MockResourceContent:
    uri: str = "file:///test.txt"
    text: str = "file content"
    mimeType: str = "text/plain"


@dataclass
class MockGetPromptResult:
    messages: list = field(default_factory=lambda: [MockPromptMessage()])


@dataclass
class MockPromptMessage:
    role: str = "assistant"
    content: MockContent = field(default_factory=lambda: MockContent(text="Hello!"))


@dataclass
class MockServerInfo:
    name: str = "test-server"
    version: str = "1.0.0"


@dataclass
class MockCapabilities:
    tools: dict = field(default_factory=dict)
    resources: dict = field(default_factory=dict)
    prompts: dict = field(default_factory=dict)

    def model_dump(self, exclude_none=True):
        return {
            "tools": self.tools,
            "resources": self.resources,
            "prompts": self.prompts,
        }


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def mock_session():
    """Create a mock MCP ClientSession."""
    session = AsyncMock()
    session.server_info = MockServerInfo()
    session.server_capabilities = MockCapabilities()
    session.protocol_version = "2024-11-05"
    session.initialize = AsyncMock()
    session.list_tools = AsyncMock(return_value=MockListToolsResult())
    session.list_resources = AsyncMock(return_value=MockListResourcesResult())
    session.list_prompts = AsyncMock(return_value=MockListPromptsResult())
    session.call_tool = AsyncMock(return_value=MockCallToolResult())
    session.read_resource = AsyncMock(return_value=MockReadResourceResult())
    session.get_prompt = AsyncMock(return_value=MockGetPromptResult())
    return session


@pytest.fixture
def mock_client(mock_session):
    """Create a mock McpClient."""
    from mcp_radar.client import McpClient

    return McpClient(mock_session, TransportType.STDIO)


@pytest.fixture
def sample_scan_result():
    """Create a sample scan result."""
    return ScanResult(
        server=ServerInfo(
            name="test-server",
            version="1.0.0",
            transport=TransportType.STDIO,
        ),
        tools=[
            ToolInfo(name="echo", description="Echoes input"),
            ToolInfo(name="add", description="Adds numbers"),
        ],
        resources=[
            ResourceInfo(uri="file:///test.txt", name="test.txt"),
        ],
        prompts=[
            PromptInfo(name="greeting", description="A greeting"),
        ],
        latency_ms=42.5,
        healthy=True,
    )


@pytest.fixture
def sample_test_suite():
    """Create a sample test suite."""
    return TestSuite(
        server=ServerInfo(name="test-server", version="1.0.0"),
        cases=[
            TestCase(
                name="echo",
                component_type="tool",
                status=TestStatus.PASSED,
                duration_ms=15.0,
            ),
            TestCase(
                name="add",
                component_type="tool",
                status=TestStatus.PASSED,
                duration_ms=12.0,
            ),
            TestCase(
                name="file:///test.txt",
                component_type="resource",
                status=TestStatus.ERROR,
                duration_ms=5.0,
                error_message="Not found",
            ),
        ],
        total_duration_ms=32.0,
    )


@pytest.fixture
def sample_benchmark_suite():
    """Create a sample benchmark suite."""
    return BenchmarkSuite(
        server=ServerInfo(name="test-server", version="1.0.0"),
        results=[
            BenchmarkResult(
                tool_name="echo",
                iterations=10,
                concurrency=1,
                latency=LatencyStats(
                    min_ms=5.0,
                    max_ms=25.0,
                    mean_ms=12.0,
                    median_ms=11.0,
                    p90_ms=20.0,
                    p95_ms=22.0,
                    p99_ms=24.0,
                    std_dev_ms=5.0,
                ),
                throughput_rps=83.3,
                error_count=0,
                error_rate=0.0,
            ),
        ],
        total_duration_ms=150.0,
    )
