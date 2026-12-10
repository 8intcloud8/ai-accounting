#!/bin/sh
# Codex starts the server with no arguments. The setup skill uses this same launcher
# explicitly for status, browser consent and verification.
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:$HOME/.local/bin:$HOME/.pyenv/shims"
export PATH
case "${1:-}" in
  "") set -- serve ;;
  serve|setup|status|verify) ;;
  *) echo "xero: expected serve, setup, status or verify" >&2; exit 2 ;;
esac
for p in python3.14 python3.13 python3.12 python3.11 python3 \
         /opt/homebrew/bin/python3 /usr/local/bin/python3 \
         /Library/Frameworks/Python.framework/Versions/3.1*/bin/python3 \
         "$HOME"/.pyenv/versions/3.1*/bin/python3; do
  command -v "$p" >/dev/null 2>&1 || continue
  "$p" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null || continue
  exec "$p" "$DIR/scripts/xero/xero_auth.py" "$@"
done
echo "xero: Python 3.11 or newer is needed" >&2
exit 127
