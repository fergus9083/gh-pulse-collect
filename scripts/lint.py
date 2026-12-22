#!/usr/bin/env python3
"""Zero-dependency stdlib linter and privacy guard for gh-pulse-collect.

Checks: Python syntax, line length, tabs/trailing whitespace, final newline,
obvious unused imports, eval/exec usage, host absolute paths / internal IP
literals, and credential-shaped strings. Synthetic self-tests guard the
patterns themselves so a broken regex fails loudly instead of passing silently.
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

MAX_LINE = 100
ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIRS = ("src", "tests", "scripts")

# Patterns are assembled at runtime so this file's own literals do not self-match.
KEY_PARTS = ("gh", "[pousr]_[A-Za-z0-9]{36}")
KEY_RE = re.compile("".join(KEY_PARTS))
PAT_RE = re.compile("-----BEGIN " + "(RSA |OPENSSH |EC |DSA )?" + "PRIVATE KEY-----")
AWS_RE = re.compile("AKIA" + "[0-9A-Z]{16}")
HOST_PATH_RE = re.compile(r"/(Users|home|var/www|etc|private/var)/")
IPV4_RE = re.compile(r"\b(?:10|172\.(?:1[6-9]|2\d|3[01])|192\.168)\.\d{1,3}\.\d{1,3}\b")

_SELF_TEST_SAMPLES = (
    ("credential", KEY_RE, "gh" + "p_" + "a" * 36),
    ("private key", PAT_RE, "-----BEGIN " + "RSA " + "PRIVATE KEY-----"),
    ("aws key", AWS_RE, "AKIA" + "A" * 16),
    ("host path", HOST_PATH_RE, "/" + "Users" + "/someone/project"),
    ("private ip", IPV4_RE, "192." + "168.1.10"),
)


def self_test() -> list[str]:
    errors: list[str] = []
    for label, pattern, sample in _SELF_TEST_SAMPLES:
        if not pattern.search(sample):
            errors.append(f"lint 自检失败：{label} 正则无法命中合成样例")
    return errors


def _imported_names(tree: ast.AST) -> dict[str, int]:
    names: dict[str, int] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names[alias.asname or alias.name.split(".")[0]] = node.lineno
        elif isinstance(node, ast.ImportFrom):
            if node.module == "__future__":
                continue
            for alias in node.names:
                if alias.name != "*":
                    names[alias.asname or alias.name] = node.lineno
    return names


def check_file(path: Path) -> list[str]:
    rel = path.relative_to(ROOT)
    text = path.read_text(encoding="utf-8")
    errors: list[str] = []
    lines = text.splitlines()

    try:
        tree = ast.parse(text, filename=str(rel))
    except SyntaxError as exc:
        return [f"{rel}:{exc.lineno}: 语法错误: {exc.msg}"]

    for lineno, line in enumerate(lines, start=1):
        if len(line) > MAX_LINE:
            errors.append(f"{rel}:{lineno}: 行宽 {len(line)} > {MAX_LINE}")
        if "\t" in line:
            errors.append(f"{rel}:{lineno}: 含制表符")
        if line.rstrip() != line:
            errors.append(f"{rel}:{lineno}: 行尾空白")
        if rel.name != "lint.py":
            for label, pattern in (
                ("凭证形状", KEY_RE),
                ("私钥头", PAT_RE),
                ("AWS 密钥形状", AWS_RE),
                ("主机绝对路径", HOST_PATH_RE),
                ("内网 IP", IPV4_RE),
            ):
                if pattern.search(line):
                    errors.append(f"{rel}:{lineno}: 命中{label}（不回显内容）")
                    break
    if text and not text.endswith("\n"):
        errors.append(f"{rel}: 缺少末尾换行")

    if rel.name not in ("__init__.py", "__main__.py"):
        used = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
        used |= {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
        for name, lineno in _imported_names(tree).items():
            if name not in used and name not in text.split("__all__", 1)[-1]:
                errors.append(f"{rel}:{lineno}: 未使用的导入 {name}")
    for node in ast.walk(tree):
        is_call = isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        if is_call and node.func.id in ("eval", "exec"):  # type: ignore[union-attr]
            errors.append(f"{rel}:{node.lineno}: 禁止使用 {node.func.id}()")
    return errors


def main() -> int:
    errors = self_test()
    for directory in SOURCE_DIRS:
        base = ROOT / directory
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.py")):
            errors.extend(check_file(path))
    if errors:
        for item in errors:
            print("lint:", item, file=sys.stderr)
        print(f"lint: 失败（{len(errors)} 项）", file=sys.stderr)
        return 1
    print("lint: 干净（语法、风格、未使用导入、脱敏自检通过）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
