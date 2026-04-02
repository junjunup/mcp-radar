"""Tests for mcp_radar.models module."""

from __future__ import annotations

from mcp_radar.models import (
    BenchmarkResult,
    BenchmarkSuite,
    Issue,
    LatencyStats,
    ScanResult,
    ServerInfo,
    Severity,
    TestCase,
    TestStatus,
    TestSuite,
    ToolInfo,
    TransportType,
)


class TestTransportType:
    def test_values(self):
        assert TransportType.STDIO == "stdio"
        assert TransportType.SSE == "sse"
        assert TransportType.HTTP == "http"


class TestTestStatus:
    def test_values(self):
        assert TestStatus.PASSED == "passed"
        assert TestStatus.FAILED == "failed"
        assert TestStatus.SKIPPED == "skipped"
        assert TestStatus.ERROR == "error"


class TestSeverity:
    def test_values(self):
        assert Severity.INFO == "info"
        assert Severity.WARNING == "warning"
        assert Severity.ERROR == "error"
        assert Severity.CRITICAL == "critical"


class TestServerInfo:
    def test_defaults(self):
        info = ServerInfo()
        assert info.name == ""
        assert info.version == ""
        assert info.capabilities == {}
        assert info.transport == TransportType.STDIO


class TestToolInfo:
    def test_creation(self):
        tool = ToolInfo(name="test", description="A test tool")
        assert tool.name == "test"
        assert tool.input_schema == {}


class TestScanResult:
    def test_defaults(self):
        result = ScanResult()
        assert result.tools == []
        assert result.resources == []
        assert result.prompts == []
        assert result.healthy is True
        assert result.scanned_at > 0

    def test_with_issues(self):
        result = ScanResult(issues=[Issue(severity=Severity.WARNING, message="test")])
        assert len(result.issues) == 1


class TestTestSuite:
    def test_empty_suite(self):
        suite = TestSuite()
        assert suite.total == 0
        assert suite.passed == 0
        assert suite.success_rate == 0.0

    def test_suite_counts(self):
        suite = TestSuite(
            cases=[
                TestCase(name="a", component_type="tool", status=TestStatus.PASSED),
                TestCase(name="b", component_type="tool", status=TestStatus.FAILED),
                TestCase(name="c", component_type="tool", status=TestStatus.ERROR),
                TestCase(name="d", component_type="tool", status=TestStatus.SKIPPED),
            ]
        )
        assert suite.total == 4
        assert suite.passed == 1
        assert suite.failed == 1
        assert suite.errors == 1
        assert suite.skipped == 1
        assert suite.success_rate == 25.0


class TestLatencyStats:
    def test_defaults(self):
        stats = LatencyStats()
        assert stats.min_ms == 0.0
        assert stats.p99_ms == 0.0


class TestBenchmarkResult:
    def test_defaults(self):
        result = BenchmarkResult(tool_name="test")
        assert result.iterations == 0
        assert result.concurrency == 1
        assert result.error_count == 0


class TestBenchmarkSuite:
    def test_defaults(self):
        suite = BenchmarkSuite()
        assert suite.results == []
        assert suite.total_duration_ms == 0.0
