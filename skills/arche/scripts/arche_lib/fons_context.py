"""What the repository's SQL says about the tables fons serves, as a short text for an agent.

fons puts this text into the instructions it gives an agent at the start of a session
(`fons mcp --context fons-context.json`). The agent then knows from its first query which
tables the code reads, how it joins them, which rows it keeps and how it computes each
column, so it can answer with the code's definitions instead of guessing and checking.
Everything here is read from the SQL with its file and line; nothing is run."""
from __future__ import annotations

from collections import OrderedDict
from typing import Dict, List, Optional

CONTEXT_VERSION = 1
MAX_CHARS = 4000  # fons drops a context past its own limit; stay well under it
_KEEP_KINDS = ("direct", "transform", "aggregate", "window", "case", "constant")


def _fons_names(fons_doc: Optional[dict]) -> Dict[str, str]:
    """Repository table name (lower case) -> the name an agent uses in fons."""
    names: Dict[str, str] = {}
    for link in (fons_doc or {}).get("links", []):
        if isinstance(link, dict) and link.get("status") == "verified" and link.get("kind") != "files":
            names.setdefault(str(link["table"]).lower(), f"{link['source']}.{link['name']}")
    return names


def _table(node: str) -> str:
    """`col:a.b.c` -> `a.b`, `table:a.b` -> `a.b`."""
    kind, _, rest = node.partition(":")
    return rest.rsplit(".", 1)[0] if kind == "col" else rest


def build(columns_doc: dict, fons_doc: Optional[dict], repo: str, commit: str, version: str) -> dict:
    names = _fons_names(fons_doc)
    starts = {str(st.get("target")): {"path": st.get("path"), "line": st.get("line")}
              for st in columns_doc.get("statements", []) if isinstance(st, dict) and st.get("target")}
    blocks: "OrderedDict[str, dict]" = OrderedDict()

    def block(target: str) -> dict:
        return blocks.setdefault(target, {"reads": [], "joins": [], "filters": [], "columns": [], "where": None})

    def add(items: List[str], value: str) -> None:
        if value and value not in items:
            items.append(value)

    for edge in sorted(columns_doc.get("edges", []), key=lambda e: (e.get("evidence", {}).get("path", ""),
                                                                    e.get("evidence", {}).get("line", 0))):
        source = _table(edge.get("from", "")).lower()
        target = _table(edge.get("to", ""))
        if not target or source not in names:
            continue
        entry = block(target)
        if entry["where"] is None:
            entry["where"] = starts.get(target) or edge.get("evidence")
        add(entry["reads"], names[source])
        kind, expression = edge.get("kind"), " ".join(str(edge.get("expression") or "").split())
        if kind == "join_key":
            add(entry["joins"], expression)
        elif kind == "filter":
            add(entry["filters"], expression)
        elif kind in _KEEP_KINDS and expression and edge.get("to", "").startswith("col:"):
            add(entry["columns"], expression)

    used = sorted({name for entry in blocks.values() for name in entry["reads"]})
    head = (f"How the SQL in {repo} (commit {commit[:7]}) reads these tables, found by arche {version}. "
            "Each block is a table the code builds: what it reads, its joins, the rows it keeps and its "
            "columns. Use these definitions unless the question says otherwise.")
    parts, dropped = [head], 0
    for target, entry in blocks.items():
        where = entry["where"] or {}
        lines = [f"{target} ({where.get('path', '?')}:{where.get('line', '?')}) reads {', '.join(sorted(entry['reads']))}"]
        lines += [f"  join: {j}" for j in entry["joins"]]
        lines += [f"  keeps: {f}" for f in entry["filters"]]
        if entry["columns"]:
            lines.append("  columns: " + "; ".join(entry["columns"]))
        text = "\n".join(lines)
        if sum(len(p) + 1 for p in parts) + len(text) > MAX_CHARS:
            dropped += 1
            continue
        parts.append(text)
    if dropped:
        parts.append(f"({dropped} more tables left out for length; see arche's report.)")
    return {"version": CONTEXT_VERSION, "repo": repo, "commit": commit, "tables": used,
            "text": "\n".join(parts) if len(parts) > 1 else ""}
