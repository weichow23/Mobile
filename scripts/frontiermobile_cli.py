#!/usr/bin/env python3
"""Compatibility shim delegating to canonical `frontiermobile.cli:main`."""

from frontiermobile.cli import compute_harness_fingerprint, main, write_submission_contract

__all__ = ["main", "compute_harness_fingerprint", "write_submission_contract"]

if __name__ == "__main__":
    raise SystemExit(main())
