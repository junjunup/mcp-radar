# mcp-radar — Phase 2 架构设计文档

## 项目定位

**一句话描述**: 🔍 A beautiful TUI-based diagnostic & testing toolkit for MCP servers — connect, test, benchmark, all in one command.

**项目名**: `mcp-radar`
- PyPI: ✅ 未占用
- 含义: 像雷达一样全方位扫描你的 MCP Server，发现问题

## 竞品分析

| 工具 | 定位 | 优势 | 不足 |
|------|------|------|------|
| **MCP Inspector** (Anthropic) | Web UI 协议调试 | 官方出品，协议可视化 | Node.js 依赖、无自动化测试、无性能分析、有CVE漏洞史 |
| **mcp-devtools** (PyPI) | Python SDK + CLI | 多传输支持，交互模式 | 无TUI、无性能基准、无报告导出、功能零散 |
| **mcp-scan** (Invariant) | 安全扫描 | prompt injection检测 | 只做安全，不做功能/性能测试 |
| **FastMCP** | 构建框架 | 7.8K⭐，装饰器API | 是"建"MCP的工具，不是"测"MCP的工具 |

**mcp-radar 差异化**:
1. 🖥️ **美观 TUI** — Rich/Textual 打造，README 截图吸睛
2. 🧪 **自动化测试** — 一键测试所有 tools/resources/prompts
3. ⚡ **性能基准** — 延迟、吞吐量、并发测试
4. 📊 **报告导出** — HTML/JSON/Markdown 测试报告
5. 🐍 **纯 Python** — 无 Node.js 依赖，pip install 即用
6. 🔗 **全传输支持** — stdio / SSE / Streamable HTTP

## 核心功能（MoSCoW 优先级）

### Must Have（MVP 必须）

1. **`mcp-radar connect <server>`** — 连接 MCP Server
   - 支持 stdio（本地命令）和 HTTP/SSE（远程 URL）
   - 自动检测传输类型
   - 显示 server info（name, version, capabilities）

2. **`mcp-radar scan <server>`** — 全面扫描诊断
   - 列出所有 tools / resources / prompts
   - 每个 tool 的参数 schema 展示
   - 健康状态检查（连接性、响应时间）
   - TUI 面板实时展示结果

3. **`mcp-radar test <server>`** — 自动化功能测试
   - 自动调用每个 tool（使用智能生成的测试参数）
   - 验证返回格式符合 MCP 规范
   - 错误处理测试（无效参数、超时）
   - 测试结果摘要（✅/❌/⚠️）

4. **TUI 界面** — 美观的终端面板
   - 连接状态面板
   - Tools/Resources/Prompts 列表面板
   - 请求/响应实时日志
   - 测试进度条

### Should Have（重要增强）

5. **`mcp-radar bench <server>`** — 性能基准测试
   - 单次延迟测试
   - 并发压力测试（N 并发 × M 次调用）
   - 延迟分布图（P50/P90/P99）
   - 吞吐量统计

6. **报告导出**
   - `--report json` → JSON 报告
   - `--report html` → 美观 HTML 报告（内嵌 CSS）
   - `--report md` → Markdown 报告

### Could Have（锦上添花）

7. **`mcp-radar watch <server>`** — 实时监控模式（未实现）
   - 持续监控 server 健康状态
   - 连接中断自动告警
   - 响应时间趋势图

### Could Have（锦上添花）

8. **交互式 Tool 调用** — 在 TUI 中手动选择 tool 并填参数调用
9. **配置文件支持** — `mcp-radar.toml` 定义常用 server 和测试用例
10. **CI/CD 集成** — `--ci` 模式输出机器可读格式，失败时非零退出码

### Won't Have（明确不做）

- ❌ 不做 MCP Server 构建/脚手架（FastMCP 已覆盖）
- ❌ 不做安全扫描（mcp-scan 已覆盖）
- ❌ 不做 Web UI（定位是 CLI/TUI 工具）
- ❌ 不做 LLM 集成（纯协议层工具，不调用 AI）

## 技术选型

| 组件 | 选择 | 理由 |
|------|------|------|
| Python 版本 | ≥ 3.10 | match/case + 新类型语法 |
| MCP SDK | `mcp` (官方 Python SDK) | 标准协议实现 |
| TUI 框架 | `textual` | 现代 TUI，支持复杂布局，Textualize 团队维护 |
| Rich 输出 | `rich` | 美观的终端输出，Textual 的基础 |
| CLI 框架 | `click` | 成熟稳定，广泛使用 |
| 异步 | `asyncio` | MCP SDK 原生异步 |
| HTTP | `httpx` | 现代异步 HTTP 客户端 |
| 测试 | `pytest` + `pytest-asyncio` | 标准测试框架 |
| Lint | `ruff` | 极快的 linter/formatter |

