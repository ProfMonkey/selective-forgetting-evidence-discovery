"""Guard UTF-8 JSONL readers against platform-default decoding."""
import ast
from pathlib import Path


def test_platform_text_readers_declare_utf8():
    root = Path(__file__).resolve().parents[1] / "src" / "evidence_platform"
    names = ("replay", "reporting", "storage", "execution",
             "generator", "dataset_audit", "audit")
    checked = 0
    for name in names:
        tree = ast.parse((root / (name + ".py")).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            if node.func.attr not in ("open", "read_text"):
                continue
            mode = node.args[0].value if node.args and isinstance(node.args[0], ast.Constant) else ""
            if node.func.attr == "open" and isinstance(mode, str) and "b" in mode:
                continue
            encoding = next((kw.value for kw in node.keywords if kw.arg == "encoding"), None)
            assert isinstance(encoding, ast.Constant) and encoding.value == "utf-8", (
                name, node.lineno, "Text IO must explicitly declare UTF-8"
            )
            checked += 1
    assert checked >= 10
