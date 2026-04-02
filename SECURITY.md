# Security Policy

## Supported Versions

| Version | Supported          |
|---------|--------------------|
| 0.1.x   | :white_check_mark: |

## Reporting a Vulnerability

If you discover a security vulnerability in mcp-radar, please report it responsibly:

1. **Do NOT** open a public GitHub issue
2. Email the maintainers or use GitHub's private vulnerability reporting feature
3. Include:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Suggested fix (if any)

We will acknowledge receipt within 48 hours and provide a timeline for a fix.

## Security Considerations

mcp-radar is a diagnostic tool that connects to MCP servers. Please be aware:

- **Stdio transport** executes local commands — only connect to trusted servers
- **Network transports** (SSE/HTTP) send requests to remote endpoints — verify the URL
- **Test mode** automatically calls server tools — be cautious with servers that have side effects
- **Reports** may contain server information — review before sharing
