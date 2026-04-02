"""Benchmarker — performance benchmarking of MCP server tools."""

from __future__ import annotations

import asyncio
import logging
import math
import time
from typing import Any

from mcp_radar.client import McpClient
from mcp_radar.models import (
    BenchmarkResult,
    BenchmarkSuite,
    LatencyStats,
)
from mcp_radar.scanner import scan
from mcp_radar.tester import generate_test_args

logger = logging.getLogger(__name__)


async def run_benchmarks(
    client: McpClient,
    *,
    iterations: int = 10,
    concurrency: int = 1,
    tool_names: list[str] | None = None,
) -> BenchmarkSuite:
    """Run performance benchmarks on MCP server tools.

    Args:
        client: A connected :class:`McpClient`.
        iterations: Number of times to call each tool.
        concurrency: Number of concurrent calls per tool.
        tool_names: Specific tool names to benchmark. If *None*, all tools.

    Returns:
        A :class:`BenchmarkSuite` with results.
    """
    if iterations < 1:
        raise ValueError("iterations must be >= 1")
    if concurrency < 1:
        raise ValueError("concurrency must be >= 1")

    suite_start = time.monotonic()

    # Discover tools
    scan_result = await scan(client)
    suite = BenchmarkSuite(server=scan_result.server)

    tools_to_bench = scan_result.tools
    if tool_names:
        name_set = set(tool_names)
        tools_to_bench = [t for t in tools_to_bench if t.name in name_set]

    for tool in tools_to_bench:
        test_args = generate_test_args(tool.input_schema)
        result = await _bench_tool(
            client,
            tool.name,
            test_args,
            iterations=iterations,
            concurrency=concurrency,
        )
        suite.results.append(result)

    suite.total_duration_ms = (time.monotonic() - suite_start) * 1000

    logger.info(
        "Benchmarks complete: %d tools tested (%.1fms total)",
        len(suite.results),
        suite.total_duration_ms,
    )

    return suite


async def _bench_tool(
    client: McpClient,
    tool_name: str,
    arguments: dict[str, Any],
    *,
    iterations: int,
    concurrency: int,
) -> BenchmarkResult:
    """Benchmark a single tool with the given concurrency and iterations."""
    latencies: list[float] = []
    errors = 0
    wall_time_ms = 0.0

    async def _single_call() -> float | None:
        """Execute one call and return latency in ms, or None on error."""
        start = time.monotonic()
        try:
            await client.call_tool(tool_name, arguments, timeout=60.0)
            return (time.monotonic() - start) * 1000
        except Exception as exc:
            logger.debug("Benchmark call error for %s: %s", tool_name, exc)
            return None

    # Run iterations in batches of `concurrency`
    remaining = iterations
    while remaining > 0:
        batch_size = min(remaining, concurrency)
        tasks = [_single_call() for _ in range(batch_size)]

        batch_start = time.monotonic()
        results = await asyncio.gather(*tasks)
        wall_time_ms += (time.monotonic() - batch_start) * 1000

        for r in results:
            if r is not None:
                latencies.append(r)
            else:
                errors += 1

        remaining -= batch_size

    total_calls = len(latencies) + errors

    stats = _compute_latency_stats(latencies) if latencies else LatencyStats()

    # Throughput based on actual wall-clock time (not sum of latencies)
    throughput = 0.0
    if wall_time_ms > 0:
        throughput = len(latencies) / (wall_time_ms / 1000)

    return BenchmarkResult(
        tool_name=tool_name,
        iterations=total_calls,
        concurrency=concurrency,
        latency=stats,
        throughput_rps=round(throughput, 2),
        error_count=errors,
        error_rate=round(errors / total_calls * 100, 2) if total_calls else 0.0,
    )


def _compute_latency_stats(latencies: list[float]) -> LatencyStats:
    """Compute statistical summary of latency measurements.

    Args:
        latencies: List of latency values in milliseconds.

    Returns:
        A :class:`LatencyStats` instance.
    """
    if not latencies:
        return LatencyStats()

    sorted_lat = sorted(latencies)
    n = len(sorted_lat)

    mean = sum(sorted_lat) / n
    variance = sum((x - mean) ** 2 for x in sorted_lat) / n
    std_dev = math.sqrt(variance)

    return LatencyStats(
        min_ms=round(sorted_lat[0], 2),
        max_ms=round(sorted_lat[-1], 2),
        mean_ms=round(mean, 2),
        median_ms=round(_percentile(sorted_lat, 50), 2),
        p90_ms=round(_percentile(sorted_lat, 90), 2),
        p95_ms=round(_percentile(sorted_lat, 95), 2),
        p99_ms=round(_percentile(sorted_lat, 99), 2),
        std_dev_ms=round(std_dev, 2),
    )


def _percentile(sorted_data: list[float], p: float) -> float:
    """Compute the p-th percentile of sorted data.

    Args:
        sorted_data: Sorted list of values.
        p: Percentile (0-100).

    Returns:
        The interpolated percentile value.
    """
    if not sorted_data:
        return 0.0

    k = (p / 100) * (len(sorted_data) - 1)
    f = math.floor(k)
    c = math.ceil(k)

    if f == c:
        return sorted_data[int(k)]

    return sorted_data[f] * (c - k) + sorted_data[c] * (k - f)
