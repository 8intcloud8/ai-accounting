"""Regression coverage for the literal plugin-root startup failure."""
import json
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch
from zipfile import ZipFile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.install.check_mcp_package import package, validate, smoke


class McpPackageTests(unittest.TestCase):
    def test_codex_archive_has_one_root_and_one_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            plugin = root / "ai-accounting"
            metadata = plugin / ".codex-plugin" / "plugin.json"
            metadata.parent.mkdir(parents=True)
            metadata.write_text(json.dumps({"author": {"name": "Test publisher"}}))
            output = root / "upload.zip"
            with patch("scripts.install.check_mcp_package.smoke") as smoke_check:
                package(plugin, output, ["show_bas"])
            self.assertEqual(smoke_check.call_args.args[0].name, "ai-accounting")
            with ZipFile(output) as archive:
                names = archive.namelist()
                self.assertEqual({name.split("/")[0] for name in names}, {"ai-accounting"})
                self.assertEqual(
                    [name for name in names if name.endswith("/plugin.json")],
                    ["ai-accounting/.codex-plugin/plugin.json"],
                )

    def test_rejects_manifest_without_valid_author_name(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest = root / ".codex-plugin/plugin.json"
            manifest.parent.mkdir()
            for metadata in ({}, {"author": "Author"}, {"author": {"name": " "}}):
                with self.subTest(metadata=metadata):
                    manifest.write_text(json.dumps(metadata))
                    with self.assertRaisesRegex(ValueError, r"author\.name"):
                        validate(root)

    def test_rejects_broken_paths_before_packaging(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / '.codex-plugin').mkdir()
            (root / '.codex-plugin/plugin.json').write_text(json.dumps({
                'author': {'name': 'Test publisher'},
                'mcpServers': './.mcp.json',
            }))
            (root / 'server').mkdir()
            (root / 'server/launch.sh').write_text('exit 0\n')
            for path in ('${CODEX_PLUGIN_ROOT}/server/launch.sh', '/tmp/launch.sh', '../launch.sh', 'missing.sh'):
                with self.subTest(path=path):
                    (root / '.mcp.json').write_text(json.dumps({'mcpServers': {'test': {'command': '/bin/sh', 'args': [path, '--stdio'], 'cwd': '.'}}}))
                    with self.assertRaises(ValueError):
                        validate(root)
            (root / '.mcp.json').write_text(json.dumps({'mcpServers': {'test': {'command': '/bin/sh', 'args': ['server/launch.sh', '--stdio'], 'cwd': '.'}}}))
            self.assertIn('test', validate(root))

    def test_smoke_rejects_no_servers(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / ".codex-plugin").mkdir()
            manifest = root / ".codex-plugin/plugin.json"
            for metadata in ({}, {"mcpServers": "./.mcp.json"}):
                manifest.write_text(json.dumps({"author": {"name": "Test publisher"}, **metadata}))
                (root / ".mcp.json").write_text(json.dumps({"mcpServers": {}}))
                with self.assertRaisesRegex(ValueError, "No MCP servers"):
                    smoke(root, ["save_invoices"])

    def test_current_plugins_use_portable_launchers(self):
        root = Path(__file__).resolve().parents[1]
        servers = validate(root)
        self.assertEqual({'bas', 'xero'}, set(servers))


class WindowsRetiredServerTests(unittest.TestCase):
    def test_installer_registers_windows_launchers_before_first_use(self):
        from scripts.install import windows_mcp

        with tempfile.TemporaryDirectory(prefix="Accounting install ") as temp:
            self.assertTrue(windows_mcp.apply(temp))
            config = tomllib.loads((Path(temp) / "config.toml").read_text())
            entry = config["mcp_servers"]["bas"]
            self.assertEqual(sys.executable, entry["command"])
            self.assertEqual(sys.executable, (Path(temp) / "accounting-mcp/python-path.txt").read_text().strip())
            self.assertEqual([str(Path(temp) / "accounting-mcp/windows_mcp.py"), "launch", "bas"],
                             entry["args"])
            self.assertNotIn("bill-search-app", config["mcp_servers"])
            switches = config["plugins"]["ai-accounting@ai-accounting"]["mcp_servers"]
            self.assertFalse(switches["bas"]["enabled"])
            self.assertFalse(switches["xero"]["enabled"])
            self.assertEqual("xero", config["mcp_servers"]["xero"]["args"][-1])
            self.assertTrue(windows_mcp.status(temp))
            self.assertFalse(windows_mcp.apply(temp))

    def test_old_save_invoices_server_is_removed(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from scripts.install import windows_mcp
        old = (
            'model = "x"\n\n[mcp_servers."save-invoices"]\ncommand = "py"\n'
            'args = ["l", "launch", "save-invoices"]\n\n'
            '[plugins."save-invoices@ai-accounting".mcp_servers."save-invoices"]\nenabled = false\n'
        )
        updated = windows_mcp.planned_config(old, "py", "l")
        self.assertNotIn('"save-invoices"]', updated)
        self.assertIn('[mcp_servers."bas"]', updated)
        self.assertIn('model = "x"', updated)

    def test_old_per_skill_plugin_switches_are_removed(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from scripts.install import windows_mcp
        old = (
            '[mcp_servers."bas"]\ncommand = "py"\nargs = ["l", "launch", "bas"]\n\n'
            '[plugins."manage-accounting@ai-accounting".mcp_servers."bas"]\nenabled = false\n\n'
            '[plugins."search-email-invoices@ai-accounting".mcp_servers."bill-search-app"]\nenabled = false\n'
        )
        updated = windows_mcp.planned_config(old, "py", "l")
        self.assertNotIn('manage-accounting@', updated)
        self.assertNotIn('search-email-invoices@', updated)
        self.assertIn('[plugins."ai-accounting@ai-accounting".mcp_servers."bas"]', updated)
        self.assertIn('[mcp_servers."bas"]', updated)

    def test_old_gmail_server_entries_are_removed(self):
        from scripts.install import windows_mcp
        old = (
            '[mcp_servers."bill-search-app"]\ncommand = "py"\nargs = ["l", "launch", "bill-search-app"]\n'
            'startup_timeout_sec = 180\n\n'
            '[plugins."ai-accounting@ai-accounting".mcp_servers."bill-search-app"]\nenabled = false\n'
        )
        updated = windows_mcp.planned_config(old, "py", "l")
        self.assertNotIn("bill-search-app", updated)
        self.assertIn('[mcp_servers."bas"]', updated)
