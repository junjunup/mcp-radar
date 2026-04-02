"""Tests for mcp_radar.reporter module."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from mcp_radar.exceptions import ReportError
from mcp_radar.reporter import generate_report


class TestGenerateReport:
    def test_json_scan(self, sample_scan_result):
        content = generate_report(scan_result=sample_scan_result, fmt="json")
        data = json.loads(content)
        assert "scan" in data
        assert data["scan"]["server"]["name"] == "test-server"

    def test_json_tests(self, sample_test_suite):
        content = generate_report(test_suite=sample_test_suite, fmt="json")
        data = json.loads(content)
        assert "tests" in data
        assert data["tests"]["summary"]["total"] == 3

    def test_json_benchmarks(self, sample_benchmark_suite):
        content = generate_report(benchmark_suite=sample_benchmark_suite, fmt="json")
        data = json.loads(content)
        assert "benchmarks" in data
        assert len(data["benchmarks"]["results"]) == 1

    def test_html_output(self, sample_scan_result, sample_test_suite):
        content = generate_report(
            scan_result=sample_scan_result,
            test_suite=sample_test_suite,
            fmt="html",
        )
        assert "<!DOCTYPE html>" in content
        assert "mcp-radar" in content
        assert "test-server" in content

    def test_markdown_output(self, sample_scan_result):
        content = generate_report(scan_result=sample_scan_result, fmt="md")
        assert "# 🔍 mcp-radar Report" in content
        assert "test-server" in content

    def test_markdown_alias(self, sample_scan_result):
        content = generate_report(scan_result=sample_scan_result, fmt="markdown")
        assert "# 🔍 mcp-radar Report" in content

    def test_unsupported_format(self, sample_scan_result):
        with pytest.raises(ReportError, match="Unsupported"):
            generate_report(scan_result=sample_scan_result, fmt="xml")

    def test_write_to_file(self, sample_scan_result):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            path = f.name

        generate_report(
            scan_result=sample_scan_result,
            fmt="json",
            output_path=path,
        )

        content = Path(path).read_text(encoding="utf-8")
        data = json.loads(content)
        assert data["scan"]["server"]["name"] == "test-server"
        Path(path).unlink()

    def test_all_sections(
        self, sample_scan_result, sample_test_suite, sample_benchmark_suite
    ):
        content = generate_report(
            scan_result=sample_scan_result,
            test_suite=sample_test_suite,
            benchmark_suite=sample_benchmark_suite,
            fmt="json",
        )
        data = json.loads(content)
        assert "scan" in data
        assert "tests" in data
        assert "benchmarks" in data
        assert "generated_at" in data

    def test_html_issues(self, sample_scan_result):
        from mcp_radar.models import Issue, Severity

        sample_scan_result.issues = [
            Issue(
                severity=Severity.WARNING,
                message="Test warning",
                component="tool:test",
            )
        ]
        content = generate_report(scan_result=sample_scan_result, fmt="html")
        assert "WARNING" in content
        assert "Test warning" in content

    def test_html_benchmark_section(self, sample_benchmark_suite):
        content = generate_report(benchmark_suite=sample_benchmark_suite, fmt="html")
        assert "Benchmark Results" in content
        assert "echo" in content

    def test_markdown_tests(self, sample_test_suite):
        content = generate_report(test_suite=sample_test_suite, fmt="md")
        assert "Test Results" in content
        assert "echo" in content

    def test_markdown_benchmarks(self, sample_benchmark_suite):
        content = generate_report(benchmark_suite=sample_benchmark_suite, fmt="md")
        assert "Benchmark Results" in content
