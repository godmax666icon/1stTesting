"""Shared mail-rule matching for the mock backend and tests."""

from __future__ import annotations

from typing import Any


def _contains_any(haystack: str, needles: list[str] | None) -> bool:
    if not needles:
        return True
    text = (haystack or "").lower()
    return any(needle.lower() in text for needle in needles if needle)


def mail_matches(mail: dict[str, Any], conditions: dict[str, Any]) -> bool:
    from_addresses = conditions.get("from_addresses") or []
    subject_contains = conditions.get("subject_contains") or []
    body_contains = conditions.get("body_contains") or []
    if from_addresses:
        sender = f"{mail.get('sender_email', '')} {mail.get('sender', '')}".lower()
        if not any(address.lower() in sender for address in from_addresses if address):
            return False
    if not _contains_any(str(mail.get("subject", "")), subject_contains):
        return False
    if not _contains_any(str(mail.get("body", "")), body_contains):
        return False
    return True


def require_conditions(conditions: dict[str, Any]) -> None:
    if not any(
        conditions.get(key)
        for key in ("from_addresses", "subject_contains", "body_contains")
    ):
        raise ValueError(
            "A move rule needs at least one condition: from_addresses, subject_contains, or body_contains."
        )
