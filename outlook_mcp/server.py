"""MCP tools for Outlook Classic."""

from __future__ import annotations

from typing import Any

from mcp.server import MCPServer

from outlook_mcp.backend import create_backend
from outlook_mcp.config import load_settings
from outlook_mcp.errors import OutlookMcpError

mcp = MCPServer(
    "outlook-classic",
    instructions=(
        "This server operates Outlook Classic on the local Windows PC. "
        "Move rules are taught by the user; do not invent Rule A or Rule B. "
        "When the user teaches a move rule, restate the name, conditions, and destination folder, "
        "preview existing matches with apply_move and dry_run true, then create the Outlook rule "
        "with create_move_rule. Move mail that is already in the folder only after the user confirms. "
        "Create a missing destination folder only after the user agrees. "
        "Sending is allowed. Send only when the user asks to send. Set OUTLOOK_MCP_ALLOW_SEND=0 to save drafts instead."
    ),
)
_settings = load_settings()
_backend = None


def get_backend():
    global _backend
    if _backend is None:
        _backend = create_backend(_settings)
    return _backend


def reset_backend() -> None:
    global _backend, _settings
    _settings = load_settings()
    _backend = None


def _run(fn, *args, **kwargs) -> dict[str, Any]:
    try:
        result = fn(*args, **kwargs)
    except OutlookMcpError as exc:
        return {"ok": False, "error": str(exc)}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
    if isinstance(result, dict):
        result.setdefault("ok", True)
        return result
    return {"ok": True, "result": result}


def _require_write() -> None:
    if not _settings.can_write:
        raise OutlookMcpError("This server is read-only. Unset OUTLOOK_MCP_READ_ONLY to change the mailbox.")


def _require_send() -> None:
    _require_write()
    if not _settings.can_send:
        raise OutlookMcpError(
            "Sending is off. Save a draft for review, or set OUTLOOK_MCP_ALLOW_SEND=1 to let the agent send."
        )


@mcp.tool()
def outlook_status() -> dict[str, Any]:
    """Check the Outlook Classic connection, mailbox, and send policy."""
    return _run(get_backend().status)


@mcp.tool()
def list_folders() -> dict[str, Any]:
    """List mailbox folders, including nested folders."""
    return _run(get_backend().list_folders)


@mcp.tool()
def create_folder(name: str, parent: str = "inbox") -> dict[str, Any]:
    """Create a mail folder under a parent folder. Parent may be inbox or a folder path."""
    def work():
        _require_write()
        return get_backend().create_folder(name, parent)

    return _run(work)


@mcp.tool()
def list_mails(folder: str = "inbox", unread_only: bool = False, limit: int = 25) -> dict[str, Any]:
    """List recent messages in a folder. Returns headers only, not the body."""
    return _run(get_backend().list_mails, folder, unread_only, limit)


@mcp.tool()
def search_mails(
    query: str = "",
    folder: str = "inbox",
    from_address: str = "",
    unread_only: bool = False,
    limit: int = 25,
) -> dict[str, Any]:
    """Search messages by text, sender, folder, and unread state."""
    return _run(get_backend().search_mails, query, folder, from_address, unread_only, limit)


@mcp.tool()
def get_mail(mail_id: str, include_body: bool = True) -> dict[str, Any]:
    """Read one message, including body and attachment names. mail_id is the Outlook EntryID."""
    return _run(get_backend().get_mail, mail_id, include_body)


@mcp.tool()
def create_draft(to: str, subject: str, body: str, cc: str = "", bcc: str = "") -> dict[str, Any]:
    """Save a new message in Drafts without sending it."""
    def work():
        _require_write()
        return get_backend().create_draft(to, subject, body, cc, bcc)

    return _run(work)


@mcp.tool()
def update_draft(
    mail_id: str,
    to: str | None = None,
    subject: str | None = None,
    body: str | None = None,
    cc: str | None = None,
) -> dict[str, Any]:
    """Update a draft. Omitted fields stay unchanged."""
    def work():
        _require_write()
        return get_backend().update_draft(mail_id, to, subject, body, cc)

    return _run(work)


@mcp.tool()
def send_draft(mail_id: str) -> dict[str, Any]:
    """Send an existing draft. Blocked when OUTLOOK_MCP_ALLOW_SEND=0."""
    def work():
        _require_send()
        return get_backend().send_draft(mail_id)

    return _run(work)


@mcp.tool()
def send_mail(to: str, subject: str, body: str, cc: str = "", bcc: str = "") -> dict[str, Any]:
    """Send a new message immediately. Blocked when OUTLOOK_MCP_ALLOW_SEND=0."""
    def work():
        _require_send()
        return get_backend().send_mail(to, subject, body, cc, bcc)

    return _run(work)


