#!/bin/sh
# Start the Xero MCP server. Before Xero is set up it offers one status tool, so Codex
# always starts it cleanly. GUI-started hosts get a bare PATH, so add the usual places.
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin"
export PATH
for p in python3.13 python3.12 python3.11 python3 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
  command -v "$p" >/dev/null 2>&1 || continue
  "$p" -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null || continue
  exec "$p" "$DIR/scripts/xero_auth.py" serve "$@"
done
echo "xero: Python 3 is needed" >&2
exit 127
