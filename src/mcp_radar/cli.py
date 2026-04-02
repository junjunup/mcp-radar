"""CLI entry point for mcp-radar."""

from __future__ import annotations

import asyncio
import logging
import sys

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from mcp_radar import __version__
from mcp_radar.exceptions import McpRadarError
from mcp_radar.models import BenchmarkSuite, TestStatus, TestSuite

console = Console()
err_console = Console(stderr=True)


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.WARNING
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


# ---------------------------------------------------------------------------
# Main group
# ---------------------------------------------------------------------------


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(__version__, prog_name="mcp-radar")
@click.option("-v", "--verbose", is_flag=True, help="Enable debug logging.")
@click.pass_context
def main(ctx: click.Context, verbose: bool) -> None:
    """🔍 mcp-radar — diagnostic & testing toolkit for MCP servers."""
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose
    _setup_logging(verbose)


# ---------------------------------------------------------------------------
# scan
# ---------------------------------------------------------------------------


@main.command()
@click.argument("server")
@click.option(
    "--timeout", "-t", default=30.0, type=float, help="Connection timeout (seconds)."
)
@click.option(
    "--report",
    "-r",
    type=click.Choice(["json", "html", "md"]),
    help="Export report in the given format.",
)
@click.option("--output", "-o", type=click.Path(), help="Report output path.")
@click.pass_context
def scan(
    ctx: click.Context,
    server: str,
    timeout: float,
    report: str | None,
    output: str | None,
) -> None:
    """Scan an MCP server — discover tools, resources, and prompts."""
    asyncio.run(_scan_async(server, timeout, report, output))


async def _scan_async(
    server: str,
    timeout: float,
    report_fmt: str | None,
    output: str | None,
) -> None:
    from mcp_radar.client import McpClient
    from mcp_radar.reporter import generate_report
    from mcp_radar.scanner import format_scan_summary
    from mcp_radar.scanner import scan as do_scan

    with console.status("[bold cyan]Connecting...", spinner="dots"):
        try:
            async with McpClient.connect(server, timeout=timeout) as client:
                result = await do_scan(client)
        except McpRadarError as exc:
            err_console.print(f"[bold red]Error:[/] {exc}")
            sys.exit(1)

    # Display results
    summary = format_scan_summary(result)
    _render_scan(summary)

    # Export report
    if report_fmt:
        content = generate_report(
            scan_result=result, fmt=report_fmt, output_path=output
        )
        if not output:
            console.print(content)


def _render_scan(summary: dict) -> None:
    """Render scan results as Rich panels."""
    srv = summary["server"]
    counts = summary["counts"]

    # Server info panel
    info_text = Text()
    info_text.append("Name: ", style="bold")
    info_text.append(f"{srv['name']} v{srv['version']}\n")
    info_text.append("Transport: ", style="bold")
    info_text.append(f"{srv['transport']}\n")
    info_text.append("Latency: ", style="bold")
    info_text.append(f"{summary['latency_ms']}ms\n")

    healthy = summary["health"]["healthy"]
    info_text.append("Health: ", style="bold")
    info_text.append(
        "✅ Healthy" if healthy else "❌ Issues found",
        style="green" if healthy else "red",
    )

    console.print(Panel(info_text, title="📡 Server Info", border_style="cyan"))

    # Counts
    console.print(
        f"\n  🔧 Tools: [bold]{counts['tools']}[/]  "
        f"📄 Resources: [bold]{counts['resources']}[/]  "
        f"💬 Prompts: [bold]{counts['prompts']}[/]\n"
    )

    # Tools table
    if summary["tools"]:
        table = Table(title="🔧 Tools", show_lines=True)
        table.add_column("Name", style="cyan", no_wrap=True)
        table.add_column("Description", style="white")
        for t in summary["tools"]:
            table.add_row(t["name"], t["description"] or "-")
        console.print(table)

    # Resources table
    if summary["resources"]:
        table = Table(title="📄 Resources", show_lines=True)
        table.add_column("URI", style="cyan")
        table.add_column("Name", style="white")
        table.add_column("MIME", style="dim")
        for r in summary["resources"]:
            table.add_row(r["uri"], r["name"] or "-", r["mimeType"] or "-")
        console.print(table)

    # Prompts table
    if summary["prompts"]:
        table = Table(title="💬 Prompts", show_lines=True)
        table.add_column("Name", style="cyan")
        table.add_column("Description", style="white")
        for p in summary["prompts"]:
            table.add_row(p["name"], p["description"] or "-")
        console.print(table)

    # Issues
    issues = summary["health"]["issues"]
    if issues:
        console.print("\n[bold yellow]⚠️  Issues Found:[/]")
        for issue in issues:
            sev = issue["severity"].upper()
            style = {"CRITICAL": "red", "ERROR": "red", "WARNING": "yellow"}.get(
                sev, "blue"
            )
            console.print(f"  [{style}]{sev}[/] {issue['message']}")