@mcp.tool()
def reply_mail(mail_id: str, body: str, reply_all: bool = False, send: bool = False) -> dict[str, Any]:
    """Reply to a message. Saves a draft unless send is true and sending is allowed."""
    def work():
        _require_write()
        if send:
            _require_send()
        return get_backend().reply_mail(mail_id, body, reply_all, send)

    return _run(work)


@mcp.tool()
def forward_mail(mail_id: str, to: str, body: str = "", send: bool = False) -> dict[str, Any]:
    """Forward a message. Saves a draft unless send is true and sending is allowed."""
    def work():
        _require_write()
        if send:
            _require_send()
        return get_backend().forward_mail(mail_id, to, body, send)

    return _run(work)


@mcp.tool()
def move_mail(mail_id: str, folder: str) -> dict[str, Any]:
    """Move a message to another folder. The EntryID changes after the move."""
    def work():
        _require_write()
        return get_backend().move_mail(mail_id, folder)

    return _run(work)


@mcp.tool()
def copy_mail(mail_id: str, folder: str) -> dict[str, Any]:
    """Copy a message to another folder."""
    def work():
        _require_write()
        return get_backend().copy_mail(mail_id, folder)

    return _run(work)


@mcp.tool()
def delete_mail(mail_id: str, hard_delete: bool = False) -> dict[str, Any]:
    """Delete a message. By default it moves to Deleted Items."""
    def work():
        _require_write()
        return get_backend().delete_mail(mail_id, hard_delete)

    return _run(work)


@mcp.tool()
def mark_mail(mail_id: str, unread: bool | None = None, importance: str | None = None) -> dict[str, Any]:
    """Mark a message read or unread, and optionally set importance to low, normal, or high."""
    def work():
        _require_write()
        return get_backend().mark_mail(mail_id, unread, importance)

    return _run(work)


@mcp.tool()
def list_attachments(mail_id: str) -> dict[str, Any]:
    """List attachment names and sizes for a message."""
    return _run(get_backend().list_attachments, mail_id)


@mcp.tool()
def save_attachment(mail_id: str, index: int, path: str) -> dict[str, Any]:
    """Save one attachment under the attachment folder. index starts at 1."""
    def work():
        _require_write()
        return get_backend().save_attachment(mail_id, index, path)

    return _run(work)


@mcp.tool()
def add_attachment(mail_id: str, path: str) -> dict[str, Any]:
    """Attach a file from the attachment folder to a draft."""
    def work():
        _require_write()
        return get_backend().add_attachment(mail_id, path)

    return _run(work)


@mcp.tool()
def list_rules() -> dict[str, Any]:
    """List Outlook inbox rules for the default mailbox."""
    return _run(get_backend().list_rules)


@mcp.tool()
def create_move_rule(
    name: str,
    move_to_folder: str,
    from_addresses: list[str] | None = None,
    subject_contains: list[str] | None = None,
    body_contains: list[str] | None = None,
    enabled: bool = True,
    stop_processing: bool = True,
    mark_read: bool = False,
) -> dict[str, Any]:
    """Create an Outlook rule that moves matching incoming mail to a folder.

    At least one condition is required. Use this for standing rules such as rule A and rule B.
    """
    def work():
        _require_write()
        return get_backend().create_move_rule(
            name,
            move_to_folder,
            from_addresses,
            subject_contains,
            body_contains,
            enabled,
            stop_processing,
            mark_read,
        )

    return _run(work)


@mcp.tool()
def set_rule_enabled(name: str, enabled: bool) -> dict[str, Any]:
    """Turn an Outlook rule on or off."""
    def work():
        _require_write()
        return get_backend().set_rule_enabled(name, enabled)

    return _run(work)


@mcp.tool()
def delete_rule(name: str) -> dict[str, Any]:
    """Delete an Outlook rule by name."""
    def work():
        _require_write()
        return get_backend().delete_rule(name)

    return _run(work)


@mcp.tool()
def apply_move(
    move_to_folder: str,
    folder: str = "inbox",
    from_addresses: list[str] | None = None,
    subject_contains: list[str] | None = None,
    body_contains: list[str] | None = None,
    limit: int = 50,
    dry_run: bool = True,
    mark_read: bool = False,
) -> dict[str, Any]:
    """Move mail already in a folder when it matches the same conditions as a move rule.

    dry_run defaults to true and only lists matches. Set dry_run to false to move them.
    """
    def work():
        if not dry_run:
            _require_write()
        return get_backend().apply_move(
            move_to_folder,
            folder,
            from_addresses,
            subject_contains,
            body_contains,
            limit,
            dry_run,
            mark_read,
        )

    return _run(work)