### 依赖分层

```toml
[project]
dependencies = [
    "mcp>=1.0",
    "textual>=3.0",
    "rich>=13.0",
    "click>=8.0",
    "httpx>=0.27",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.24",
    "pytest-cov>=5.0",
    "ruff>=0.8",
    "mypy>=1.10",
    "pre-commit>=3.0",
    "bandit>=1.7",
    "pip-audit>=2.7",
]
```

## 项目结构

```
mcp-radar/
├── src/mcp_radar/
│   ├── __init__.py           # 版本 + 公共 API
│   ├── cli.py                # Click CLI 入口
│   ├── client.py             # MCP 客户端封装（连接管理）
│   ├── scanner.py            # scan 命令核心（发现 tools/resources/prompts）
│   ├── tester.py             # test 命令核心（自动化测试引擎）
│   ├── benchmarker.py        # bench 命令核心（性能基准）
│   ├── reporter.py           # 报告生成（JSON/HTML/Markdown）
│   ├── tui/
│   │   ├── __init__.py
│   │   ├── app.py            # Textual App 主入口
│   │   ├── panels.py         # TUI 面板组件
│   │   └── styles.py         # TUI 样式
│   ├── models.py             # Pydantic 数据模型
│   └── exceptions.py         # 自定义异常体系
├── tests/
│   ├── conftest.py           # 共享 fixtures（mock MCP server）
│   ├── test_client.py
│   ├── test_scanner.py
│   ├── test_tester.py
│   ├── test_benchmarker.py
│   ├── test_reporter.py
│   └── test_cli.py
├── pyproject.toml
├── Makefile
├── README.md
├── README_CN.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
├── CHANGELOG.md
├── LICENSE
├── .pre-commit-config.yaml
├── .github/
│   ├── workflows/ci.yml
│   ├── workflows/release.yml
│   ├── dependabot.yml
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.yml
│   │   └── feature_request.yml
│   └── PULL_REQUEST_TEMPLATE.md
└── .gitignore
```

## 异常体系

```python
class McpRadarError(Exception):
    """Base exception for mcp-radar."""

class ConnectionError(McpRadarError):
    """Failed to connect to MCP server."""

class TransportError(McpRadarError):
    """Transport layer error (stdio/SSE/HTTP)."""

class TestError(McpRadarError):
    """Test execution error."""

class BenchmarkError(McpRadarError):
    """Benchmark execution error."""

class ReportError(McpRadarError):
    """Report generation error."""

class TimeoutError(McpRadarError):
    """Operation timed out."""
```

## 版本管理

- 初始版本: `0.1.0`
- 遵循 Semantic Versioning
- `__version__` 在 `__init__.py` 中定义
- Release 流程: git tag → GitHub Actions → 自动发布 PyPI

## README 结构设计

```markdown
# 🔍 mcp-radar

> A beautiful TUI-based diagnostic & testing toolkit for MCP servers

[Badges: PyPI | License | CI | Coverage | Python Version]

[Screenshot: TUI 主界面截图 — 最吸睛的部分]

## ✨ Features
- 🔗 Connect to any MCP server (stdio / SSE / HTTP)
- 🧪 Auto-test all tools, resources, and prompts
- ⚡ Benchmark performance (latency, throughput, P99)
- 🖥️ Beautiful TUI dashboard
- 📊 Export reports (HTML / JSON / Markdown)
- 🚀 Zero config — just point and scan

## 🚀 Quick Start (30 seconds)
pip install mcp-radar
mcp-radar scan uvx some-mcp-server
mcp-radar test uvx some-mcp-server

## 📦 Installation
## 📖 Usage (CLI + Python API)
## 🏗️ How It Works (架构图)
## ⚙️ Configuration
## 🤝 Contributing
## 📄 License
```

## 开发计划（Phase 3 预览）

| 步骤 | 模块 | 预计工作量 |
|------|------|-----------|
| 1 | 项目骨架 + pyproject.toml + CI | 30 min |
| 2 | exceptions.py + models.py | 20 min |
| 3 | client.py（MCP 连接管理） | 1 hour |
| 4 | scanner.py（扫描发现） | 1 hour |
| 5 | tester.py（自动化测试） | 1.5 hours |
| 6 | benchmarker.py（性能基准） | 1 hour |
| 7 | cli.py（Click CLI） | 30 min |
| 8 | tui/（Textual 界面） | 2 hours |
| 9 | reporter.py（报告导出） | 1 hour |
| 10 | tests/（测试，覆盖率≥85%） | 2 hours |
| 11 | README.md + README_CN.md | 1 hour |
| 12 | GitHub 配置文件 | 30 min |
