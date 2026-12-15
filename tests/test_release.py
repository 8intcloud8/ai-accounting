"""Fresh install/package tests isolated from personal Codex settings."""

import gzip
import hashlib
import io
import json
import re
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import tomllib
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FAKE_CODEX_SOURCE = '''#!/usr/bin/env python3
"""Stand-in for the real `codex` CLI: just enough of `plugin marketplace add`,
`plugin add`, and `plugin list` to drive scripts/install/install.py's real (non
--register-only) path in tests, without requiring Codex to be installed."""
import json
import os
import sys
from pathlib import Path

state_path = Path(os.environ["FAKE_CODEX_STATE"])
marketplace = Path(os.environ["CODEX_HOME"]) / "accounting-marketplace"
fail_plugin = os.environ.get("FAKE_CODEX_FAIL_PLUGIN")

args = sys.argv[1:]
assert args[0] == "plugin", args
sub = args[1]
if sub == "marketplace":
    print(json.dumps({}))
elif sub == "add":
    name = args[2].split("@", 1)[0]
    if fail_plugin and name == fail_plugin:
        print(f"fake-codex: refusing to enable {name}", file=sys.stderr)
        sys.exit(1)
    added = json.loads(state_path.read_text()) if state_path.exists() else []
    if name not in added:
        added.append(name)
    state_path.write_text(json.dumps(added))
    print(json.dumps({"installedPath": str(marketplace)}))
elif sub == "remove":
    name = args[2].split("@", 1)[0]
    added = json.loads(state_path.read_text()) if state_path.exists() else []
    state_path.write_text(json.dumps([n for n in added if n != name]))
    print(json.dumps({}))
elif sub == "list":
    added = json.loads(state_path.read_text()) if state_path.exists() else []
    print(
        json.dumps(
            {
                "installed": [
                    {"name": n, "installed": True, "enabled": True} for n in added
                ]
            }
        )
    )
else:
    print(f"fake-codex: unknown subcommand {args}", file=sys.stderr)
    sys.exit(2)
'''


def build_suite(root):
    """Copy the suite (minus Node build output) into a disposable temp root."""
    suite = root / "suite"
    suite.mkdir()
    for folder in ("scripts", "skills", ".codex-plugin", ".agents/plugins"):
        shutil.copytree(
            ROOT / folder, suite / folder,
            ignore=shutil.ignore_patterns("node_modules", "dist", "__pycache__"),
        )
    subprocess.run(["git", "init", "-q", str(suite)], check=True)
    subprocess.run(["git", "-C", str(suite), "add", "-f", "."], check=True)
    (suite / "private.db").write_text("disposable fixture")
    return suite


def write_profile(root):
    profile = root / "profile.json"
    profile.write_text(
        json.dumps(
            {
                "business_id": "test",
                "legal_name": "Test User",
                "entity_type": "sole_trader",
                "gst_registered": None,
                "gst_basis": "unknown",
            }
        )
    )
    return profile


