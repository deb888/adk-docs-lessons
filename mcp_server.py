"""Tiny MCP server for lesson 8 (08-mcp-tools.ipynb).

Two tools, backed by a small JSON file in this folder:
- add_note(text): save a short note.
- list_notes(): list all saved notes.

Run by the notebook through McpToolset over stdio. Nothing here needs
a network connection or an API key.
"""

import json
import os

from mcp.server.mcpserver import MCPServer

mcp = MCPServer("notes")
NOTES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "notes.json")


def _load_notes():
    if not os.path.exists(NOTES_FILE):
        return []
    with open(NOTES_FILE) as f:
        return json.load(f)


def _save_notes(notes):
    with open(NOTES_FILE, "w") as f:
        json.dump(notes, f)


@mcp.tool()
def add_note(text: str) -> str:
    """Save a short note."""
    notes = _load_notes()
    notes.append(text)
    _save_notes(notes)
    return f"Saved note {len(notes)}: {text}"


@mcp.tool()
def list_notes() -> str:
    """List all saved notes."""
    notes = _load_notes()
    if not notes:
        return "No notes yet."
    return "\n".join(f"{i + 1}. {n}" for i, n in enumerate(notes))


if __name__ == "__main__":
    mcp.run()
