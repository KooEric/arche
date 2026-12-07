"""PR impact comment: safe rendering of untrusted names."""
import re

MARKER = "<!-- arche:pr-impact -->"
MAX_CHARS = 60000
TOP = 10
NAME_LIMIT = 200

_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f  ]")
_TICKS = re.compile(r"`+")


def code(text):
    """Render a name as one inert inline-code span."""
    text = _CONTROL.sub("?", str(text))
    if len(text) > NAME_LIMIT:
        text = text[:NAME_LIMIT - 1] + "…"
    longest = max((len(run) for run in _TICKS.findall(text)), default=0)
    fence = "`" * (longest + 1)
    pad = " " if longest else ""
    return fence + pad + text + pad + fence


def cell(text):
    """`code` for use inside a Markdown table cell."""
    return code(text).replace("|", "\\|")
