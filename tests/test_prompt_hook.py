"""The UserPromptSubmit hook sends how-to-do-BAS questions to the guide skill and stays quiet otherwise."""
import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASKS = ("how to do bas", "how to do bas for the first time", "How do I do my BAS?",
        "what is the process to do the BAS?", "How do I do my tax return?", "how do I lodge my BAS",
        "what are the steps for a BAS", "I'm new to BAS, where do I start?")
OTHER = ("show my BAS", "manage my BAS", "how much GST do I owe on my BAS", "classify my transactions",
         "set up my accounting", "how do I connect Xero")


def run(command, prompt):
    payload = json.dumps({"cwd": "/work/bas-folder", "hook_event_name": "UserPromptSubmit", "prompt": prompt})
    env = {**os.environ, "PLUGIN_ROOT": str(ROOT)}
    return subprocess.run(command, input=payload, capture_output=True, text=True, env=env,
                          timeout=20, check=True).stdout


class PromptHookTests(unittest.TestCase):
    def check(self, command):
        for prompt in ASKS:
            with self.subTest(prompt=prompt):
                out = run(command, prompt)
                self.assertIn("how-to-do-bas-or-tax-return", out)
                self.assertIn("Do not write your own steps", out)
        for prompt in OTHER:
            with self.subTest(prompt=prompt):
                self.assertEqual(run(command, prompt).strip(), "")

    @unittest.skipUnless(shutil.which("sh"), "no sh")
    def test_sh_hook(self):
        self.check(["sh", str(ROOT / "scripts/hooks/route_prompt.sh")])

    @unittest.skipUnless(shutil.which("pwsh") or shutil.which("powershell"), "no PowerShell")
    def test_powershell_hook(self):
        shell = shutil.which("pwsh") or shutil.which("powershell")
        self.check([shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                    str(ROOT / "scripts/hooks/route_prompt.ps1")])

    def test_plugin_declares_the_hook(self):
        manifest = json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["hooks"], "./hooks/hooks.json")
        hooks = json.loads((ROOT / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
        handler = hooks["UserPromptSubmit"][0]["hooks"][0]
        self.assertIn("route_prompt.sh", handler["command"])
        self.assertIn("route_prompt.ps1", handler["commandWindows"])
        self.assertLessEqual(handler["timeout"], 10)


if __name__ == "__main__":
    unittest.main()
