"""MCP client connection manager.

Handles connecting to MCP servers via stdio, SSE, or streamable HTTP transports.
Auto-detects transport type from the server argument.
"""

from __future__ import annotations

import asyncio
import logging
import re
import shlex
import shutil
import sys
import time
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any

from mcp import ClientSession
from mcp.client.sse import sse_client
from mcp.client.stdio import StdioServerParameters, stdio_client
from mcp.client.streamable_http import streamablehttp_client

from mcp_radar.exceptions import ConnectionError, McpRadarError, TimeoutError
from mcp_radar.models import ServerInfo, TransportType

logger = logging.getLogger(__name__)

# Patterns for detecting transport type
_URL_PATTERN = re.compile(r"^https?://", re.IGNORECASE)
_SSE_PATTERN = re.compile(r"/sse/?$", re.IGNORECASE)


def detect_transport(server: str) -> TransportType:
    """Detect the transport type from the server argument.

    Args:
        server: Server argument — a URL (SSE/HTTP) or a command (stdio).

    Returns:
        The detected transport type.
    """
    if _URL_PATTERN.match(server):
        if _SSE_PATTERN.search(server):
            return TransportType.SSE
        return TransportType.HTTP
    return TransportType.STDIO


def parse_stdio_args(server_arg: str) -> tuple[str, list[str]]:
    """Parse a stdio server argument into command and args.

    Supports formats:
        - "uvx some-server"
        - "python -m some_server"
        - "npx @scope/server --flag"

    Args:
        server_arg: The raw server argument string.

    Returns:
        Tuple of (command, args).

    Raises:
        ConnectionError: If the command cannot be found.
    """
    parts = shlex.split(server_arg, posix=(sys.platform != "win32"))
    if not parts:
        raise ConnectionError("Empty server command")

    command = parts[0]
    args = parts[1:]

    # Verify command exists on PATH
    if not shutil.which(command):
        raise ConnectionError(
            f"Command '{command}' not found on PATH. "
            f"Make sure it is installed and accessible."
        )

    return command, args


