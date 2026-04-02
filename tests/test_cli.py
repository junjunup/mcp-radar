"""Tests for mcp_radar.cli module."""

from __future__ import annotations

from click.testing import CliRunner

from mcp_radar.cli import _render_benchmarks, _render_scan, _render_tests, main


class TestCLI:
    def test_version(self):
        runner = CliRunner()
        result = runner.invoke(main, ["--version"])
        assert result.exit_code == 0
        assert "0.1.0" in result.output

    def test_help(self):
        runner = CliRunner()
        result = runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "mcp-radar" in result.output

    def test_scan_help(self):
        runner = CliRunner()
        result = runner.invoke(main, ["scan", "--help"])
        assert result.exit_code == 0
        assert "SERVER" in result.output

    def test_test_help(self):
        runner = CliRunner()
        result = runner.invoke(main, ["test", "--help"])
        assert result.exit_code == 0
        assert "SERVER" in result.output

    def test_bench_help(self):
        runner = CliRunner()
        result = runner.invoke(main, ["bench", "--help"])
        assert result.exit_code == 0
        assert "SERVER" in result.output
        assert "--iterations" in result.output
        assert "--concurrency" in result.output

    def test_verbose_flag(self):
        runner = CliRunner()
        result = runner.invoke(main, ["-v", "--help"])
        assert result.exit_code == 0

    def test_tui_help(self):
        runner = CliRunner()
        result = runner.invoke(main, ["tui", "--help"])
        assert result.exit_code == 0
        assert "SERVER" in result.output
        assert "TUI" in result.output or "tui" in result.output.lower()


class TestCLIModels:
    """Test data model properties used in CLI rendering."""

    def test_test_suite_properties(self, sample_test_suite):
        assert sample_test_suite.total == 3
        assert sample_test_suite.passed == 2
        assert sample_test_suite.errors == 1
        assert sample_test_suite.failed == 0
        assert sample_test_suite.skipped == 0
        assert 60 < sample_test_suite.success_rate < 70

    def test_empty_test_suite_rate(self):
        from mcp_radar.models import TestSuite

        suite = TestSuite()
        assert suite.success_rate == 0.0


class TestRenderScan:
    """Test the scan rendering function."""

    def test_render_scan_basic(self, capsys, sample_scan_result):
        from mcp_radar.scanner import format_scan_summary

        summary = format_scan_summary(sample_scan_result)
        _render_scan(summary)
        # Just verify it doesn't crash — output goes to Rich console

    def test_render_scan_with_issues(self, sample_scan_result):
        from mcp_radar.models import Issue, Severity
        from mcp_radar.scanner import format_scan_summary

        sample_scan_result.issues = [
            Issue(
                severity=Severity.WARNING, message="test warning", component="tool:x"
            ),
            Issue(severity=Severity.CRITICAL, message="critical!", component="server"),
            Issue(severity=Severity.INFO, message="info msg", component="server"),
        ]
        sample_scan_result.healthy = False
        summary = format_scan_summary(sample_scan_result)
        _render_scan(summary)

    def test_render_scan_empty(self):
        summary = {
            "server": {
                "name": "",
                "version": "",
                "transport": "stdio",
                "capabilities": {},
            },
            "counts": {"tools": 0, "resources": 0, "prompts": 0},
            "tools": [],
            "resources": [],
            "prompts": [],
            "health": {"healthy": True, "issues": []},
            "latency_ms": 0.0,
        }
        _render_scan(summary)


class TestRenderTests:
    """Test the test rendering function."""

    def test_render_tests(self, sample_test_suite):
        _render_tests(sample_test_suite)

    def test_render_tests_all_pass(self):
        from mcp_radar.models import TestCase, TestStatus, TestSuite

        suite = TestSuite(
            cases=[
                TestCase(
                    name="a",
                    component_type="tool",
                    status=TestStatus.PASSED,
                    duration_ms=5,
                ),
            ],
            total_duration_ms=5,
        )
        _render_tests(suite)


class TestRenderBenchmarks:
    """Test the benchmark rendering function."""

    def test_render_benchmarks(self, sample_benchmark_suite):
        _render_benchmarks(sample_benchmark_suite)


class TestScanCommand:
    """Test scan command with mocked connection."""

    def test_scan_connection_error(self):
        runner = CliRunner()
        # This will fail because server doesn't exist, but exercises the CLI path
        result = runner.invoke(main, ["scan", "nonexistent_server_xyz_456"])
        # Should exit with error
        assert result.exit_code != 0 or "Error" in (result.output or "")

    def test_test_connection_error(self):
        runner = CliRunner()
        result = runner.invoke(main, ["test", "nonexistent_server_xyz_456"])
        assert result.exit_code != 0 or "Error" in (result.output or "")

    def test_bench_connection_error(self):
        runner = CliRunner()
        result = runner.invoke(main, ["bench", "nonexistent_server_xyz_456"])
        assert result.exit_code != 0 or "Error" in (result.output or "")
