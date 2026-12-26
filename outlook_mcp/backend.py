"""Select the Outlook COM backend or the in-memory mock."""

from __future__ import annotations

from outlook_mcp.config import Settings, load_settings
from outlook_mcp.mock_backend import MockBackend


def create_backend(settings: Settings | None = None):
    settings = settings or load_settings()
    if settings.backend == "mock":
        return MockBackend(settings)
    from outlook_mcp.outlook_backend import OutlookBackend

    return OutlookBackend(settings)