def write_fake_codex(root, state_path, fail_plugin=None):
    """Install a fake `codex` executable on a PATH-prefix dir; return that dir's env."""
    bin_dir = root / "bin"
    bin_dir.mkdir(exist_ok=True)
    codex_bin = bin_dir / "codex"
    codex_bin.write_text(FAKE_CODEX_SOURCE)
    codex_bin.chmod(codex_bin.stat().st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
    env = dict(os.environ)
    env["PATH"] = str(bin_dir) + os.pathsep + env.get("PATH", "")
    env["FAKE_CODEX_STATE"] = str(state_path)
    if fail_plugin:
        env["FAKE_CODEX_FAIL_PLUGIN"] = fail_plugin
    else:
        env.pop("FAKE_CODEX_FAIL_PLUGIN", None)
    return env


class ReleaseTests(unittest.TestCase):
    def test_ato_library_in_git_source_zip(self):
        data = subprocess.check_output(
            ["git", "archive", "--format=zip", "--prefix=ai-accounting-main/", "HEAD", "ato-library"],
            cwd=ROOT,
        )
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            prefix = "ai-accounting-main/ato-library/"
            self.assertNotIn(prefix + "library.json", archive.namelist())
            guides = json.loads(gzip.decompress(archive.read(prefix + "search-index.json.gz")))["guides"]
            self.assertTrue(guides)
            sources = set()
            for guide in guides:
                filename = prefix + guide["file"]
                self.assertIn(filename, archive.namelist())
                self.assertEqual(guide["sha256"], hashlib.sha256(archive.read(filename)).hexdigest(), filename)
                self.assertFalse(any("\0" in page for page in guide["pages"]), filename)
                sources.add(filename)
            self.assertEqual(sources, {
                name for name in archive.namelist()
                if name.startswith(prefix) and not name.endswith(("/", "/README.md", "/search-index.json.gz", "/pageindex.json"))
            })
            if (ROOT / "ato-library/pageindex.json").is_file():
                outlines = json.loads(archive.read(prefix + "pageindex.json"))
                self.assertEqual(2, len(outlines))
                page_counts = {g["sha256"]: len(g["pages"]) for g in guides}
                for digest, sections in outlines.items():
                    self.assertIn(digest, page_counts)
                    self.assertTrue(sections)
                    pending = list(sections)
                    ids = set()
                    while pending:
                        node = pending.pop()
                        self.assertNotIn(node["node_id"], ids)
                        ids.add(node["node_id"])
                        self.assertNotIn("\0", node["title"])
                        self.assertTrue(1 <= node["start_index"] <= node["end_index"] <= page_counts[digest])
                        pending.extend(node.get("nodes", []))

    def test_one_plugin_holds_every_skill_and_one_copy_of_the_code(self):
        plugin = ROOT
        self.assertTrue((plugin / ".codex-plugin/plugin.json").is_file())
        self.assertFalse((plugin / "plugins/ai-accounting/.codex-plugin/plugin.json").exists())
        skills = sorted(p.parent.name for p in (plugin / "skills").glob("*/SKILL.md"))
        self.assertIn("manage-accounting", skills)
        self.assertIn("search-email-invoices", skills)
        # No skill carries its own copy of the shared code.
        self.assertEqual([], list((plugin / "skills").glob("*/scripts")))
        self.assertTrue((plugin / "scripts/ledger/accounting_store.py").is_file())

    def test_skill_docs_point_at_files_that_exist(self):
        plugin = ROOT
        pattern = re.compile(r"`(\.\./\.\./(?:scripts|references|assets|ato-library)/[\w./-]+?)[`\s]")
        checked = 0
        for doc in (plugin / "skills").glob("*/SKILL.md"):
            for rel in pattern.findall(doc.read_text(encoding="utf-8")):
                if rel.endswith("/"):
                    continue
                self.assertTrue((doc.parent / rel).resolve().exists(), f"{doc.parent.name}: {rel}")
                checked += 1
        self.assertGreater(checked, 20)

    def test_fresh_local_install_and_resume(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            suite = build_suite(root)
            profile = write_profile(root)
            codex = root / "codex"
            workspace = root / "accounting"
            command = [
                sys.executable,
                str(suite / "scripts/install/install.py"),
                "--workspace",
                str(workspace),
                "--profile",
                str(profile),
                "--codex-home",
                str(codex),
                "--register-only",
            ]
            subprocess.run(command, check=True, capture_output=True, text=True)
            config = tomllib.loads((codex / "config.toml").read_text())
            self.assertEqual(list(config["plugins"]), ["nabu@nabu"])
            marketplace = Path(config["marketplaces"]["nabu"]["source"])
            self.assertTrue((marketplace / ".codex-plugin/plugin.json").is_file())
            self.assertFalse((marketplace / "private.db").exists())
            self.assertTrue((workspace / "db/accounting.db").exists())
            selector = json.loads((codex / "accounting-workspace.json").read_text())
            self.assertEqual(selector["workspace"], str(workspace.resolve()))
            env = dict(os.environ, CODEX_HOME=str(codex))
            env.pop("AI_ACCOUNTING_DB", None)
            result = subprocess.run(
                [
                    sys.executable,
                    str(suite / "scripts/ledger/accounting_store.py"),
                    "workflow-status",
                    "--start",
                    "2026-07-01",
                    "--end",
                    "2026-09-30",
                ],
                env=env,
                capture_output=True,
                text=True,
            )
            # No workspace chosen for this chat: refuse rather than guess.
            self.assertEqual(2, result.returncode)
            refused = json.loads(result.stderr)
            self.assertIn("No workspace chosen", refused["error"])
            self.assertIn(str(workspace.resolve()), [w["workspace"] for w in refused["workspaces"]])
            result = subprocess.run(
                [sys.executable, str(suite / "scripts/ledger/accounting_store.py"),
                 "--db", str(workspace / "db/accounting.db"),
                 "workflow-status", "--start", "2026-07-01", "--end", "2026-09-30"],
                env=env, check=True, capture_output=True, text=True,
            )
            self.assertIn(
                "GST profile incomplete", json.loads(result.stdout)["blockers"]
            )

    @unittest.skipIf(os.name == "nt", "fake codex is a shell script")
    def test_real_codex_cli_install_enables_plugins_and_writes_selector(self):
        """--register-only never calls `codex`; this exercises the real path."""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            suite = build_suite(root)
            profile = write_profile(root)
            codex_home = root / "codex"
            workspace = root / "accounting"
            state = root / "fake-codex-state.json"
            env = write_fake_codex(root, state)
            command = [
                sys.executable,
                str(suite / "scripts/install/install.py"),
                "--workspace",
                str(workspace),
                "--profile",
                str(profile),
                "--codex-home",
                str(codex_home),
            ]
            subprocess.run(
                command, env=env, check=True, capture_output=True, text=True
            )
            enabled = set(json.loads(state.read_text()))
            self.assertEqual({"nabu"}, enabled)
            selector = json.loads((codex_home / "accounting-workspace.json").read_text())
            self.assertEqual(selector["workspace"], str(workspace.resolve()))

    @unittest.skipIf(os.name == "nt", "fake codex is a shell script")
    def test_partial_plugin_enable_failure_preserves_correct_selector(self):
        """Regression: the selector must be written before plugins go live,
        so a failure partway through enabling never leaves it unset or
        pointing at a stale/default workspace."""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            suite = build_suite(root)
            profile = write_profile(root)
            codex_home = root / "codex"
            workspace = root / "accounting"
            state = root / "fake-codex-state.json"
            env = write_fake_codex(root, state, fail_plugin="nabu")
            command = [
                sys.executable,
                str(suite / "scripts/install/install.py"),
                "--workspace",
                str(workspace),
                "--profile",
                str(profile),
                "--codex-home",
                str(codex_home),
            ]
            with self.assertRaises(subprocess.CalledProcessError):
                subprocess.run(
                    command, env=env, check=True, capture_output=True, text=True
                )
            selector_path = codex_home / "accounting-workspace.json"
            self.assertTrue(selector_path.exists())
            selector = json.loads(selector_path.read_text())
            self.assertEqual(selector["workspace"], str(workspace.resolve()))
            enabled = set(json.loads(state.read_text())) if state.exists() else set()
            self.assertNotIn("nabu", enabled)



class RetiredPluginTests(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "fake codex is a shell script")
    def test_install_removes_the_old_per_skill_plugins(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            suite = build_suite(root)
            profile = write_profile(root)
            state = root / "fake-codex-state.json"
            state.write_text(json.dumps(["ai-accounting", "manage-accounting", "prepare-bas"]))
            codex_home = root / "codex"
            codex_home.mkdir()
            (codex_home / "config.toml").write_text(
                '[plugins."ai-accounting@ai-accounting"]\nenabled = true\n'
                '[plugins."manage-accounting@ai-accounting"]\nenabled = true\n'
                '[plugins."prepare-bas@ai-accounting"]\nenabled = true\n'
            )
            env = write_fake_codex(root, state)
            subprocess.run(
                [sys.executable, str(suite / "scripts/install/install.py"), "--workspace", str(root / "accounting"),
                 "--profile", str(profile), "--codex-home", str(root / "codex")],
                env=env, check=True, capture_output=True, text=True,
            )
            self.assertEqual(["nabu"], json.loads(state.read_text()))


if __name__ == "__main__":
    unittest.main()
