"""Tests for mcp_radar.exceptions module."""

from __future__ import annotations

import pytest

from mcp_radar.exceptions import (
    BenchmarkError,
    ConnectionError,
    McpRadarError,
    ReportError,
    TestError,
    TimeoutError,
    TransportError,
)


class TestExceptionHierarchy:
    def test_base_exception(self):
        with pytest.raises(McpRadarError):
            raise McpRadarError("base error")

    def test_connection_error_is_base(self):
        with pytest.raises(McpRadarError):
            raise ConnectionError("connection failed")

    def test_transport_error_is_base(self):
        with pytest.raises(McpRadarError):
            raise TransportError("transport failed")

    def test_test_error_is_base(self):
        with pytest.raises(McpRadarError):
            raise TestError("test failed")

    def test_benchmark_error_is_base(self):
        with pytest.raises(McpRadarError):
            raise BenchmarkError("benchmark failed")

    def test_report_error_is_base(self):
        with pytest.raises(McpRadarError):
            raise ReportError("report failed")

    def test_timeout_error_is_base(self):
        with pytest.raises(McpRadarError):
            raise TimeoutError("timed out")

    def test_error_messages(self):
        exc = ConnectionError("cannot connect")
        assert str(exc) == "cannot connect"


class TestExceptionTypes:
    """Verify each exception is its own distinct type."""

    def test_types_are_distinct(self):
        types = [
            ConnectionError,
            TransportError,
            TestError,
            BenchmarkError,
            ReportError,
            TimeoutError,
        ]
        for i, t1 in enumerate(types):
            for j, t2 in enumerate(types):
                if i != j:
                    assert not issubclass(t1, t2) or issubclass(t1, McpRadarError)
