#!/usr/bin/env python3
"""Check this computer can run the accounting plugins, and install what is missing.

Plugins added from the Codex plugin list arrive without the two Python packages
they need. `status` reports what is missing in plain words; `install` puts the
packages in a private folder in the Codex home, so nothing else on the computer
changes and plugin updates do not remove them.

Runs on old Pythons on purpose (no newer syntax), so it can say "Python is too
old" instead of crashing.
"""

import argparse
import glob
import importlib
import json
import os
import shutil
import site
import subprocess
import sys

MIN_PYTHON = (3, 11)
# Keep in step with requirements.txt.
PACKAGES = {"pdfplumber": "pdfplumber>=0.11,<0.12", "openpyxl": "openpyxl>=3.1,<4"}
USES = {"pdfplumber": "reading PDF bank statements", "openpyxl": "the Excel review file"}
NODE_PLACES = (
    "/usr/local/bin/node",
    "/opt/homebrew/bin/node",
    "/usr/bin/node",
    "~/.local/bin/node",
    "~/.volta/bin/node",
    "~/n/bin/node",
    os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "nodejs", "node.exe"),
    os.path.join(os.environ.get("APPDATA", "~"), "nvm", "nodejs", "node.exe"),
)
WINDOWS = os.name == "nt"
PYTHON_HELP = (
    "This computer's Python is too old (found {found}; 3.11 or newer is needed). "
    "Download and install Python from https://www.python.org/downloads/ , then start a new chat."
)
SERVERS_HELP = (
    "On Windows the BAS view needs a one-off Codex setting "
    "(no download). After it, quit and reopen Codex."
)
NODE_HELP = (
    "Node.js is not installed. Only the Xero connection needs it; everything else works "
    "without it. Download the LTS installer from https://nodejs.org/ if you want to use Xero."
)


OLD_HELP = (
    "An older version of Nabu is still installed, so some skills show twice. "
    "Setup removes it (your accounting files are not touched). After it, quit and reopen Codex."
)
LEGACY_MARKETPLACE = "ai-accounting"
# Retired names used before the Nabu rename and the earlier per-skill consolidation.
RETIRED_PLUGINS = (
    "ai-accounting",
    "allocate-running-costs", "ato-docs", "classify-transactions", "extract-bankstatements",
    "extract-invoices", "manage-accounting", "match-payments", "prepare-bas",
    "prepare-tax-report", "reconcile-accounts", "review-invoices", "save-invoices",
    "search-email-invoices", "setup-accounting", "setup-xero-mcp", "tax-intake",
    "upload-invoices-drive",
)


def codex_home():
    return os.path.expanduser(os.environ.get("CODEX_HOME") or "~/.codex")


def old_plugins(home=None):
    """Retired accounting plugins still in the Codex config or plugin cache."""
    home = home or codex_home()
    try:
        with open(os.path.join(home, "config.toml"), encoding="utf-8") as handle:
            config = handle.read()
    except OSError:
        config = ""
    cache = os.path.join(home, "plugins", "cache", LEGACY_MARKETPLACE)
    return [name for name in RETIRED_PLUGINS
            if '[plugins."%s@%s"' % (name, LEGACY_MARKETPLACE) in config
            or os.path.isdir(os.path.join(cache, name))]


