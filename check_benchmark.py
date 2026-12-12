"""Backward-compatible CLI for the shared benchmark schema validator."""

from src.benchmark.schema import main


if __name__ == "__main__":
    raise SystemExit(main())
