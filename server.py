#!/usr/bin/env python3
"""MCP server for Obsidian vault integration."""

import json
import os
import sys
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

VAULT_PATH = os.environ.get("OBSIDIAN_VAULT_PATH", "")

if not VAULT_PATH:
    sys.stderr.write("Error: OBSIDIAN_VAULT_PATH environment variable is required\n")
    sys.exit(1)

VAULT = Path(VAULT_PATH)

mcp = FastMCP("obsidian-mcp")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _resolve(note_path: str) -> Path:
    full = (VAULT / note_path).resolve()
    if not str(full).startswith(str(VAULT.resolve())):
        raise ValueError("Path traversal detected")
    return full


def _rel(full: Path) -> str:
    return full.relative_to(VAULT).as_posix()


def _parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Split YAML frontmatter from body. Returns (frontmatter_dict, body)."""
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    fm_text = text[3:end].strip()
    body = text[end + 4:].lstrip("\n")
    fm: dict[str, Any] = {}
    for line in fm_text.splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            fm[k.strip()] = v.strip()
    return fm, body


def _fmt(data: Any) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False)


# ── Tools ─────────────────────────────────────────────────────────────────────

@mcp.tool()
def read_note(path: str) -> str:
    """Read the content and frontmatter of an Obsidian note.

    path: relative path from vault root, e.g. 'folder/note.md'
    """
    full = _resolve(path)
    text = full.read_text(encoding="utf-8")
    return text


@mcp.tool()
def write_note(path: str, content: str) -> str:
    """Create or overwrite an Obsidian note. Creates parent folders automatically.

    path: relative path, e.g. 'folder/note.md'
    content: full markdown content (include ---frontmatter--- if needed)
    """
    full = _resolve(path)
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(content, encoding="utf-8")
    return f"Note written: {path}"


@mcp.tool()
def append_to_note(path: str, content: str) -> str:
    """Append text to the end of an existing Obsidian note.

    path: relative path to the note
    content: text to append
    """
    full = _resolve(path)
    existing = full.read_text(encoding="utf-8")
    separator = "\n" if existing.endswith("\n") else "\n\n"
    full.write_text(existing + separator + content, encoding="utf-8")
    return f"Appended to: {path}"


@mcp.tool()
def delete_note(path: str) -> str:
    """Delete an Obsidian note.

    path: relative path to the note
    """
    full = _resolve(path)
    full.unlink()
    return f"Deleted: {path}"


@mcp.tool()
def move_note(from_path: str, to_path: str) -> str:
    """Move or rename an Obsidian note.

    from_path: current relative path
    to_path: new relative path
    """
    src = _resolve(from_path)
    dst = _resolve(to_path)
    dst.parent.mkdir(parents=True, exist_ok=True)
    src.rename(dst)
    return f"Moved: {from_path} → {to_path}"


@mcp.tool()
def list_notes(folder: str = "") -> str:
    """List all markdown notes in the vault or a specific subfolder.

    folder: optional relative folder path to restrict listing
    """
    base = _resolve(folder) if folder else VAULT
    notes = sorted(
        _rel(p)
        for p in base.rglob("*.md")
        if ".obsidian" not in p.parts
    )
    return "\n".join(notes) if notes else "No notes found."


@mcp.tool()
def list_folders(folder: str = "") -> str:
    """List all subfolders in the vault or a specific folder.

    folder: optional relative folder path
    """
    base = _resolve(folder) if folder else VAULT
    folders = sorted(
        _rel(p)
        for p in base.iterdir()
        if p.is_dir() and not p.name.startswith(".")
    )
    return "\n".join(folders) if folders else "No subfolders found."


@mcp.tool()
def search_notes(query: str, folder: str = "") -> str:
    """Search notes by text content. Returns matching notes with excerpts.

    query: text to search for (case-insensitive)
    folder: optional folder to restrict search
    """
    base = _resolve(folder) if folder else VAULT
    results = []
    lower_q = query.lower()

    for p in sorted(base.rglob("*.md")):
        if ".obsidian" in p.parts:
            continue
        try:
            text = p.read_text(encoding="utf-8")
            lower_text = text.lower()
            if lower_q in lower_text:
                idx = lower_text.index(lower_q)
                start = max(0, idx - 80)
                end = min(len(text), idx + len(query) + 80)
                prefix = "..." if start > 0 else ""
                suffix = "..." if end < len(text) else ""
                excerpt = prefix + text[start:end].replace("\n", " ") + suffix
                results.append(f"**{_rel(p)}**\n{excerpt}")
        except Exception:
            continue

    if not results:
        return f'No results for: "{query}"'
    return f"Found {len(results)} result(s):\n\n" + "\n\n---\n\n".join(results)


@mcp.tool()
def get_tags() -> str:
    """Get all tags in the vault with the notes they appear in."""
    tag_map: dict[str, list[str]] = {}

    for p in VAULT.rglob("*.md"):
        if ".obsidian" in p.parts:
            continue
        try:
            text = p.read_text(encoding="utf-8")
            fm, body = _parse_frontmatter(text)
            note_path = _rel(p)
            tags: list[str] = []

            raw_tags = fm.get("tags", "")
            if isinstance(raw_tags, str) and raw_tags:
                tags.extend(t.strip().strip("[]").strip() for t in raw_tags.split(","))

            import re
            inline = re.findall(r"#([a-zA-Z0-9_/\-]+)", body)
            tags.extend(inline)

            for tag in tags:
                tag = tag.strip()
                if tag:
                    tag_map.setdefault(tag, []).append(note_path)
        except Exception:
            continue

    if not tag_map:
        return "No tags found."

    lines = []
    for tag in sorted(tag_map):
        notes = tag_map[tag]
        lines.append(f"#{tag} ({len(notes)})")
        lines.extend(f"  - {n}" for n in notes)
    return "\n".join(lines)


@mcp.tool()
def get_links(path: str) -> str:
    """Get outgoing wiki-links and backlinks for a note.

    path: relative path to the note
    """
    import re

    full = _resolve(path)
    text = full.read_text(encoding="utf-8")
    note_base = full.stem.lower()

    wiki = [m.group(1).strip() for m in re.finditer(r"\[\[([^\]|]+)(?:\|[^\]]+)?\]\]", text)]
    md = [m.group(1) for m in re.finditer(r"\[.*?\]\(([^)]+\.md)\)", text)]
    outgoing = list(dict.fromkeys(wiki + md))

    backlinks = []
    for p in VAULT.rglob("*.md"):
        if ".obsidian" in p.parts or p == full:
            continue
        try:
            other = p.read_text(encoding="utf-8").lower()
            if f"[[{note_base}" in other or path in other:
                backlinks.append(_rel(p))
        except Exception:
            continue

    out_text = "\n".join(f"  - {l}" for l in outgoing) or "  (none)"
    back_text = "\n".join(f"  - {l}" for l in sorted(backlinks)) or "  (none)"
    return f"Outgoing links:\n{out_text}\n\nBacklinks:\n{back_text}"


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mcp.run()
