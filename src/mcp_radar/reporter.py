"""Reporter — generate test/benchmark reports in JSON, HTML, and Markdown."""

from __future__ import annotations

import html as html_mod
import json
import logging
import time
from pathlib import Path
from typing import Any

from mcp_radar import __version__
from mcp_radar.exceptions import ReportError
from mcp_radar.models import (
    BenchmarkSuite,
    ScanResult,
    TestSuite,
)
from mcp_radar.scanner import format_scan_summary

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def generate_report(
    scan_result: ScanResult | None = None,
    test_suite: TestSuite | None = None,
    benchmark_suite: BenchmarkSuite | None = None,
    *,
    fmt: str = "json",
    output_path: str | Path | None = None,
) -> str:
    """Generate a report in the specified format.

    Args:
        scan_result: Scan results to include.
        test_suite: Test results to include.
        benchmark_suite: Benchmark results to include.
        fmt: Output format — ``"json"``, ``"html"``, or ``"md"``.
        output_path: Optional file path to write the report to.

    Returns:
        The report content as a string.

    Raises:
        ReportError: If the format is unsupported or writing fails.
    """
    data = _build_report_data(scan_result, test_suite, benchmark_suite)

    match fmt.lower():
        case "json":
            content = _to_json(data)
        case "html":
            content = _to_html(data)
        case "md" | "markdown":
            content = _to_markdown(data)
        case _:
            raise ReportError(f"Unsupported report format: {fmt!r}")

    if output_path:
        try:
            Path(output_path).write_text(content, encoding="utf-8")
            logger.info("Report written to %s", output_path)
        except OSError as exc:
            raise ReportError(f"Failed to write report: {exc}") from exc

    return content


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _build_report_data(
    scan_result: ScanResult | None,
    test_suite: TestSuite | None,
    benchmark_suite: BenchmarkSuite | None,
) -> dict[str, Any]:
    """Assemble all results into a unified report dict."""
    data: dict[str, Any] = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
        "version": __version__,
    }

    if scan_result:
        data["scan"] = format_scan_summary(scan_result)

    if test_suite:
        data["tests"] = {
            "server": test_suite.server.name,
            "summary": {
                "total": test_suite.total,
                "passed": test_suite.passed,
                "failed": test_suite.failed,
                "errors": test_suite.errors,
                "skipped": test_suite.skipped,
                "success_rate": f"{test_suite.success_rate:.1f}%",
                "duration_ms": round(test_suite.total_duration_ms, 2),
            },
            "cases": [
                {
                    "name": c.name,
                    "type": c.component_type,
                    "status": c.status.value,
                    "duration_ms": round(c.duration_ms, 2),
                    "error": c.error_message or None,
                }
                for c in test_suite.cases
            ],
        }

    if benchmark_suite:
        data["benchmarks"] = {
            "server": benchmark_suite.server.name,
            "duration_ms": round(benchmark_suite.total_duration_ms, 2),
            "results": [
                {
                    "tool": r.tool_name,
                    "iterations": r.iterations,
                    "concurrency": r.concurrency,
                    "latency": {
                        "min": r.latency.min_ms,
                        "max": r.latency.max_ms,
                        "mean": r.latency.mean_ms,
                        "median": r.latency.median_ms,
                        "p90": r.latency.p90_ms,
                        "p95": r.latency.p95_ms,
                        "p99": r.latency.p99_ms,
                    },
                    "throughput_rps": r.throughput_rps,
                    "error_rate": f"{r.error_rate}%",
                }
                for r in benchmark_suite.results
            ],
        }

    return data


def _to_json(data: dict[str, Any]) -> str:
    """Render the report as pretty-printed JSON."""
    return json.dumps(data, indent=2, ensure_ascii=False)


def _esc(text: Any) -> str:
    """Escape text for safe HTML insertion."""
    return html_mod.escape(str(text))