@mcp.tool()
def list_events(limit: int = 25, start: str | None = None, end: str | None = None) -> dict[str, Any]:
    """List calendar events in a date range.

    start and end accept YYYY-MM-DD or an ISO date-time. A date-only end includes that whole day.
    If start is omitted, the range begins today. If end is omitted, the range covers the next 30 days.
    """
    return _run(get_backend().list_events, limit, start, end)


@mcp.tool()
def get_event(event_id: str) -> dict[str, Any]:
    """Read one calendar event."""
    return _run(get_backend().get_event, event_id)


@mcp.tool()
def create_event(subject: str, start: str, end: str, location: str = "", body: str = "") -> dict[str, Any]:
    """Create a calendar appointment. This does not send meeting invitations."""
    def work():
        _require_write()
        return get_backend().create_event(subject, start, end, location, body)

    return _run(work)


@mcp.tool()
def update_event(
    event_id: str,
    subject: str | None = None,
    start: str | None = None,
    end: str | None = None,
    location: str | None = None,
    body: str | None = None,
) -> dict[str, Any]:
    """Update a calendar appointment."""
    def work():
        _require_write()
        return get_backend().update_event(event_id, subject, start, end, location, body)

    return _run(work)


@mcp.tool()
def delete_event(event_id: str) -> dict[str, Any]:
    """Delete a calendar event."""
    def work():
        _require_write()
        return get_backend().delete_event(event_id)

    return _run(work)


@mcp.tool()
def search_contacts(query: str = "", limit: int = 25) -> dict[str, Any]:
    """Search contacts by name, email, or company."""
    return _run(get_backend().search_contacts, query, limit)


@mcp.tool()
def get_contact(contact_id: str) -> dict[str, Any]:
    """Read one contact."""
    return _run(get_backend().get_contact, contact_id)


@mcp.tool()
def create_contact(name: str, email: str = "", company: str = "", phone: str = "") -> dict[str, Any]:
    """Create a contact."""
    def work():
        _require_write()
        return get_backend().create_contact(name, email, company, phone)

    return _run(work)


@mcp.tool()
def update_contact(
    contact_id: str,
    name: str | None = None,
    email: str | None = None,
    company: str | None = None,
    phone: str | None = None,
) -> dict[str, Any]:
    """Update a contact."""
    def work():
        _require_write()
        return get_backend().update_contact(contact_id, name, email, company, phone)

    return _run(work)


@mcp.tool()
def delete_contact(contact_id: str) -> dict[str, Any]:
    """Delete a contact."""
    def work():
        _require_write()
        return get_backend().delete_contact(contact_id)

    return _run(work)


@mcp.tool()
def list_tasks(include_complete: bool = False, limit: int = 25) -> dict[str, Any]:
    """List tasks. Completed tasks are hidden unless include_complete is true."""
    return _run(get_backend().list_tasks, include_complete, limit)


@mcp.tool()
def get_task(task_id: str) -> dict[str, Any]:
    """Read one task."""
    return _run(get_backend().get_task, task_id)


@mcp.tool()
def create_task(subject: str, due: str = "", body: str = "") -> dict[str, Any]:
    """Create a task."""
    def work():
        _require_write()
        return get_backend().create_task(subject, due, body)

    return _run(work)


@mcp.tool()
def update_task(
    task_id: str,
    subject: str | None = None,
    due: str | None = None,
    body: str | None = None,
) -> dict[str, Any]:
    """Update a task."""
    def work():
        _require_write()
        return get_backend().update_task(task_id, subject, due, body)

    return _run(work)


@mcp.tool()
def complete_task(task_id: str) -> dict[str, Any]:
    """Mark a task complete."""
    def work():
        _require_write()
        return get_backend().complete_task(task_id)

    return _run(work)


@mcp.tool()
def delete_task(task_id: str) -> dict[str, Any]:
    """Delete a task."""
    def work():
        _require_write()
        return get_backend().delete_task(task_id)

    return _run(work)


@mcp.prompt()
def teach_move_rule(instruction: str) -> str:
    """Use this when the user teaches a move rule, such as Rule A or Rule B."""
    return (
        "The user is teaching a mailbox move rule. Follow the instruction exactly and do not add conditions they did not give.\n\n"
        f"{instruction}\n\n"
        "Steps:\n"
        "1. Restate the rule name, what mail it matches, and the destination folder. Ask if any of those is missing.\n"
        "2. Call list_folders. If the destination folder does not exist, ask before creating it.\n"
        "3. Call apply_move with dry_run true and show the matching messages already in the folder.\n"
        "4. Call create_move_rule so mail that arrives later follows the same rule.\n"
        "5. Move the existing matches only after the user confirms the preview.\n"
        "6. Do not send mail. Save a draft if a reply is needed."
    )


def main() -> None:
    mcp.run()
