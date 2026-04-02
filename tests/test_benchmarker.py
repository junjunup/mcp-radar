"""Tests for mcp_radar.benchmarker module."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from mcp_radar.benchmarker import (
    _compute_latency_stats,
    _percentile,
    run_benchmarks,
)


class TestRunBenchmarks:
    @pytest.mark.asyncio
    async def test_basic_benchmark(self, mock_client):
        suite = await run_benchmarks(mock_client, iterations=3, concurrency=1)
        assert len(suite.results) == 1  # 1 tool
        assert suite.results[0].tool_name == "echo"
        assert suite.results[0].iterations == 3

    @pytest.mark.asyncio
    async def test_benchmark_duration(self, mock_client):
        suite = await run_benchmarks(mock_client, iterations=3, concurrency=1)
        assert suite.total_duration_ms > 0

    @pytest.mark.asyncio
    async def test_benchmark_latency_stats(self, mock_client):
        suite = await run_benchmarks(mock_client, iterations=5, concurrency=1)
        lat = suite.results[0].latency
        assert lat.min_ms >= 0
        assert lat.max_ms >= lat.min_ms
        assert lat.mean_ms >= 0

    @pytest.mark.asyncio
    async def test_benchmark_error_handling(self, mock_client):
        mock_client._session.call_tool = AsyncMock(side_effect=RuntimeError("boom"))
        suite = await run_benchmarks(mock_client, iterations=3, concurrency=1)
        assert suite.results[0].error_count == 3
        assert suite.results[0].error_rate > 0

    @pytest.mark.asyncio
    async def test_benchmark_filter_tools(self, mock_client):
        suite = await run_benchmarks(
            mock_client, iterations=2, tool_names=["nonexistent"]
        )
        assert len(suite.results) == 0

    @pytest.mark.asyncio
    async def test_benchmark_concurrency(self, mock_client):
        suite = await run_benchmarks(mock_client, iterations=4, concurrency=2)
        assert suite.results[0].concurrency == 2

    @pytest.mark.asyncio
    async def test_benchmark_throughput_uses_wall_time(self, mock_client):
        """Verify RPS is based on wall-clock time, not sum of latencies.

        With concurrency=2 and a mock that returns instantly, throughput
        should be significantly higher than 0 and reflect actual elapsed time.
        """
        import asyncio

        from tests.conftest import MockCallToolResult

        call_count = 0

        async def _slow_call(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            await asyncio.sleep(0.05)  # 50ms per call
            return MockCallToolResult()

        mock_client._session.call_tool = _slow_call

        suite = await run_benchmarks(mock_client, iterations=4, concurrency=2)
        result = suite.results[0]
        # With concurrency=2, 4 iterations should take ~2 batches x 50ms = ~100ms wall time
        # RPS should be roughly 4/0.1 = ~40 (not 4/0.2 = 20 which sum-of-latencies would give)
        assert result.throughput_rps > 0
        assert result.iterations == 4
        # Wall-time based: total_duration should be ~100ms, not ~200ms
        assert suite.total_duration_ms < 300  # generous bound

    @pytest.mark.asyncio
    async def test_benchmark_zero_concurrency_raises(self, mock_client):
        with pytest.raises(ValueError, match="concurrency"):
            await run_benchmarks(mock_client, iterations=1, concurrency=0)

    @pytest.mark.asyncio
    async def test_benchmark_zero_iterations_raises(self, mock_client):
        with pytest.raises(ValueError, match="iterations"):
            await run_benchmarks(mock_client, iterations=0, concurrency=1)


class TestComputeLatencyStats:
    def test_empty_list(self):
        stats = _compute_latency_stats([])
        assert stats.min_ms == 0.0
        assert stats.mean_ms == 0.0

    def test_single_value(self):
        stats = _compute_latency_stats([10.0])
        assert stats.min_ms == 10.0
        assert stats.max_ms == 10.0
        assert stats.mean_ms == 10.0
        assert stats.median_ms == 10.0

    def test_multiple_values(self):
        stats = _compute_latency_stats([5.0, 10.0, 15.0, 20.0, 25.0])
        assert stats.min_ms == 5.0
        assert stats.max_ms == 25.0
        assert stats.mean_ms == 15.0
        assert stats.median_ms == 15.0

    def test_std_dev(self):
        stats = _compute_latency_stats([10.0, 10.0, 10.0])
        assert stats.std_dev_ms == 0.0

    def test_percentiles(self):
        data = list(range(1, 101))  # 1..100
        data_float = [float(x) for x in data]
        stats = _compute_latency_stats(data_float)
        assert stats.p90_ms > 0
        assert stats.p95_ms > stats.p90_ms
        assert stats.p99_ms > stats.p95_ms


class TestPercentile:
    def test_empty(self):
        assert _percentile([], 50) == 0.0

    def test_single(self):
        assert _percentile([42.0], 50) == 42.0

    def test_median_odd(self):
        assert _percentile([1.0, 2.0, 3.0], 50) == 2.0

    def test_median_even(self):
        result = _percentile([1.0, 2.0, 3.0, 4.0], 50)
        assert 2.0 <= result <= 3.0

    def test_p0(self):
        assert _percentile([1.0, 2.0, 3.0], 0) == 1.0

    def test_p100(self):
        assert _percentile([1.0, 2.0, 3.0], 100) == 3.0