def _to_html(data: dict[str, Any]) -> str:
    """Render the report as a self-contained HTML page."""
    lines = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        "<title>mcp-radar Report</title>",
        "<style>",
        _HTML_STYLE,
        "</style>",
        "</head>",
        "<body>",
        '<div class="container">',
        "<h1>🔍 mcp-radar Report</h1>",
        f'<p class="meta">Generated: {_esc(data.get("generated_at", ""))}</p>',
    ]

    # Scan section
    if "scan" in data:
        s = data["scan"]
        lines.append("<h2>📡 Scan Results</h2>")
        lines.append("<table>")
        lines.append(
            f"<tr><td>Server</td><td>{_esc(s['server']['name'])} "
            f"v{_esc(s['server']['version'])}</td></tr>"
        )
        lines.append(
            f"<tr><td>Transport</td><td>{_esc(s['server']['transport'])}</td></tr>"
        )
        lines.append(f"<tr><td>Tools</td><td>{s['counts']['tools']}</td></tr>")
        lines.append(f"<tr><td>Resources</td><td>{s['counts']['resources']}</td></tr>")
        lines.append(f"<tr><td>Prompts</td><td>{s['counts']['prompts']}</td></tr>")
        lines.append(f"<tr><td>Latency</td><td>{s['latency_ms']}ms</td></tr>")
        healthy_icon = "✅" if s["health"]["healthy"] else "❌"
        lines.append(f"<tr><td>Health</td><td>{healthy_icon}</td></tr>")
        lines.append("</table>")

        if s["health"]["issues"]:
            lines.append("<h3>Issues</h3><ul>")
            for issue in s["health"]["issues"]:
                sev = _esc(issue["severity"].upper())
                lines.append(
                    f'<li><span class="badge {_esc(issue["severity"])}">{sev}</span> '
                    f"{_esc(issue['message'])}</li>"
                )
            lines.append("</ul>")

    # Test section
    if "tests" in data:
        t = data["tests"]
        lines.append("<h2>🧪 Test Results</h2>")
        summ = t["summary"]
        lines.append(
            f"<p>Total: {summ['total']} | "
            f"✅ {summ['passed']} | "
            f"❌ {summ['failed']} | "
            f"💥 {summ['errors']} | "
            f"⏭️ {summ['skipped']} | "
            f"Rate: {summ['success_rate']}</p>"
        )
        lines.append(
            "<table><tr><th>Name</th><th>Type</th>"
            "<th>Status</th><th>Duration</th><th>Error</th></tr>"
        )
        for c in t["cases"]:
            status_icon = _STATUS_ICONS.get(c["status"], "❓")
            lines.append(
                f"<tr><td>{_esc(c['name'])}</td><td>{_esc(c['type'])}</td>"
                f"<td>{status_icon} {_esc(c['status'])}</td>"
                f"<td>{c['duration_ms']}ms</td>"
                f"<td>{_esc(c.get('error') or '')}</td></tr>"
            )
        lines.append("</table>")

    # Benchmark section
    if "benchmarks" in data:
        b = data["benchmarks"]
        lines.append("<h2>⚡ Benchmark Results</h2>")
        lines.append(
            "<table><tr><th>Tool</th><th>Iterations</th>"
            "<th>Mean</th><th>P90</th><th>P99</th>"
            "<th>Throughput</th><th>Errors</th></tr>"
        )
        for r in b["results"]:
            lat = r["latency"]
            lines.append(
                f"<tr><td>{_esc(r['tool'])}</td><td>{r['iterations']}</td>"
                f"<td>{lat['mean']}ms</td><td>{lat['p90']}ms</td>"
                f"<td>{lat['p99']}ms</td>"
                f"<td>{r['throughput_rps']} rps</td>"
                f"<td>{r['error_rate']}</td></tr>"
            )
        lines.append("</table>")

    lines.extend(["</div>", "</body>", "</html>"])
    return "\n".join(lines)


