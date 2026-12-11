#!/usr/bin/env python3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # plugin root holds the `scripts` package

from scripts.xero.xero_auth import main

if __name__ == '__main__':
    sys.exit(main(['setup', *sys.argv[1:]]))