def remove_old_plugins(names):
    """Uninstall the old plugins with the Codex command. Returns those still left."""
    codex = find_codex()
    if not codex:
        return names
    for name in names:
        subprocess.run([codex, "plugin", "remove", "%s@%s" % (name, LEGACY_MARKETPLACE)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    return old_plugins()


CODEX_APP_COMMAND = "/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex"


def find_codex():
    """The Codex command: on PATH, else the copy inside the Codex Desktop app."""
    found = shutil.which("codex")
    if found:
        return found
    return CODEX_APP_COMMAND if os.access(CODEX_APP_COMMAND, os.X_OK) else None


def private_folder():
    """One folder per Python version: compiled packages do not mix across versions."""
    return os.path.join(codex_home(), "accounting-python", "py%d.%d" % sys.version_info[:2])


def activate():
    """Make privately installed packages importable. Safe to call when none exist."""
    folder = private_folder()
    places = glob.glob(os.path.join(folder, "lib", "python*", "site-packages"))
    places += glob.glob(os.path.join(folder, "Lib", "site-packages"))  # Windows layout
    for path in places:
        if path not in sys.path:
            site.addsitedir(path)


def windows_launcher():
    """windows_mcp from the plugin's install folder, or beside this file when it was copied
    into the Codex home (there is no `scripts` package next to that copy)."""
    try:
        from scripts.install import windows_mcp
    except ImportError:
        import windows_mcp
    return windows_mcp


def has_package(name):
    activate()
    importlib.invalidate_caches()
    try:
        importlib.import_module(name)
        return True
    except Exception:  # A broken install counts as missing.
        return False


def find_node():
    found = shutil.which("node")
    if found:
        return found
    for place in NODE_PLACES:
        place = os.path.expanduser(place)
        if os.access(place, os.X_OK):
            return place
    versions = sorted(glob.glob(os.path.expanduser("~/.nvm/versions/node/*/bin/node")))
    return versions[-1] if versions else None


def status():
    python_ok = sys.version_info[:2] >= MIN_PYTHON
    missing = [name for name in sorted(PACKAGES) if not has_package(name)] if python_ok else sorted(PACKAGES)
    node = find_node()
    messages = []
    if not python_ok:
        messages.append(PYTHON_HELP.format(found="%d.%d" % sys.version_info[:2]))
    elif missing:
        messages.append(
            ("A small helper package needs" if len(missing) == 1 else "Two small helper packages need")
            + " a one-off install (about a minute, needs internet): "
            + "; ".join("%s for %s" % (name, USES[name]) for name in missing) + "."
        )
    if not node:
        messages.append(NODE_HELP)
    old = old_plugins()
    if old:
        messages.append(OLD_HELP)
    servers_ok = True
    if WINDOWS and python_ok:
        windows_mcp = windows_launcher()
        servers_ok = windows_mcp.status()
        if not servers_ok:
            messages.append(SERVERS_HELP)
    return {
        "ready": python_ok and not missing and servers_ok and not old,
        "python": sys.executable,
        "python_version": "%d.%d.%d" % sys.version_info[:3],
        "python_ok": python_ok,
        "missing_packages": missing,
        "can_install_packages": python_ok and (bool(missing) or not servers_ok or bool(old)),
        "windows_servers_ok": servers_ok,
        "old_plugins": old,
        "xero_ready": bool(node),
        "node": node,
        "messages": messages,
    }


def install(*, remove_retired=True):
    """Install the missing packages into the private folder; return the new status."""
    before = status()
    if not before["python_ok"]:
        raise SystemExit(before["messages"][0])
    restart = False
    if remove_retired and before["old_plugins"]:
        left = remove_old_plugins(before["old_plugins"])
        restart = True
        if left:
            raise SystemExit("Could not remove the older Nabu plugins: " + ", ".join(left)
                             + ". Remove them in Codex (Plugins), then quit and reopen Codex.")
    if not before["windows_servers_ok"]:
        windows_mcp = windows_launcher()
        restart = windows_mcp.apply() or restart
    if not before["missing_packages"]:
        return dict(status(), restart_codex=restart)
    folder = private_folder()
    python = os.path.join(folder, "Scripts", "python.exe") if WINDOWS else os.path.join(folder, "bin", "python")
    try:
        if not os.path.exists(python):
            subprocess.run([sys.executable, "-m", "venv", folder], check=True)
        subprocess.run(
            [python, "-m", "pip", "install", "--quiet", "--disable-pip-version-check"]
            + [PACKAGES[name] for name in before["missing_packages"]],
            check=True,
        )
    except (subprocess.CalledProcessError, OSError) as error:
        raise SystemExit(
            "Could not install the helper packages (%s). Check the internet connection and "
            "try again; if it was blocked, allow this one command to use the network and "
            "write to %s." % (error, folder)
        ) from error
    after = dict(status(), restart_codex=restart)
    if after["missing_packages"]:
        raise SystemExit("Installed, but still cannot load: " + ", ".join(after["missing_packages"]))
    return after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("status", "install", "bootstrap"))
    args = parser.parse_args()
    result = status() if args.action == "status" else install(remove_retired=args.action == "install")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
