# Obsidian MCP Server

A [Model Context Protocol (MCP)](https://modelcontextprotocol.io) server that gives Claude direct access to your Obsidian vault — read, write, search, and navigate notes without leaving your AI assistant.

## Features

- **Read & write notes** — full content with YAML frontmatter
- **Append** to existing notes
- **Move & delete** notes
- **List** all notes and folders
- **Full-text search** with contextual excerpts
- **Tag index** — all tags across the vault with note references
- **Link graph** — outgoing wiki-links and backlinks for any note

## Requirements

- Python 3.10+
- `mcp[cli]` package

```bash
pip install -r requirements.txt
```

## Setup

### Claude Desktop

Add to `%APPDATA%\Claude\claude_desktop_config.json` (Windows) or `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS):

```json
{
  "mcpServers": {
    "obsidian": {
      "command": "python",
      "args": ["/absolute/path/to/server.py"],
      "env": {
        "OBSIDIAN_VAULT_PATH": "/absolute/path/to/your/vault"
      }
    }
  }
}
```

### Claude Code (VSCode / CLI)

Add to `~/.claude/mcp.json`:

```json
{
  "mcpServers": {
    "obsidian": {
      "command": "python",
      "args": ["/absolute/path/to/server.py"],
      "env": {
        "OBSIDIAN_VAULT_PATH": "/absolute/path/to/your/vault"
      }
    }
  }
}
```

Restart Claude Desktop or reload the VSCode window after editing the config.

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `OBSIDIAN_VAULT_PATH` | Yes | Absolute path to your Obsidian vault root |

## Available Tools

| Tool | Description |
|---|---|
| `read_note` | Read content and frontmatter of a note |
| `write_note` | Create or overwrite a note |
| `append_to_note` | Append text to an existing note |
| `delete_note` | Delete a note |
| `move_note` | Move or rename a note |
| `list_notes` | List all `.md` files in the vault or a folder |
| `list_folders` | List subfolders |
| `search_notes` | Full-text search with excerpts |
| `get_tags` | All tags in the vault with note references |
| `get_links` | Outgoing links and backlinks for a note |

All paths are relative to the vault root (e.g. `folder/note.md`).

## Security

All file operations are sandboxed to the vault directory. Path traversal attempts are rejected.

## License

MIT
