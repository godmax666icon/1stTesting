from pathlib import Path

import pytest

from outlook_mcp.config import Settings, load_settings
from outlook_mcp.errors import OutlookMcpError
from outlook_mcp.mock_backend import MockBackend
from outlook_mcp.paths import resolve_under_root


def make_backend(tmp_path: Path, allow_send: bool = False) -> MockBackend:
    settings = Settings(
        backend="mock",
        allow_send=allow_send,
        read_only=False,
        attachment_root=tmp_path,
        max_body_chars=20000,
        max_list=100,
        com_timeout_seconds=30,
    )
    return MockBackend(settings)


def test_send_is_allowed_unless_explicitly_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OUTLOOK_MCP_ALLOW_SEND", raising=False)
    assert load_settings().allow_send is True
    monkeypatch.setenv("OUTLOOK_MCP_ALLOW_SEND", "0")
    assert load_settings().allow_send is False


def test_search_and_read_seed_mail(tmp_path: Path) -> None:
    backend = make_backend(tmp_path)
    found = backend.search_mails(query="invoice")
    assert found["count"] == 1
    mail = backend.get_mail(found["mails"][0]["id"])
    assert "1042" in mail["body"]
    assert mail["unread"] is True


def test_draft_reply_does_not_send(tmp_path: Path) -> None:
    backend = make_backend(tmp_path)
    mail_id = backend.list_mails()["mails"][0]["id"]
    draft = backend.reply_mail(mail_id, "Thanks, filed.")
    assert draft["draft"] is True
    assert draft["folder"] == "drafts"
    sent = backend.list_mails(folder="sent")
    assert sent["count"] == 0


def test_move_changes_id_and_folder(tmp_path: Path) -> None:
    backend = make_backend(tmp_path)
    backend.create_folder("Accounts", "inbox")
    mail_id = backend.search_mails(query="invoice")["mails"][0]["id"]
    moved = backend.move_mail(mail_id, "accounts")
    assert moved["id"] != mail_id
    assert moved["folder"] == "accounts"
    assert backend.get_mail(moved["id"])["subject"] == "Invoice 1042"


def test_move_rules_for_two_cases(tmp_path: Path) -> None:
    backend = make_backend(tmp_path)
    backend.create_folder("Rule A")
    backend.create_folder("Rule B")
    rule_a = backend.create_move_rule(
        "Rule A",
        "rule-a",
        from_addresses=["accounts@example.com"],
    )
    rule_b = backend.create_move_rule(
        "Rule B",
        "rule-b",
        subject_contains=["lunch"],
    )
    assert rule_a["move_to_folder"] == "rule-a"
    assert rule_b["conditions"]["subject_contains"] == ["lunch"]

    preview = backend.apply_move("rule-a", from_addresses=["accounts@example.com"], dry_run=True)
    assert preview["matched"] == 1
    assert backend.search_mails(query="invoice", folder="inbox")["count"] == 1

    applied = backend.apply_move("rule-a", from_addresses=["accounts@example.com"], dry_run=False)
    assert applied["matched"] == 1
    assert backend.search_mails(query="invoice", folder="rule-a")["count"] == 1
    assert backend.search_mails(query="lunch", folder="inbox")["count"] == 1


def test_rule_requires_a_condition(tmp_path: Path) -> None:
    backend = make_backend(tmp_path)
    backend.create_folder("Somewhere")
    with pytest.raises(OutlookMcpError):
        backend.create_move_rule("Empty", "somewhere")


def test_attachment_path_cannot_escape_root(tmp_path: Path) -> None:
    with pytest.raises(OutlookMcpError):
        resolve_under_root(tmp_path, str(tmp_path.parent / "outside.txt"))


def test_list_events_skips_history_outside_the_requested_range(tmp_path: Path) -> None:
    backend = make_backend(tmp_path)
    backend.create_event("Old planning", "1982-04-01T09:00:00", "1982-04-01T10:00:00")
    backend.create_event("Archive review", "2012-06-01T09:00:00", "2012-06-01T10:00:00")
    current = backend.create_event("Current review", "2026-12-29T10:00:00", "2026-12-29T11:30:00", "Room 2")

    listed = backend.list_events(limit=100, start="2026-12-26", end="2026-12-29")
    subjects = [event["subject"] for event in listed["events"]]
    assert subjects == ["Current review"]
    assert listed["events"][0]["id"] == current["id"]

    today = backend.list_events(limit=100, start="2026-12-26", end="2026-12-26")
    assert today["count"] == 0


def test_calendar_contact_and_task(tmp_path: Path) -> None:
    backend = make_backend(tmp_path)
    event = backend.create_event("Review", "2026-12-28T09:00:00", "2026-12-28T09:30:00", "Room 2")
    assert backend.get_event(event["id"])["location"] == "Room 2"
    contact = backend.create_contact("Pat Lee", "pat@example.com", "Example")
    assert backend.search_contacts("pat")["count"] == 1
    task = backend.create_task("File invoice", "2026-12-29")
    backend.complete_task(task["id"])
    assert backend.list_tasks()["count"] == 0
    assert backend.list_tasks(include_complete=True)["count"] == 1
    backend.delete_contact(contact["id"])
    backend.delete_event(event["id"])
    backend.delete_task(task["id"])
