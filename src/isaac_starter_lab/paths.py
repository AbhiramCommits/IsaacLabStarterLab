"""How paths are shown in reports and logs."""

from __future__ import annotations

from pathlib import Path


def shown_path(path: str | Path) -> str:
    """Return the path relative to the current folder when it is inside it."""
    absolute = Path(path).resolve()
    cwd = Path.cwd().resolve()
    return str(absolute.relative_to(cwd)) if absolute.is_relative_to(cwd) else str(path)
