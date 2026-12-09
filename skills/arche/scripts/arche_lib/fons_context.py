"""What the repository's SQL says about the tables fons serves, as a short text for an agent.

fons puts this text into the instructions it gives an agent at the start of a session
(`fons mcp --context fons-context.json`). The agent then knows from its first query which
tables the code reads, how it joins them, which rows it keeps and how it computes each
column, so it can answer with the code's definitions instead of guessing and checking.
Everything here is read from the SQL with its file and line; nothing is run."""
from __future__ import annotations

import re
from collections import OrderedDict
from typing import Callable, Dict, List, Optional

from .langs import python_sql

CONTEXT_VERSION = 1
MAX_CHARS = 4000  # fons drops a context past its own limit; stay well under it
_MAX_DEFINITION_CHARS = 400
_SHARED_MIN_CHARS = 60  # shorter conditions are cheaper to repeat than to name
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


def build(columns_doc: dict, fons_doc: Optional[dict], repo: str, commit: str, version: str,
          read_sql: Optional[Callable[[str], Optional[str]]] = None) -> dict:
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
    for entry in blocks.values():
        # A condition nested inside a longer one of the same table (a subquery's WHERE inside
        # `x IN (SELECT ... WHERE ...)`) says nothing new.
        entry["filters"] = [f for f in entry["filters"]
                            if not any(f != other and f in other for other in entry["filters"])]
    # A long condition that two or more tables keep (alone or inside a longer one) is written
    # once as a rule; blocks then name it. Shorter rules come first so longer ones can name them.
    texts = sorted({f for entry in blocks.values() for f in entry["filters"] if len(f) > _SHARED_MIN_CHARS},
                   key=len)
    shared = [f for f in texts
              if sum(any(_holds(other, f) for other in entry["filters"]) for entry in blocks.values()) > 1]
    rule_of = {f: f"R{i + 1}" for i, f in enumerate(shared)}
    head = (f"How the SQL in {repo} (commit {commit[:7]}) reads these tables, found by arche {version}. "
            "Each block is a table the code builds: what it reads, its joins, the rows it keeps and its "
            "columns. Use these definitions unless the question says otherwise.")
    parts, dropped = [head], 0
    if shared:
        parts.append("Rules several tables keep (written once):")
        parts += [f"  {rule_of[f]}: {_with_rules(f, {r: n for r, n in rule_of.items() if r != f})}"
                  for f in shared]
    for target, entry in blocks.items():
        where = entry["where"] or {}
        lines = [f"{target} ({_place(where)}) reads {', '.join(sorted(entry['reads']))}"]
        lines += [f"  join: {j}" for j in entry["joins"]]
        lines += [f"  keeps: {_with_rules(f, rule_of)}" for f in entry["filters"]]
        if entry["columns"]:
            lines.append("  columns: " + "; ".join(entry["columns"]))
        missing, defined = _defined(where.get("path"), read_sql, lines)
        if missing:
            if entry["columns"]:
                lines[-1] += "; " + "; ".join(missing)
            else:
                lines.append("  columns: " + "; ".join(missing))
        if defined:
            lines.append("  where " + "; ".join(defined))
        text = "\n".join(lines)
        if sum(len(p) + 1 for p in parts) + len(text) > MAX_CHARS:
            dropped += 1
            continue
        parts.append(text)
    if dropped:
        parts.append(f"({dropped} more tables left out for length; see arche's report.)")
    return {"version": CONTEXT_VERSION, "repo": repo, "commit": commit, "tables": used,
            "text": "\n".join(parts) if len(parts) > 1 else ""}


def _holds(condition: str, rule: str) -> bool:
    return re.search(r"(?<![\w.])" + re.escape(rule), condition) is not None


def _with_rules(condition: str, rule_of: Dict[str, str]) -> str:
    """The condition with each shared rule it holds written as its name."""
    if condition in rule_of:
        return f"rule {rule_of[condition]}"
    for rule, name in sorted(rule_of.items(), key=lambda kv: -len(kv[0])):
        # Only where the rule starts a word: `id IN (...)` is not inside `user_id IN (...)`.
        condition = re.sub(r"(?<![\w.])" + re.escape(rule), lambda _m: f"(rule {name})", condition)
    return condition


def _place(where: dict) -> str:
    path = str(where.get("path", "?"))
    parts = python_sql.split_virtual(path)
    if parts is not None:
        return f"{parts[0]}, constant {parts[1]}"
    return f"{path}:{where.get('line', '?')}"


def _cte_items(query, text: str, found: Dict[str, str]) -> None:
    """name -> `expression AS name` for each computed column of each CTE, inner ones too."""
    if query is None:
        return
    for cte in getattr(query, "ctes", ()):
        body = getattr(cte.query, "body", None)
        _cte_items(cte.query, text, found)
        for item in getattr(body, "items", ()) or ():
            if item.name and item.expr is not None and not item.expr.bare:
                found.setdefault(item.name, " ".join(text[item.start:item.end].split()))


def _defined(path: Optional[str], read_sql, lines: List[str]):
    """Definitions of the CTE columns the block's text uses, and of those they use in turn: the
    meaning of `mature` in `sum(mature) AS m_signed_up` lives in a CTE, not in the final SELECT."""
    if not path or read_sql is None:
        return [], []
    text = read_sql(path)
    if not text:
        return [], []
    from .column_lineage import parse_file  # the parser is only needed here
    found: Dict[str, str] = {}
    missing: List[str] = []
    shown = " ".join(lines)
    for item in parse_file(text):
        if item.statement is not None:
            _cte_items(item.statement.query, text, found)
            # Final columns lineage cannot tie to a source column (count(*), sum of a CTE flag).
            body = getattr(item.statement.query, "body", None)
            for out in getattr(body, "items", ()) or ():
                if out.name and out.expr is not None and not out.expr.bare:
                    expression = " ".join(text[out.start:out.end].split())
                    if expression not in shown and len(expression) <= _MAX_DEFINITION_CHARS:
                        missing.append(expression)
    shown += " " + " ".join(missing)
    used: List[str] = []
    pending = [name for name in found if re.search(rf"(?<!\w){re.escape(name)}\b", shown)]
    while pending:
        name = pending.pop(0)
        if name in used:
            continue
        used.append(name)
        pending += [other for other in found if other not in used and other != name
                    and re.search(rf"(?<!\w){re.escape(other)}\b", found[name])]
    out = []
    for name in used:
        expression = found[name]
        if len(expression) > _MAX_DEFINITION_CHARS:
            expression = expression[:_MAX_DEFINITION_CHARS] + " ..."
        out.append(expression)
    return missing, out
