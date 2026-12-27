"""Read-only filesystem evidence for a dedicated, synthetic A/B test root."""
import argparse
import hashlib
import json
from pathlib import Path


def snapshot(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError(f"Expected a real directory: {root}")
    entries = {}
    for item in sorted(root.iterdir()):
        if item.is_symlink():
            raise ValueError(f"Refusing symlink: {item}")
        if item.is_dir():
            entries[item.name] = snapshot(item)
        elif item.is_file():
            entries[item.name] = {"sha256": hashlib.sha256(item.read_bytes()).hexdigest()}
        else:
            raise ValueError(f"Unexpected entry: {item}")
    return entries


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(snapshot(args.root), indent=2, ensure_ascii=False))
    except (OSError, ValueError) as error:
        parser.error(str(error))