class McpClient:
    """High-level MCP client that manages connections to MCP servers.

    Usage::

        async with McpClient.connect("uvx some-server") as client:
            info = await client.get_server_info()
            tools = await client.list_tools()
    """

    def __init__(self, session: ClientSession, transport: TransportType) -> None:
        self._session = session
        self._transport = transport

    @property
    def session(self) -> ClientSession:
        """Access the underlying MCP client session."""
        return self._session

    @property
    def transport(self) -> TransportType:
        """The transport type used for this connection."""
        return self._transport

    async def get_server_info(self) -> ServerInfo:
        """Retrieve basic information about the connected MCP server.

        Returns:
            ServerInfo populated from the session's initialization result.
        """
        result = self._session.server_info
        caps = self._session.server_capabilities

        return ServerInfo(
            name=getattr(result, "name", "") or "",
            version=getattr(result, "version", "") or "",
            protocol_version=getattr(self._session, "protocol_version", "") or "",
            capabilities=_capabilities_to_dict(caps) if caps else {},
            transport=self._transport,
        )

    async def list_tools(self) -> list[dict[str, Any]]:
        """List all tools exposed by the server."""
        try:
            result = await self._session.list_tools()
            return [
                {
                    "name": t.name,
                    "description": getattr(t, "description", "") or "",
                    "inputSchema": (t.inputSchema if hasattr(t, "inputSchema") else {}),
                }
                for t in result.tools
            ]
        except Exception as exc:
            logger.warning("Failed to list tools: %s", exc)
            return []

    async def list_resources(self) -> list[dict[str, Any]]:
        """List all resources exposed by the server."""
        try:
            result = await self._session.list_resources()
            return [
                {
                    "uri": str(r.uri),
                    "name": getattr(r, "name", "") or "",
                    "description": getattr(r, "description", "") or "",
                    "mimeType": getattr(r, "mimeType", "") or "",
                }
                for r in result.resources
            ]
        except Exception as exc:
            logger.warning("Failed to list resources: %s", exc)
            return []

    async def list_prompts(self) -> list[dict[str, Any]]:
        """List all prompts exposed by the server."""
        try:
            result = await self._session.list_prompts()
            return [
                {
                    "name": p.name,
                    "description": getattr(p, "description", "") or "",
                    "arguments": [
                        {
                            "name": a.name,
                            "description": getattr(a, "description", "") or "",
                            "required": getattr(a, "required", False),
                        }
                        for a in (getattr(p, "arguments", None) or [])
                    ],
                }
                for p in result.prompts
            ]
        except Exception as exc:
            logger.warning("Failed to list prompts: %s", exc)
            return []

    async def call_tool(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
        timeout: float = 30.0,
    ) -> dict[str, Any]:
        """Call a tool on the MCP server.

        Args:
            name: Tool name.
            arguments: Tool arguments.
            timeout: Maximum seconds to wait.

        Returns:
            Dict with ``content`` and ``isError`` keys.

        Raises:
            TimeoutError: If the call exceeds the timeout.
        """
        try:
            result = await asyncio.wait_for(
                self._session.call_tool(name, arguments or {}),
                timeout=timeout,
            )
            return {
                "content": [
                    {
                        "type": getattr(c, "type", "text"),
                        "text": getattr(c, "text", str(c)),
                    }
                    for c in result.content
                ],
                "isError": getattr(result, "isError", False),
            }
        except asyncio.TimeoutError:
            raise TimeoutError(
                f"Tool '{name}' call timed out after {timeout}s"
            ) from None

    async def read_resource(self, uri: str) -> dict[str, Any]:
        """Read a resource from the MCP server.

        Args:
            uri: Resource URI.

        Returns:
            Dict with resource content.
        """
        result = await self._session.read_resource(uri)
        return {
            "contents": [
                {
                    "uri": str(getattr(c, "uri", uri)),
                    "text": getattr(c, "text", ""),
                    "mimeType": getattr(c, "mimeType", ""),
                }
                for c in result.contents
            ]
        }

    async def get_prompt(
        self, name: str, arguments: dict[str, str] | None = None
    ) -> dict[str, Any]:
        """Retrieve a prompt from the MCP server.

        Args:
            name: Prompt name.
            arguments: Prompt arguments.

        Returns:
            Dict with prompt messages.
        """
        result = await self._session.get_prompt(name, arguments or {})
        return {
            "messages": [
                {
                    "role": getattr(m, "role", "user"),
                    "content": getattr(getattr(m, "content", None), "text", str(m)),
                }
                for m in result.messages
            ]
        }

    @classmethod
    @asynccontextmanager
    async def connect(
        cls,
        server: str,
        timeout: float = 30.0,
        env: dict[str, str] | None = None,
    ) -> AsyncGenerator[McpClient, None]:
        """Connect to an MCP server.

        Args:
            server: Server URL (SSE/HTTP) or command string (stdio).
            timeout: Connection timeout in seconds.
            env: Extra environment variables for stdio transport.

        Yields:
            A connected :class:`McpClient` instance.

        Raises:
            ConnectionError: If the connection fails.
            TimeoutError: If the connection times out.
        """
        transport = detect_transport(server)
        logger.info("Connecting via %s to: %s", transport.value, server)

        start = time.monotonic()

        try:
            async with _open_transport(server, transport, env) as (
                read_stream,
                write_stream,
            ):
                async with ClientSession(read_stream, write_stream) as session:
                    await asyncio.wait_for(session.initialize(), timeout=timeout)
                    elapsed = (time.monotonic() - start) * 1000
                    logger.info(
                        "Connected in %.1fms via %s",
                        elapsed,
                        transport.value,
                    )
                    yield cls(session, transport)

        except TimeoutError:
            raise
        except asyncio.TimeoutError:
            raise TimeoutError(
                f"Connection to '{server}' timed out after {timeout}s"
            ) from None
        except McpRadarError:
            raise
        except Exception as exc:
            raise ConnectionError(f"Failed to connect to '{server}': {exc}") from exc


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


@asynccontextmanager
async def _open_transport(
    server: str,
    transport: TransportType,
    env: dict[str, str] | None,
) -> AsyncGenerator[tuple[Any, Any], None]:
    """Open a transport connection and yield (read_stream, write_stream)."""
    if transport == TransportType.STDIO:
        command, args = parse_stdio_args(server)
        params = StdioServerParameters(command=command, args=args, env=env)
        async with stdio_client(params) as streams:
            yield streams

    elif transport == TransportType.SSE:
        async with sse_client(server) as streams:
            yield streams

    else:  # HTTP
        async with streamablehttp_client(server) as (read_s, write_s, _):
            yield read_s, write_s


def _capabilities_to_dict(caps: Any) -> dict[str, Any]:
    """Convert a server capabilities object to a plain dict."""
    if hasattr(caps, "model_dump"):
        return caps.model_dump(exclude_none=True)
    if hasattr(caps, "__dict__"):
        return {
            k: v
            for k, v in caps.__dict__.items()
            if v is not None and not k.startswith("_")
        }
    return {}
