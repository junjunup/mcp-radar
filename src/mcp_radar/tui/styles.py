"""TUI styles for mcp-radar Textual app."""

RADAR_CSS = """
Screen {
    background: $surface;
}

#header {
    dock: top;
    height: 3;
    background: $primary;
    color: $text;
    content-align: center middle;
    text-style: bold;
}

#footer {
    dock: bottom;
    height: 1;
    background: $primary-background;
    color: $text-muted;
}

#main-container {
    layout: grid;
    grid-size: 2 2;
    grid-gutter: 1;
    padding: 1;
}

#server-panel {
    row-span: 1;
    column-span: 2;
    height: auto;
    max-height: 8;
    border: solid $primary;
}

#tools-panel {
    border: solid $secondary;
    height: 100%;
}

#log-panel {
    border: solid $accent;
    height: 100%;
}

.panel-title {
    text-style: bold;
    color: $primary;
}

.status-healthy {
    color: $success;
}

.status-unhealthy {
    color: $error;
}

.severity-critical {
    color: $error;
    text-style: bold;
}

.severity-warning {
    color: $warning;
}

.severity-info {
    color: $primary;
}
"""
