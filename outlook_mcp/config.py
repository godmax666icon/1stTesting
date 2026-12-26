"""Runtime settings for the Outlook Classic MCP server."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _flag(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    return int(raw)


@dataclass(frozen=True)
class Settings:
    backend: str
    allow_send: bool
    read_only: bool
    attachment_root: Path
    max_body_chars: int
    max_list: int
    com_timeout_seconds: int

    @property
    def can_write(self) -> bool:
        return not self.read_only

    @property
    def can_send(self) -> bool:
        return self.can_write and self.allow_send


def load_settings() -> Settings:
    root = os.environ.get("OUTLOOK_MCP_ATTACHMENT_ROOT", "").strip()
    attachment_root = Path(root) if root else Path.home() / "outlook-mcp-files"
    backend = os.environ.get("OUTLOOK_MCP_BACKEND", "outlook").strip().lower() or "outlook"
    if backend not in {"outlook", "mock"}:
        raise ValueError("OUTLOOK_MCP_BACKEND must be 'outlook' or 'mock'.")
    return Settings(
        backend=backend,
        allow_send=_flag("OUTLOOK_MCP_ALLOW_SEND", False),
        read_only=_flag("OUTLOOK_MCP_READ_ONLY", False),
        attachment_root=attachment_root,
        max_body_chars=_int("OUTLOOK_MCP_MAX_BODY", 20000),
        max_list=_int("OUTLOOK_MCP_MAX_LIST", 100),
        com_timeout_seconds=_int("OUTLOOK_MCP_COM_TIMEOUT", 90),
    )