def _to_markdown(data: dict[str, Any]) -> str:
    """Render the report as Markdown."""
    lines = [
        "# 🔍 mcp-radar Report",
        "",
        f"_Generated: {data.get('generated_at', '')}_",
        "",
    ]

    if "scan" in data:
        s = data["scan"]
        lines.extend(
            [
                "## 📡 Scan Results",
                "",
                "| Field | Value |",
                "|-------|-------|",
                f"| Server | {s['server']['name']} v{s['server']['version']} |",
                f"| Transport | {s['server']['transport']} |",
                f"| Tools | {s['counts']['tools']} |",
                f"| Resources | {s['counts']['resources']} |",
                f"| Prompts | {s['counts']['prompts']} |",
                f"| Latency | {s['latency_ms']}ms |",
                f"| Healthy | {'✅' if s['health']['healthy'] else '❌'} |",
                "",
            ]
        )

        if s["health"]["issues"]:
            lines.append("### Issues\n")
            for issue in s["health"]["issues"]:
                lines.append(f"- **{issue['severity'].upper()}**: {issue['message']}")
            lines.append("")

    if "tests" in data:
        t = data["tests"]
        summ = t["summary"]
        lines.extend(
            [
                "## 🧪 Test Results",
                "",
                f"**Total**: {summ['total']} | "
                f"✅ {summ['passed']} | "
                f"❌ {summ['failed']} | "
                f"💥 {summ['errors']} | "
                f"⏭️ {summ['skipped']} | "
                f"Rate: {summ['success_rate']}",
                "",
                "| Name | Type | Status | Duration | Error |",
                "|------|------|--------|----------|-------|",
            ]
        )
        for c in t["cases"]:
            icon = _STATUS_ICONS.get(c["status"], "❓")
            lines.append(
                f"| {c['name']} | {c['type']} | {icon} {c['status']} "
                f"| {c['duration_ms']}ms | {c.get('error') or '-'} |"
            )
        lines.append("")

    if "benchmarks" in data:
        b = data["benchmarks"]
        lines.extend(
            [
                "## ⚡ Benchmark Results",
                "",
                "| Tool | Iters | Mean | P90 | P99 | RPS | Errors |",
                "|------|-------|------|-----|-----|-----|--------|",
            ]
        )
        for r in b["results"]:
            lat = r["latency"]
            lines.append(
                f"| {r['tool']} | {r['iterations']} "
                f"| {lat['mean']}ms | {lat['p90']}ms "
                f"| {lat['p99']}ms | {r['throughput_rps']} "
                f"| {r['error_rate']} |"
            )
        lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_STATUS_ICONS = {
    "passed": "✅",
    "failed": "❌",
    "error": "💥",
    "skipped": "⏭️",
}

_HTML_STYLE = """
* { margin: 0; padding: 0; box-sizing: border-box; }
body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    background: #0d1117; color: #c9d1d9; padding: 2rem;
}
.container { max-width: 960px; margin: 0 auto; }
h1 { color: #58a6ff; margin-bottom: 0.5rem; }
h2 { color: #79c0ff; margin: 1.5rem 0 0.5rem; border-bottom: 1px solid #21262d; padding-bottom: 0.3rem; }
h3 { color: #d2a8ff; margin: 1rem 0 0.3rem; }
.meta { color: #8b949e; margin-bottom: 1rem; }
table { width: 100%; border-collapse: collapse; margin: 0.5rem 0; }
th, td { padding: 0.5rem 0.75rem; text-align: left; border-bottom: 1px solid #21262d; }
th { color: #58a6ff; font-weight: 600; }
ul { margin: 0.5rem 0 0.5rem 1.5rem; }
.badge { padding: 0.1rem 0.4rem; border-radius: 3px; font-size: 0.8em; font-weight: 600; }
.badge.critical { background: #f85149; color: #fff; }
.badge.error { background: #f85149; color: #fff; }
.badge.warning { background: #d29922; color: #000; }
.badge.info { background: #388bfd; color: #fff; }
"""
