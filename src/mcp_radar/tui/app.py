"""Textual TUI application for mcp-radar."""

from __future__ import annotations

from typing import Any

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Footer, Header

from mcp_radar.tui.panels import (
    LogPanel,
    PromptsTable,
    ResourcesTable,
    ServerPanel,
    ToolsTable,
)
from mcp_radar.tui.styles import RADAR_CSS


class RadarApp(App):
    """The mcp-radar TUI application.

    Provides an interactive dashboard for scanning, testing, and
    benchmarking MCP servers.
    """

    CSS = RADAR_CSS
    TITLE = "🔍 mcp-radar"
    SUB_TITLE = "MCP Server Diagnostic Toolkit"

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("s", "scan", "Scan"),
        ("t", "test", "Test"),
        ("b", "bench", "Bench"),
        ("r", "refresh", "Refresh"),
    ]

    def __init__(
        self,
        server: str,
        timeout: float = 30.0,
        bench_iterations: int = 10,
        bench_concurrency: int = 1,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self._server = server
        self._timeout = timeout
        self._bench_iterations = bench_iterations
        self._bench_concurrency = bench_concurrency
        self._server_panel = ServerPanel(id="server-panel")
        self._tools_table = ToolsTable(id="tools-panel")
        self._resources_table = ResourcesTable(id="resources-panel")
        self._prompts_table = PromptsTable(id="prompts-panel")
        self._log_panel = LogPanel(id="log-panel")

    def compose(self) -> ComposeResult:
        yield Header()
        yield self._server_panel
        with Horizontal():
            with Vertical():
                yield self._tools_table
                yield self._resources_table
                yield self._prompts_table
            yield self._log_panel
        yield Footer()

    async def on_mount(self) -> None:
        """Auto-scan on mount."""
        self._log_panel.log_info(f"Connecting to {self._server}...")
        self.run_worker(self._do_scan(), name="scan", exclusive=True)

    async def _do_scan(self) -> None:
        """Perform a scan and update panels."""
        from mcp_radar.client import McpClient
        from mcp_radar.scanner import scan

        try:
            async with McpClient.connect(self._server, timeout=self._timeout) as client:
                self._log_panel.log_info("Connected. Scanning...")
                result = await scan(client)

                # Update server panel
                self._server_panel.update_info(
                    {
                        "name": result.server.name,
                        "version": result.server.version,
                        "transport": result.server.transport.value,
                        "tools": len(result.tools),
                        "resources": len(result.resources),
                        "prompts": len(result.prompts),
                    }
                )

                # Update tools table
                self._tools_table.load_tools(
                    [
                        {
                            "name": t.name,
                            "description": t.description,
                            "inputSchema": t.input_schema,
                        }
                        for t in result.tools
                    ]
                )

                # Update resources table
                self._resources_table.load_resources(
                    [
                        {
                            "uri": r.uri,
                            "name": r.name,
                            "mimeType": r.mime_type,
                        }
                        for r in result.resources
                    ]
                )

                # Update prompts table
                self._prompts_table.load_prompts(
                    [
                        {
                            "name": p.name,
                            "description": p.description,
                            "arguments": p.arguments,
                        }
                        for p in result.prompts
                    ]
                )

                # Log issues
                for issue in result.issues:
                    self._log_panel.log_info(
                        f"[{issue.severity.value.upper()}] {issue.message}"
                    )

                self._log_panel.log_response(
                    "Scan complete",
                    f"{len(result.tools)} tools, "
                    f"{len(result.resources)} resources, "
                    f"{len(result.prompts)} prompts "
                    f"({result.latency_ms:.0f}ms)",
                )

        except Exception as exc:
            self._log_panel.log_response("Error", str(exc))

    async def action_scan(self) -> None:
        """Trigger a new scan."""
        self._log_panel.log_info("Re-scanning...")
        self.run_worker(self._do_scan(), name="scan", exclusive=True)

    async def action_test(self) -> None:
        """Run tests."""
        self._log_panel.log_info("Running tests...")
        self.run_worker(self._do_test(), name="test", exclusive=True)

    async def _do_test(self) -> None:
        from mcp_radar.client import McpClient
        from mcp_radar.tester import run_tests

        try:
            async with McpClient.connect(self._server, timeout=self._timeout) as client:
                suite = await run_tests(client)

                for case in suite.cases:
                    icon = {"passed": "✅", "failed": "❌", "error": "💥"}.get(
                        case.status.value, "⏭️"
                    )
                    self._log_panel.log_info(
                        f"{icon} {case.component_type}:{case.name} "
                        f"({case.duration_ms:.0f}ms)"
                    )

                self._log_panel.log_response(
                    "Tests complete",
                    f"{suite.passed}/{suite.total} passed ({suite.success_rate:.0f}%)",
                )

        except Exception as exc:
            self._log_panel.log_response("Error", str(exc))

    async def action_bench(self) -> None:
        """Run benchmarks."""
        self._log_panel.log_info("Running benchmarks...")
        self.run_worker(self._do_bench(), name="bench", exclusive=True)

    async def _do_bench(self) -> None:
        from mcp_radar.benchmarker import run_benchmarks
        from mcp_radar.client import McpClient

        try:
            async with McpClient.connect(self._server, timeout=self._timeout) as client:
                suite = await run_benchmarks(
                    client,
                    iterations=self._bench_iterations,
                    concurrency=self._bench_concurrency,
                )

                for r in suite.results:
                    self._log_panel.log_info(
                        f"⚡ {r.tool_name}: "
                        f"mean={r.latency.mean_ms:.1f}ms "
                        f"p99={r.latency.p99_ms:.1f}ms "
                        f"rps={r.throughput_rps:.1f}"
                    )

                self._log_panel.log_response(
                    "Benchmarks complete",
                    f"{len(suite.results)} tools benchmarked",
                )

        except Exception as exc:
            self._log_panel.log_response("Error", str(exc))

    async def action_refresh(self) -> None:
        """Alias for scan."""
        await self.action_scan()
