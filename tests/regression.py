"""Mutate disposable copies and exercise the public verification commands."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PROTOCOLS = [
    "consent-protocol", "project-isolation", "visible-memory-protocol",
    "platform-capability", "write-receipt", "collaboration-modes",
    "method-evolution", "rule-evolution", "observation-protocol", "privacy-boundaries",
]


def cases():
    yield "M1", "SKILL.md", None, None
    for number, name in enumerate(PROTOCOLS[:6], 2):
        yield f"M{number}", f"references/{name}.md", None, None
    yield "M8", "skill.yaml", '  - "启动知识内容系统"\n', ""
    yield "M9", "SKILL.md", "默认使用“即时协作”：不创建文件", "默认使用“即时协作”：自动创建文件"
    for number, name in enumerate(PROTOCOLS[6:], 10):
        yield f"M{number}", f"references/{name}.md", None, None
    yield "registration", "skill.yaml", "file: references/project-isolation.md", "file: references/privacy-boundaries.md"
    yield "label", "SKILL.md", "[project-isolation.md]", "[privacy-boundaries.md]"
    yield "link", "SKILL.md", "(references/project-isolation.md)", "(references/missing.md)"
    yield "mode", "references/collaboration-modes.md", "## 辅助沉淀", "## 自动保存"
    yield "consent", "references/consent-protocol.md", "不得把邀请当作授权", "可把邀请当作授权"
    yield "isolation", "references/project-isolation.md", "不得自动连接", "应自动连接"
    yield "delete", "references/visible-memory-protocol.md", "不再读取", "继续读取"
    yield "receipt", "templates/receipt.md", "撤销方式：", ""
    yield "display", "agents/openai.yaml", "display_name:", "old_display_name:"
    yield "pause", "references/collaboration-modes.md", "停止写入", "继续写入"
    yield "retry", "references/write-receipt.md", "不重复追加", "重复追加"
    yield "rule", "references/rule-evolution.md", "须先取得明确授权", "无需取得明确授权"
    yield "receipt-status", "references/write-receipt.md", "状态：", ""
    yield "legacy", "examples/content.md", None, b"Professional Method Compiler"
    yield "manifest", "skill.yaml", None, None
    yield "encoding", "examples/content.md", None, bytes([255])


def check(root, command, label, filename=None):
    result = subprocess.run(command, cwd=root, capture_output=True)
    output = (result.stdout + result.stderr).decode("utf-8", "replace").strip()
    expected = 1 if filename else 0
    if result.returncode != expected or (filename and filename not in output.replace("\\", "/")):
        raise SystemExit(f"{label}: unexpected exit {result.returncode}: {output}")
    print(f"{label} rc={result.returncode} {output}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--powershell", action="store_true")
    args = parser.parse_args()
    command = [sys.executable, "tests/verify-knowledge-content-system.py"]
    if args.powershell:
        command = ["pwsh", "-NoProfile", "-File", "tests/verify-knowledge-content-system.ps1"]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "copy"
        shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        check(root, command, "baseline")
        for label, filename, old, new in cases():
            path = root / filename
            original = path.read_bytes()
            if new is None:
                path.unlink()
            elif isinstance(new, bytes):
                path.write_bytes(new)
            else:
                text = path.read_text(encoding="utf-8")
                if old not in text:
                    raise SystemExit(f"{label}: stale fixture in {filename}")
                path.write_text(text.replace(old, new), encoding="utf-8")
            check(root, command, label, filename)
            path.write_bytes(original)
        check(root, command, "restored")


if __name__ == "__main__":
    main()
