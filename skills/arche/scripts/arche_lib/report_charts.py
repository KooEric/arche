"""Report data turned into chart inputs, with rule-based takeaways and failure isolation.

T is the raw (unescaped) translator: charts.py escapes every text exactly once.
"""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

from .charts import Ids, columns, stacked
from .gitinfo import COMMIT_LIMIT as ACTIVITY_COMMIT_LIMIT
from .charts_xy import scatter, treemap

UNRESOLVED_MENTION = 0.10  # unresolved share above which the takeaway names it
TOP_MODULES = 3
HOT_PERCENTILE = 0.9
HOT_MIN_FAN_IN = 2
MIN_RISK_FILES = 3
_STATUS_TONES = (("verified", "accent"), ("inferred", "warn"), ("unresolved", "bad"))


@dataclass
class ChartContext:
    """One per render: unique ids, the raw translator, collected warnings and chart UI strings."""
    ids: Ids
    T: Callable[[str], str]
    warnings: List[str] = field(default_factory=list)
    strings: Dict[str, str] = field(default_factory=dict)


def context(translate: Callable[[str], str]) -> ChartContext:
    strings = {key: translate(text) for key, text in (
        ("show_data", "Show data"), ("more", "+{count} more"), ("showing", "Showing {shown} of {total} points"))}
    return ChartContext(ids=Ids(), T=translate, warnings=[], strings=strings)


def safe(ctx: ChartContext, name: str, build: Callable[[], str]) -> str:
    """Run one chart builder; a failure leaves a warning and no chart, never a broken report."""
    try:
        return build()
    except Exception:  # noqa: BLE001 - one chart must not take the report down
        ctx.warnings.append(f"chart_failed:{name}")
        return ""


def _pct(part: float, whole: float) -> int:
    return round(100 * part / whole) if whole else 0


def evidence_chart(ctx: ChartContext, statuses: Counter) -> str:
    T = ctx.T
    total = sum(statuses[status] for status, _ in _STATUS_TONES)
    if not total:
        return ""
    takeaway = T("{share}% of {total} links were verified statically").format(
        share=_pct(statuses["verified"], total), total=f"{total:,}")
    if statuses["unresolved"] / total > UNRESOLVED_MENTION:
        takeaway += T("; {unresolved}% are unresolved").format(unresolved=_pct(statuses["unresolved"], total))
    items = [{"label": T(status), "value": statuses[status], "tone": tone,
              "tip": f"{T(status)}: {statuses[status]:,}"} for status, tone in _STATUS_TONES]
    return stacked(ctx.ids, items, title=T("Evidence status of dependencies"), takeaway=takeaway,
                   labels=(T("Status"), T("Links")), strings=ctx.strings)


def module_chart(ctx: ChartContext, files: List[dict], module_of: Callable[[str], str]) -> str:
    T = ctx.T
    lines: Counter = Counter()
    for file in files:
        lines[module_of(file["id"].removeprefix("file:"))] += file["lines"]
    ranked = [(name, count) for name, count in sorted(lines.items(), key=lambda p: (-p[1], p[0])) if count > 0]
    total = sum(count for _, count in ranked)
    takeaway = ""
    if len(ranked) > 1:
        count = min(TOP_MODULES, len(ranked))
        takeaway = T("The top {count} modules hold {share}% of the code").format(
            count=count, share=_pct(sum(c for _, c in ranked[:count]), total))
    items = [{"label": name, "value": value, "select": name} for name, value in ranked]
    return treemap(ctx.ids, items, title=T("Code lines by module"), takeaway=takeaway, unit=T("lines"),
                   other_label=T("Other"), labels=(T("Module"), T("Lines")), strings=ctx.strings)


def _percentile(values: List[float], q: float) -> float:
    """Linear interpolation between closest ranks (same as statistics.quantiles 'inclusive')."""
    ordered = sorted(values)
    position = q * (len(ordered) - 1)
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def risk_chart(ctx: ChartContext, files: List[dict], fan_in: Counter, anchors: dict,
               is_test: Callable[[str], bool]) -> str:
    T = ctx.T
    kept = [f for f in files if not is_test(f["id"].removeprefix("file:"))]
    if len(kept) < MIN_RISK_FILES:
        return ""
    points = []
    for file in kept:
        path, importers = file["id"].removeprefix("file:"), fan_in[file["id"]]
        point = {"label": path, "x": file["lines"], "y": importers,
                 "tip": T("{path}: {lines} lines, imported by {count} files").format(
                     path=path, lines=f'{file["lines"]:,}', count=f"{importers:,}")}
        if file["id"] in anchors:
            point["href"] = "#" + anchors[file["id"]]
        points.append(point)
    hot = (_percentile([p["x"] for p in points], HOT_PERCENTILE),
           max(_percentile([p["y"] for p in points], HOT_PERCENTILE), HOT_MIN_FAN_IN))
    count = sum(1 for p in points if p["x"] >= hot[0] and p["y"] >= hot[1])
    takeaway = ""
    if count == 1:
        takeaway = T("1 large file is imported by many others; changes there reach the most files")
    elif count > 1:
        takeaway = T("{n} large files are imported by many others; changes there reach the most files").format(n=count)
    return scatter(ctx.ids, points, title=T("File size and importers"), takeaway=takeaway, x_label=T("Lines"),
                   y_label=T("Imported by (files)"), hot=hot, labels=(T("File"), T("Lines · importers")),
                   strings=ctx.strings)


ACTIVITY_MIN_COMMITS = 5
ACTIVITY_WINDOW = 4
ACTIVITY_SURGE = 1.5
ACTIVITY_SLUMP = 0.5


def activity_chart(ctx: ChartContext, activity: Optional[dict]) -> str:
    T = ctx.T
    weeks = (activity or {}).get("weeks") or []
    counts = [week["count"] for week in weeks]
    total = sum(counts)
    if total < ACTIVITY_MIN_COMMITS:
        return ""
    recent = sum(counts[-ACTIVITY_WINDOW:])
    before = sum(counts[-2 * ACTIVITY_WINDOW:-ACTIVITY_WINDOW])
    ratio = recent / before if before > 0 else None
    if ratio is not None and (ratio >= ACTIVITY_SURGE or ratio <= ACTIVITY_SLUMP):
        takeaway = T("The last 4 weeks had {ratio}× the commits of the 4 weeks before").format(ratio=f"{ratio:.1f}")
    else:
        takeaway = T("{total} commits in the last 26 weeks").format(total=f"{total:,}")
    note = T("Counted up to {limit} commits").format(limit=f"{ACTIVITY_COMMIT_LIMIT:,}") if activity.get("truncated") else ""
    items = [{"label": week["start"][5:], "value": week["count"],
              "tip": f'{week["start"]}: {week["count"]:,}'} for week in weeks]
    return columns(ctx.ids, items, title=T("Commits per week"), takeaway=takeaway,
                   labels=(T("Week of"), T("Commits")), note=note, strings=ctx.strings)
