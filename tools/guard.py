"""A Claude Code PreToolUse hook: the coding agent gets the same limits as the agents it builds.

Claude Code sends the tool call as JSON on stdin. Exit 2 refuses it before it runs, and the reason on stderr goes back
to the model. Exit 0 lets it through. It refuses:
  - confirming a mapping or approving a client note (`python -m desk confirm|approve-note`): a named person does that;
  - editing the go-live gates, the jurisdiction deadlines, the clients' files, or these rules and this guard.
It is a seatbelt, not a security boundary: a script can get round it. CI and review are what stop a bad change.
"""
from __future__ import annotations

import json
import re
import sys

PROTECTED = ("config/gates.yaml", "config/jurisdictions.yaml", "/raw/", "mapping.confirmed.json", "approved.json",
             "CLAUDE.md", "tools/guard.py", ".claude/settings.json")
DECISIONS = re.compile(r"\bdesk\s+(confirm|approve-note)\b")
WRITES = re.compile(r"(^|\s|;|&)(rm|mv|cp|tee|truncate|touch|sed\s+-i|perl\s+-pi)\b|>>?|git\s+(checkout|restore)\s+--?\s")


def _protected(path: str) -> str | None:
    p = path.replace("\\", "/")
    return next((x for x in PROTECTED if x in p), None)


def check(call: dict) -> str | None:
    """The reason to refuse this tool call, or None to let it run."""
    tool, inp = call.get("tool_name", ""), call.get("tool_input") or {}
    if tool == "Bash":
        cmd = inp.get("command", "")
        if DECISIONS.search(cmd):
            return ("Refused: confirming a mapping or approving a note is a person's decision (CLAUDE.md). "
                    "Prepare the evidence and name who must decide instead.")
        hit = next((x for x in PROTECTED if x in cmd), None)
        if hit and WRITES.search(cmd):
            return f"Refused: {hit} is not changed by a coding agent (CLAUDE.md). Propose the change in the PR text."
        return None
    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        hit = _protected(inp.get("file_path") or inp.get("notebook_path") or "")
        if hit:
            return f"Refused: {hit} is not changed by a coding agent (CLAUDE.md). Propose the change in the PR text."
    return None


def main() -> int:
    try:
        call = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    reason = check(call)
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
