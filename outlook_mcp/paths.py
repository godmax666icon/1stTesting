"""Keep attachment files inside the configured folder."""

from __future__ import annotations

from pathlib import Path

from outlook_mcp.errors import OutlookMcpError


def resolve_under_root(root: Path, user_path: str) -> Path:
    if not user_path or not str(user_path).strip():
        raise OutlookMcpError("A file path is required.")
    root_resolved = root.expanduser().resolve()
    candidate = Path(user_path).expanduser()
    if not candidate.is_absolute():
        candidate = root_resolved / candidate
    resolved = candidate.resolve()
    try:
        resolved.relative_to(root_resolved)
    except ValueError as exc:
        raise OutlookMcpError(
            f"Path must stay inside the attachment folder: {root_resolved}"
        ) from exc
    return resolved


def ensure_root(root: Path) -> Path:
    resolved = root.expanduser().resolve()
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved
