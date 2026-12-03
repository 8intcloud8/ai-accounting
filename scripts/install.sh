#!/bin/sh
# One-step install of AI Accounting into Codex on a Mac.
# Usage (paste into Terminal):
#   curl -fsSL https://raw.githubusercontent.com/8intcloud8/ai-accounting/main/scripts/install.sh | sh
set -e

REPO="8intcloud8/ai-accounting"
MARKETPLACE="ai-accounting"

codex=""
for candidate in "$(command -v codex 2>/dev/null)" \
    /Applications/Codex.app/Contents/Resources/codex \
    /Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex \
    "$HOME/Applications/Codex.app/Contents/Resources/codex" \
    "$HOME/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex"; do
  if [ -n "$candidate" ] && [ -x "$candidate" ]; then codex="$candidate"; break; fi
done
if [ -z "$codex" ]; then
  echo "Codex was not found. Install the Codex app (or ChatGPT with Codex) first, open it once, then run this again."
  exit 1
fi

# Codex downloads the plugin with git, which comes with Apple's free developer tools.
git_path=$(command -v git 2>/dev/null || true)
if [ -z "$git_path" ] || { [ "$git_path" = /usr/bin/git ] && ! xcode-select -p >/dev/null 2>&1; }; then
  echo "First, Apple's developer tools are needed (free, about 5 minutes)."
  echo "A window will open: click Install and wait for it to finish, then run this command again."
  xcode-select --install >/dev/null 2>&1 || true
  exit 1
fi

echo "Adding AI Accounting to Codex..."
# A repeat add succeeds without fetching. Refresh only an existing marketplace.
marketplace_result=$("$codex" plugin marketplace add "$REPO" --json)
if printf '%s\n' "$marketplace_result" | grep -Eq '"alreadyAdded"[[:space:]]*:[[:space:]]*true'; then
  "$codex" plugin marketplace upgrade "$MARKETPLACE" >/dev/null
fi

echo "Installing AI Accounting..."
"$codex" plugin add "ai-accounting@$MARKETPLACE" >/dev/null

# Before 0.9 every skill was its own plugin; remove those so no skill shows twice.
for old in allocate-running-costs ato-docs classify-transactions extract-bankstatements \
    extract-invoices manage-accounting match-payments prepare-bas prepare-tax-report \
    reconcile-accounts review-invoices save-invoices search-email-invoices setup-accounting \
    setup-xero-mcp tax-intake upload-invoices-drive; do
  "$codex" plugin remove "$old@$MARKETPLACE" >/dev/null 2>&1 || true
done

# Python and Node.js: check first, install only what is missing or too old.
# Downloads come only from python.org and nodejs.org, are checked against the official
# SHA-256 and must be signed by the publisher before macOS installs them.
PY_VERSION="3.14.10"
PY_URL="https://www.python.org/ftp/python/$PY_VERSION/python-$PY_VERSION-macos11.pkg"
PY_SHA="286c7018aa2730f6747ca433dccdc2b31be45f078a9ea0ffa44d5f06368fd2d7"
PY_TEAM="BMM5U3QVKW"   # Python Software Foundation
NODE_VERSION="26.14.0"
NODE_URL="https://nodejs.org/dist/v$NODE_VERSION/node-v$NODE_VERSION.pkg"
NODE_SHA="bcc0f65ebcb2df4725584cb2236ce33cdb8671e08ae77ef6de6461ec239f65a0"
NODE_TEAM="HX7739G8FX" # Node.js Foundation

has_python() {
  for py in python3.14 python3.13 python3.12 python3.11 python3 /usr/local/bin/python3 /opt/homebrew/bin/python3; do
    if command -v "$py" >/dev/null 2>&1 && "$py" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
      return 0
    fi
  done
  return 1
}

has_node() {
  command -v node >/dev/null 2>&1 && node -e \
    'const [a,b]=process.versions.node.split(".").map(Number);process.exit(a>22||(a===22&&b>=12)?0:1)' 2>/dev/null
}

# install_pkg <name> <url> <sha256> <team id>
install_pkg() {
  folder=$(mktemp -d) || return 1
  file="$folder/installer.pkg"
  echo "Downloading $1..."
  if ! curl -fsSL "$2" -o "$file"; then
    echo "Could not download $1."
    rm -rf "$folder"; return 1
  fi
  if [ "$(shasum -a 256 "$file" | cut -d' ' -f1)" != "$3" ]; then
    echo "The $1 download did not match the official checksum, so it was not installed."
    rm -rf "$folder"; return 1
  fi
  if ! signature=$(/usr/sbin/pkgutil --check-signature "$file") ||
      ! printf '%s\n' "$signature" | grep -Fq "($4)"; then
    echo "The $1 download is not signed by its publisher, so it was not installed."
    rm -rf "$folder"; return 1
  fi
  echo "Installing $1. Your Mac may ask for the password you log in with."
  if ! sudo /usr/sbin/installer -pkg "$file" -target / >/dev/null; then
    rm -rf "$folder"; return 1
  fi
  rm -rf "$folder"
}

ask_yes() {  # stdin is this script when piped from curl, so read the answer from the terminal
  [ -r /dev/tty ] || return 1
  printf "%s [Y/n] " "$1" >/dev/tty
  read -r answer </dev/tty || return 1
  case "$answer" in [Nn]*) return 1 ;; *) return 0 ;; esac
}

echo
if has_python; then
  echo "Python: already installed."
elif install_pkg "Python $PY_VERSION" "$PY_URL" "$PY_SHA" "$PY_TEAM" && has_python; then
  # python.org's Python needs its certificate step before it can open secure websites.
  certs="/Applications/Python ${PY_VERSION%.*}/Install Certificates.command"
  [ -x "$certs" ] && "$certs" >/dev/null 2>&1 || true
  echo "Python: installed."
else
  echo "Python could not be installed. Get it from https://www.python.org/downloads/ instead."
  exit 1
fi

if has_node; then
  echo "Node.js: already installed."
elif ask_yes "Node.js is only needed to find invoices in Gmail or use Xero. Install it now?"; then
  install_pkg "Node.js $NODE_VERSION" "$NODE_URL" "$NODE_SHA" "$NODE_TEAM" && has_node && echo "Node.js: installed." \
    || echo "Node.js could not be installed. Get the LTS version from https://nodejs.org/ instead."
else
  echo "Node.js: skipped (only needed for Gmail or Xero; run this again to add it later)."
fi

echo
echo "Done. Quit Codex completely and open it again."
echo "Then start a new chat and type: Set up my accounting"
