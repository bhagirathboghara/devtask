"""Allows running the tool with ``python -m devtask``."""
import sys

from devtask.cli.app import main

if __name__ == "__main__":
    sys.exit(main())
