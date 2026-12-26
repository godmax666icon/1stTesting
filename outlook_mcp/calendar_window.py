"""Date window used when listing calendar events."""

from __future__ import annotations

from datetime import datetime, timedelta

from outlook_mcp.errors import OutlookMcpError

DEFAULT_DAYS = 30


def parse_when(value: str, *, end_of_day: bool = False) -> datetime:
    text = (value or "").strip()
    if not text:
        raise OutlookMcpError("A calendar date is required.")
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise OutlookMcpError(
            "Use an ISO date or date-time, for example 2026-12-26 or 2026-12-26T10:00:00."
        ) from exc
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone().replace(tzinfo=None)
    if end_of_day and len(value.strip()) <= 10:
        parsed = parsed + timedelta(days=1)
    return parsed


def resolve_window(start: str | None, end: str | None, now: datetime | None = None) -> tuple[datetime, datetime]:
    current = now or datetime.now()
    window_start = parse_when(start) if start else current.replace(hour=0, minute=0, second=0, microsecond=0)
    if end:
        window_end = parse_when(end, end_of_day=True)
    else:
        window_end = window_start + timedelta(days=DEFAULT_DAYS)
    if window_end <= window_start:
        raise OutlookMcpError("Calendar end must be after calendar start.")
    return window_start, window_end


def overlaps(event_start: datetime, event_end: datetime, window_start: datetime, window_end: datetime) -> bool:
    return event_end > window_start and event_start < window_end


def as_datetime(value: object) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            return value.astimezone().replace(tzinfo=None)
        return value
    try:
        return parse_when(str(value))
    except OutlookMcpError:
        return None
