#!/usr/bin/env python3
"""Check the plugin, write the Codex marketplace file and (with --output) a release ZIP."""

import argparse
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # plugin root holds the `scripts` package

from scripts.install.check_mcp_package import validate

def release_files(root):
    """Only what git tracks: private workspace files in the checkout never reach a release."""
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=root, check=True,
                             capture_output=True).stdout.decode().split("\0")
    return sorted(
        f for f in tracked
        if f and (root / f).is_file() and not (root / f).is_symlink()
        and (root / f).resolve().is_relative_to(root.resolve())
    )


def build(root, output):
    plugin = root
    validate(plugin)
    metadata = json.loads((plugin / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
    skills = sorted(p.parent.name for p in (plugin / "skills").glob("*/SKILL.md"))
    if not skills:
        raise ValueError("No skills found")
    entry = {
        "name": metadata["name"],
        "category": metadata.get("interface", {}).get("category", "Productivity"),
        "source": {"source": "local", "path": "./"},
        # Codex only recognizes ON_INSTALL/ON_USE; Gmail connects when first used.
        "policy": {"installation": "INSTALLED_BY_DEFAULT", "authentication": "ON_USE"},
    }
    marketplace = root / ".agents/plugins/marketplace.json"
    marketplace.parent.mkdir(parents=True, exist_ok=True)
    marketplace.write_text(json.dumps({
        "name": metadata["name"],
        "interface": {"displayName": metadata["interface"]["displayName"]},
        "plugins": [entry],
    }, indent=2) + "\n", encoding="utf-8")
    if output:
        output.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output / f'{metadata["name"]}.zip', "w", zipfile.ZIP_DEFLATED) as archive:
            for rel in release_files(root):
                archive.write(root / rel, rel)
        checksums = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in output.glob("*.zip")}
        (output / "SHA256SUMS.json").write_text(json.dumps(checksums, indent=2) + "\n", encoding="utf-8")
    return {"plugins": 1, "skills": len(skills)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.root, args.output)))
