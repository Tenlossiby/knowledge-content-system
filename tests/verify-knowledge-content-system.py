"""Static contract checks only. Keep the native PowerShell runner in sync."""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        raise ValueError(f"{path.relative_to(ROOT)}: {error}") from error


def verify_references(rules):
    required = sorted(name for name in rules if name.startswith("references/"))
    manifest = read(ROOT / "skill.yaml")
    registered = re.findall(r"^  - file: (.+)$", manifest, re.MULTILINE)
    if len(required) != 10 or sorted(registered) != required:
        raise ValueError("skill.yaml: expected each of the ten protocols exactly once")

    entry = read(ROOT / "SKILL.md")
    for target in re.findall(r"\]\(([^)\n]+)\)", entry):
        if target.startswith("references/") and target not in required:
            raise ValueError(f"SKILL.md: unknown protocol {target}")
    section = entry.split("## 选择性读取\n", 1)[-1].split("\n## ", 1)[0]
    links = re.findall(r"\[([^\]\n]+)\]\((references/[^)\n]+)\)", section)
    if sorted(target for _, target in links) != required:
        raise ValueError("SKILL.md: expected one selection link per protocol")
    for label, target in links:
        if label != Path(target).name:
            raise ValueError(f"SKILL.md: label {label} does not match {target}")


def verify():
    contract = ROOT / "tests/contract.json"
    try:
        rules = json.loads(read(contract))
    except json.JSONDecodeError as error:
        raise ValueError(f"tests/contract.json: {error}") from error
    if not rules:
        raise ValueError("tests/contract.json: empty contract")

    for filename, checks in rules.items():
        text = read(ROOT / filename)
        for label, pattern in checks.items():
            count = len(re.findall(pattern, text, re.MULTILINE))
            if count != 1:
                raise ValueError(f"{filename}: {label} (expected 1 match, got {count})")

    verify_references(rules)
    for path in ROOT.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".md", ".yaml"}:
            if "professional method compiler" in read(path).lower():
                raise ValueError(f"{path.relative_to(ROOT)}: legacy English name")


if __name__ == "__main__":
    try:
        verify()
    except (ValueError, re.error) as error:
        sys.exit(str(error))
    print("Knowledge Content System rename acceptance checks: PASS")
