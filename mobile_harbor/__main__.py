"""Entrypoint for `python -m mobile_harbor`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
