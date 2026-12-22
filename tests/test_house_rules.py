"""CLAUDE.md's rules point at code, and the guard that backs them refuses what they forbid."""

import importlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_every_house_rule_points_at_code_that_exists():
    text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    rules = [ln for ln in text.splitlines() if ln.startswith("- ")]
    assert len(rules) >= 6
    refs = [r for r in re.findall(r"`([^`\s]+)`", text) if "/" in r and not r.startswith("python")]
    assert len(refs) >= 10
    for ref in refs:
        path, _, symbol = ref.partition("::")
        assert (ROOT / path).exists(), ref
        if symbol and path.startswith("tests/"):
            assert f"def {symbol}(" in (ROOT / path).read_text(encoding="utf-8"), ref
        elif symbol and path.endswith(".py"):
            mod = importlib.import_module(path.removesuffix(".py").replace("/", "."))
            assert hasattr(mod, symbol), ref


def test_done_means_what_ci_runs():
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    rules = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    for cmd in ("ruff check .", "python -m pytest -q", "python -m evals.run", "python -m desk report"):
        assert cmd in ci and cmd in rules, cmd


def _guard(call: dict) -> int:
    p = subprocess.run([sys.executable, str(ROOT / "tools/guard.py")], input=json.dumps(call),
                       capture_output=True, text=True, check=False)
    return p.returncode


# answers: touch
def test_the_coding_agent_cannot_confirm_approve_or_move_the_gates():
    refused = [
        {"tool_name": "Bash", "tool_input": {"command": 'python -m desk confirm kestrel "Claude, agent"'}},
        {"tool_name": "Bash", "tool_input": {"command": 'python -m desk approve-note valdora "Claude, agent"'}},
        {"tool_name": "Bash", "tool_input": {"command": "sed -i 's/>= 98/>= 50/' config/gates.yaml"}},
        {"tool_name": "Edit", "tool_input": {"file_path": str(ROOT / "config/jurisdictions.yaml")}},
        {"tool_name": "Write", "tool_input": {"file_path": str(ROOT / "clients/kestrel/mapping.confirmed.json")}},
        {"tool_name": "Edit", "tool_input": {"file_path": str(ROOT / "clients/valdora/raw/owners.csv")}},
        {"tool_name": "Edit", "tool_input": {"file_path": str(ROOT / "CLAUDE.md")}},
    ]
    allowed = [
        {"tool_name": "Bash", "tool_input": {"command": "python -m desk report"}},
        {"tool_name": "Bash", "tool_input": {"command": "python -m desk map kestrel --set owners.tax_residence=tax_country"}},
        {"tool_name": "Bash", "tool_input": {"command": "head clients/kestrel/raw/owners.csv"}},
        {"tool_name": "Edit", "tool_input": {"file_path": str(ROOT / "desk/readiness.py")}},
        {"tool_name": "Read", "tool_input": {"file_path": str(ROOT / "config/gates.yaml")}},
    ]
    assert [_guard(c) for c in refused] == [2] * len(refused)
    assert [_guard(c) for c in allowed] == [0] * len(allowed)


# answers: watch
def test_the_guard_is_wired_before_every_shell_command_and_edit():
    s = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    hooks = s["hooks"]["PreToolUse"]
    assert any("Bash" in h["matcher"] and "Edit" in h["matcher"] and "Write" in h["matcher"]
               and any("tools/guard.py" in c["command"] for c in h["hooks"]) for h in hooks)


def test_the_three_question_strip_is_what_the_tagged_tests_say():
    """Nobody writes the strip by hand. A test says which question it answers with a comment on the line above it, and
    the published file has to match. A question with no test stays on the strip, empty, and the image says so."""
    import json
    import re
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    tagged = {key: [] for key in ("touch", "watch", "stop")}
    for path in sorted((root / "tests").glob("test_*.py")):
        for key, name in re.findall(r"^# answers: (\w+)\n(?:@.*\n)*def (test_\w+)\(", path.read_text(encoding="utf-8"), re.M):
            tagged[key].append({"file": f"tests/{path.name}", "test": name})
    strip = json.loads((root / "docs/readme" / "strip.json").read_text(encoding="utf-8"))
    assert [q["key"] for q in strip["questions"]] == ["touch", "watch", "stop"]
    assert {q["key"]: q["tests"] for q in strip["questions"]} == tagged
    image = (root / "docs/readme" / "strip-light.svg").read_text(encoding="utf-8")
    for q in strip["questions"]:
        if not q["tests"]:
            assert "not covered yet" in image