# ---------------------------------------------------------------------------
# test
# ---------------------------------------------------------------------------


@main.command()
@click.argument("server")
@click.option("--timeout", "-t", default=30.0, type=float, help="Connection timeout.")
@click.option("--tool-timeout", default=30.0, type=float, help="Per-tool call timeout.")
@click.option("--report", "-r", type=click.Choice(["json", "html", "md"]))
@click.option("--output", "-o", type=click.Path())
@click.pass_context
def test(
    ctx: click.Context,
    server: str,
    timeout: float,
    tool_timeout: float,
    report: str | None,
    output: str | None,
) -> None:
    """Test an MCP server — auto-test all tools, resources, and prompts."""
    asyncio.run(_test_async(server, timeout, tool_timeout, report, output))


async def _test_async(
    server: str,
    timeout: float,
    tool_timeout: float,
    report_fmt: str | None,
    output: str | None,
) -> None:
    from mcp_radar.client import McpClient
    from mcp_radar.reporter import generate_report
    from mcp_radar.tester import run_tests

    with console.status("[bold cyan]Connecting & testing...", spinner="dots"):
        try:
            async with McpClient.connect(server, timeout=timeout) as client:
                suite = await run_tests(client, timeout_per_tool=tool_timeout)
        except McpRadarError as exc:
            err_console.print(f"[bold red]Error:[/] {exc}")
            sys.exit(1)

    _render_tests(suite)

    if report_fmt:
        content = generate_report(test_suite=suite, fmt=report_fmt, output_path=output)
        if not output:
            console.print(content)


def _render_tests(suite: TestSuite) -> None:
    """Render test results."""
    # Summary
    total = suite.total
    console.print(
        Panel(
            f"Total: [bold]{total}[/]  "
            f"✅ [green]{suite.passed}[/]  "
            f"❌ [red]{suite.failed}[/]  "
            f"💥 [red]{suite.errors}[/]  "
            f"⏭️  [dim]{suite.skipped}[/]  "
            f"Rate: [bold]{suite.success_rate:.1f}%[/]  "
            f"Duration: [dim]{suite.total_duration_ms:.0f}ms[/]",
            title="🧪 Test Results",
            border_style="green" if suite.failed == 0 and suite.errors == 0 else "red",
        )
    )

    # Details table
    table = Table(show_lines=True)
    table.add_column("Status", width=3, justify="center")
    table.add_column("Name", style="cyan")
    table.add_column("Type", style="dim")
    table.add_column("Duration", justify="right")
    table.add_column("Error", style="red")

    status_icons = {
        TestStatus.PASSED: "✅",
        TestStatus.FAILED: "❌",
        TestStatus.ERROR: "💥",
        TestStatus.SKIPPED: "⏭️",
    }

    for c in suite.cases:
        table.add_row(
            status_icons.get(c.status, "❓"),
            c.name,
            c.component_type,
            f"{c.duration_ms:.0f}ms",
            c.error_message or "",
        )

    console.print(table)


# ---------------------------------------------------------------------------
# bench
# ---------------------------------------------------------------------------


