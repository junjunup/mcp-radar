# 🔍 mcp-radar

[![PyPI version](https://img.shields.io/pypi/v/mcp-radar.svg)](https://pypi.org/project/mcp-radar/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![CI](https://github.com/junjunup/mcp-radar/actions/workflows/ci.yml/badge.svg)](https://github.com/junjunup/mcp-radar/actions)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

> **MCP 服务器诊断与测试 CLI 工具** — 一条命令搞定扫描、测试和性能基准。

[English](README.md)

---

## ✨ 核心功能

- 🔗 **自动检测传输** — stdio / SSE / HTTP
- 📡 **扫描** — 发现所有 tools、resources、prompts，健康诊断
- 🧪 **测试** — 智能生成参数，自动测试每个组件
- ⚡ **基准** — 延迟（P50/P90/P99）、吞吐量、错误率
- 📊 **报告导出** — HTML / JSON / Markdown 三种格式
- 🐍 **纯 Python** — 无需 Node.js，`pip install` 即用

## 🚀 快速开始

```bash
# 安装
pip install mcp-radar

# 扫描 MCP 服务器（stdio 方式）
mcp-radar scan "uvx mcp-server-fetch"

# 扫描远程服务器（SSE/HTTP）
mcp-radar scan "https://my-server.com/mcp"

# 自动测试所有 tools
mcp-radar test "uvx mcp-server-fetch"

# 性能基准测试
mcp-radar bench "uvx mcp-server-fetch" -n 20 -c 5
```

## 📦 安装

```bash
# 基础安装
pip install mcp-radar

# 带开发工具
pip install mcp-radar[dev]
```

**要求:** Python 3.10+

## 📖 使用方法

### 扫描 — 发现与诊断

```bash
mcp-radar scan "uvx some-mcp-server"
mcp-radar scan "uvx some-mcp-server" --report html -o report.html
```

### 测试 — 自动化功能测试

```bash
mcp-radar test "uvx some-mcp-server"
mcp-radar test "uvx some-mcp-server" --tool-timeout 60
```

### 基准 — 性能测试

```bash
mcp-radar bench "uvx some-mcp-server" -n 50 -c 10
mcp-radar bench "uvx some-mcp-server" --tools fetch
```

## 🏗️ 传输类型自动检测

| 服务器参数 | 检测结果 |
|-----------|---------|
| `uvx some-server` | stdio |
| `python -m my_server` | stdio |
| `http://localhost:8080/sse` | SSE |
| `https://api.example.com/mcp` | Streamable HTTP |

## 🛠️ 开发

```bash
git clone https://github.com/junjunup/mcp-radar.git
cd mcp-radar
make dev          # 安装开发依赖
make test         # 运行测试
make coverage     # 覆盖率检查（≥85%）
make lint         # 代码检查
make audit        # 完整审计
```

## 🤝 贡献

欢迎贡献！请查看 [CONTRIBUTING.md](CONTRIBUTING.md) 了解详情。

## 📄 许可证

[MIT](LICENSE)
