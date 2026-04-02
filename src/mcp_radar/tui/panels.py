"""TUI panel widgets for mcp-radar."""

from __future__ import annotations

from rich.text import Text
from textual.widgets import DataTable, RichLog, Static


class ServerPanel(Static):
    """Displays server connection info."""

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._info: dict = {}

    def update_info(self, info: dict) -> None:
        """Update the panel with server information."""
        self._info = info
        text = Text()
        text.append("📡 Server: ", style="bold cyan")
        text.append(f"{info.get('name', '?')} v{info.get('version', '?')}\n")
        text.append("🔗 Transport: ", style="bold cyan")
        text.append(f"{info.get('transport', '?')}\n")
        text.append("📊 ", style="bold cyan")
        text.append(
            f"Tools: {info.get('tools', 0)}  "
            f"Resources: {info.get('resources', 0)}  "
            f"Prompts: {info.get('prompts', 0)}"
        )
        self.update(text)


class ToolsTable(DataTable):
    """Displays discovered tools in a table."""

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)

    def on_mount(self) -> None:
        self.add_columns("Name", "Description", "Parameters")
        self.cursor_type = "row"

    def load_tools(self, tools: list[dict]) -> None:
        """Populate the table with tool data."""
        self.clear()
        for tool in tools:
            params = ", ".join(tool.get("inputSchema", {}).get("properties", {}).keys())
            self.add_row(
                tool.get("name", ""),
                (tool.get("description", "") or "-")[:60],
                params or "-",
            )


class ResourcesTable(DataTable):
    """Displays discovered resources in a table."""

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)

    def on_mount(self) -> None:
        self.add_columns("URI", "Name", "MIME Type")
        self.cursor_type = "row"

    def load_resources(self, resources: list[dict]) -> None:
        """Populate the table with resource data."""
        self.clear()
        for res in resources:
            self.add_row(
                res.get("uri", ""),
                res.get("name", "") or "-",
                res.get("mimeType", "") or "-",
            )


class PromptsTable(DataTable):
    """Displays discovered prompts in a table."""

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)

    def on_mount(self) -> None:
        self.add_columns("Name", "Description", "Arguments")
        self.cursor_type = "row"

    def load_prompts(self, prompts: list[dict]) -> None:
        """Populate the table with prompt data."""
        self.clear()
        for prompt in prompts:
            arg_names = ", ".join(
                a.get("name", "") for a in prompt.get("arguments", [])
            )
            self.add_row(
                prompt.get("name", ""),
                (prompt.get("description", "") or "-")[:60],
                arg_names or "-",
            )


class LogPanel(RichLog):
    """Scrollable log panel for request/response display."""

    def __init__(self, **kwargs) -> None:
        super().__init__(highlight=True, markup=True, **kwargs)

    def log_request(self, method: str, params: str = "") -> None:
        """Log an outgoing request."""
        self.write(f"[bold cyan]→ {method}[/] {params}")

    def log_response(self, status: str, detail: str = "") -> None:
        """Log an incoming response."""
        if "error" in status.lower():
            self.write(f"[bold red]← {status}[/] {detail}")
        else:
            self.write(f"[bold green]← {status}[/] {detail}")

    def log_info(self, message: str) -> None:
        """Log an informational message."""
        self.write(f"[dim]{message}[/]")
