#!/usr/bin/env bash
# Ask Claude Code one data question through fons, with or without arche's context.
#   ask.sh "How many active customers do we have?"                    # fons alone
#   ask.sh "How many active customers do we have?" map/fons-context.json  # fons + arche
# Needs claude (signed in), fons with a source named shop, and jq. Prints the answer line.
set -euo pipefail
question=$1
context=${2:-}
if [ -n "$context" ]; then context="$(cd "$(dirname "$context")" && pwd)/$(basename "$context")"; fi
cfg=$(mktemp)
trap 'rm -f "$cfg"' EXIT
jq -n --arg c "$context" \
  '{mcpServers: {fons: {command: "fons", args: (["mcp"] + (if $c == "" then [] else ["--context", $c] end))}}}' > "$cfg"
claude -p "$question" --model sonnet --strict-mcp-config --mcp-config "$cfg" \
  --tools "" --allowedTools mcp__fons --no-session-persistence < /dev/null \
  --system-prompt "You are a data analyst answering a question about a company's data. Work efficiently. \
The data is available through the fons tools (source name: shop). Answer with the company's definitions. \
Finish your reply with one final line of the form \`ANSWER: <answer>\`." | grep 'ANSWER:' | tail -n 1