@main.command()
@click.argument("server")
@click.option("--timeout", "-t", default=30.0, type=float, help="Connection timeout.")
@click.option(
    "--iterations", "-n", default=10, type=click.IntRange(min=1), help="Calls per tool."
)
@click.option(
    "--concurrency",
    "-c",
    default=1,
    type=click.IntRange(min=1),
    help="Concurrent calls.",
)
@click.option("--tools", multiple=True, help="Specific tool names to benchmark.")
@click.option("--report", "-r", type=click.Choice(["json", "html", "md"]))
@click.option("--output", "-o", type=click.Path())
@click.pass_context
def bench(
    ctx: click.Context,
    server: str,
    timeout: float,
    iterations: int,
    concurrency: int,
    tools: tuple[str, ...],
    report: str | None,
    output: str | None,
) -> None:
    """Benchmark an MCP server — measure latency and throughput."""
    asyncio.run(
        _bench_async(server, timeout, iterations, concurrency, tools, report, output)
    )


async def _bench_async(
    server: str,
    timeout: float,
    iterations: int,
    concurrency: int,
    tool_names: tuple[str, ...],
    report_fmt: str | None,
    output: str | None,
) -> None:
    from mcp_radar.benchmarker import run_benchmarks
    from mcp_radar.client import McpClient
    from mcp_radar.reporter import generate_report

    with console.status("[bold cyan]Connecting & benchmarking...", spinner="dots"):
        try:
            async with McpClient.connect(server, timeout=timeout) as client:
                suite = await run_benchmarks(
                    client,
                    iterations=iterations,
                    concurrency=concurrency,
                    tool_names=list(tool_names) if tool_names else None,
                )
        except McpRadarError as exc:
            err_console.print(f"[bold red]Error:[/] {exc}")
            sys.exit(1)

    _render_benchmarks(suite)

    if report_fmt:
        content = generate_report(
            benchmark_suite=suite, fmt=report_fmt, output_path=output
        )
        if not output:
            console.print(content)


def _render_benchmarks(suite: BenchmarkSuite) -> None:
    """Render benchmark results."""
    table = Table(title="⚡ Benchmark Results", show_lines=True)
    table.add_column("Tool", style="cyan")
    table.add_column("Iters", justify="right")
    table.add_column("Min", justify="right", style="green")
    table.add_column("Mean", justify="right", style="yellow")
    table.add_column("P90", justify="right", style="yellow")
    table.add_column("P99", justify="right", style="red")
    table.add_column("Max", justify="right", style="red")
    table.add_column("RPS", justify="right", style="bold")
    table.add_column("Errors", justify="right")

    for r in suite.results:
        error_style = "red" if r.error_count > 0 else "green"
        table.add_row(
            r.tool_name,
            str(r.iterations),
            f"{r.latency.min_ms:.1f}ms",
            f"{r.latency.mean_ms:.1f}ms",
            f"{r.latency.p90_ms:.1f}ms",
            f"{r.latency.p99_ms:.1f}ms",
            f"{r.latency.max_ms:.1f}ms",
            f"{r.throughput_rps:.1f}",
            f"[{error_style}]{r.error_count}[/]",
        )

    console.print(table)
    console.print(f"\n  Total duration: [bold]{suite.total_duration_ms:.0f}ms[/]")


# ---------------------------------------------------------------------------
# tui
# ---------------------------------------------------------------------------


@main.command()
@click.argument("server")
@click.option(
    "--timeout", "-t", default=30.0, type=float, help="Connection timeout (seconds)."
)
@click.pass_context
def tui(ctx: click.Context, server: str, timeout: float) -> None:
    """Launch the interactive TUI dashboard for an MCP server."""
    try:
        from mcp_radar.tui.app import RadarApp
    except ImportError:
        err_console.print(
            "[bold red]Error:[/] TUI requires the 'textual' package.\n"
            "Install it with: [bold]pip install mcp-radar[tui][/]"
        )
        sys.exit(1)

    app = RadarApp(server=server, timeout=timeout)
    app.run()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    main()
