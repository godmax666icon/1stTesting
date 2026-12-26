"""In-memory Outlook stand-in used for tests and machines without Outlook."""

from __future__ import annotations

import itertools
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any

from outlook_mcp.calendar_window import as_datetime, overlaps, resolve_window
from outlook_mcp.config import Settings
from outlook_mcp.errors import OutlookMcpError
from outlook_mcp.matching import mail_matches, require_conditions
from outlook_mcp.paths import ensure_root, resolve_under_root


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class MockBackend:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._ids = itertools.count(1)
        self.folders = {
            "inbox": {"id": "inbox", "name": "Inbox", "path": "Inbox", "well_known": "inbox"},
            "drafts": {"id": "drafts", "name": "Drafts", "path": "Drafts", "well_known": "drafts"},
            "sent": {"id": "sent", "name": "Sent Items", "path": "Sent Items", "well_known": "sent"},
            "deleted": {"id": "deleted", "name": "Deleted Items", "path": "Deleted Items", "well_known": "deleted"},
            "junk": {"id": "junk", "name": "Junk Email", "path": "Junk Email", "well_known": "junk"},
        }
        self.mails: dict[str, dict[str, Any]] = {}
        self.rules: list[dict[str, Any]] = []
        self.events: dict[str, dict[str, Any]] = {}
        self.contacts: dict[str, dict[str, Any]] = {}
        self.tasks: dict[str, dict[str, Any]] = {}
        self._seed()

    def _new_id(self, prefix: str) -> str:
        return f"{prefix}-{next(self._ids)}"

    def _seed(self) -> None:
        self._store_mail(
            folder="inbox",
            subject="Invoice 1042",
            sender="Accounts",
            sender_email="accounts@example.com",
            body="Please file invoice 1042.",
            unread=True,
        )
        self._store_mail(
            folder="inbox",
            subject="Team lunch",
            sender="Pat Lee",
            sender_email="pat@example.com",
            body="Lunch is on Friday.",
            unread=False,
        )

    def _store_mail(self, **fields: Any) -> dict[str, Any]:
        mail_id = self._new_id("mail")
        mail = {
            "id": mail_id,
            "folder": fields.get("folder", "inbox"),
            "subject": fields.get("subject", ""),
            "sender": fields.get("sender", ""),
            "sender_email": fields.get("sender_email", ""),
            "to": fields.get("to", "me@example.com"),
            "cc": fields.get("cc", ""),
            "received": fields.get("received", _now()),
            "unread": fields.get("unread", True),
            "importance": fields.get("importance", "normal"),
            "body": fields.get("body", ""),
            "attachments": fields.get("attachments", []),
            "draft": fields.get("draft", False),
        }
        self.mails[mail_id] = mail
        return mail

    def _folder_key(self, folder: str | None) -> str:
        if not folder:
            return "inbox"
        needle = folder.strip().lower().replace("\\", "/")
        aliases = {
            "inbox": "inbox",
            "drafts": "drafts",
            "sent": "sent",
            "sent items": "sent",
            "deleted": "deleted",
            "deleted items": "deleted",
            "junk": "junk",
            "junk email": "junk",
        }
        if needle in aliases:
            return aliases[needle]
        for key, info in self.folders.items():
            if needle in {key, info["name"].lower(), info["path"].lower()}:
                return key
        raise OutlookMcpError(f"Folder not found: {folder}")

    def _mail(self, mail_id: str) -> dict[str, Any]:
        mail = self.mails.get(mail_id)
        if mail is None:
            raise OutlookMcpError(f"Mail not found: {mail_id}")
        return mail

    def _summary(self, mail: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": mail["id"],
            "folder": mail["folder"],
            "subject": mail["subject"],
            "sender": mail["sender"],
            "sender_email": mail["sender_email"],
            "to": mail["to"],
            "received": mail["received"],
            "unread": mail["unread"],
            "importance": mail["importance"],
            "has_attachments": bool(mail["attachments"]),
            "draft": mail["draft"],
        }

    def status(self) -> dict[str, Any]:
        return {
            "ok": True,
            "backend": "mock",
            "outlook_version": "mock",
            "profile": "Mock Profile",
            "mailbox": "me@example.com",
            "allow_send": self.settings.allow_send,
            "read_only": self.settings.read_only,
            "attachment_root": str(self.settings.attachment_root),
        }

    def list_folders(self) -> dict[str, Any]:
        return {"folders": list(self.folders.values())}

    def create_folder(self, name: str, parent: str | None = None) -> dict[str, Any]:
        parent_key = self._folder_key(parent or "inbox")
        folder_id = name.strip().lower().replace(" ", "-")
        if not folder_id:
            raise OutlookMcpError("Folder name is required.")
        path = f"{self.folders[parent_key]['path']}/{name.strip()}"
        self.folders[folder_id] = {
            "id": folder_id,
            "name": name.strip(),
            "path": path,
            "well_known": None,
        }
        return self.folders[folder_id]

    def list_mails(
        self,
        folder: str | None = None,
        unread_only: bool = False,
        limit: int = 25,
    ) -> dict[str, Any]:
        key = self._folder_key(folder)
        limit = max(1, min(limit, self.settings.max_list))
        items = [
            self._summary(mail)
            for mail in self.mails.values()
            if mail["folder"] == key and (mail["unread"] or not unread_only)
        ]
        items.sort(key=lambda item: item["received"], reverse=True)
        return {"folder": key, "count": len(items[:limit]), "mails": items[:limit]}

    def search_mails(
        self,
        query: str = "",
        folder: str | None = None,
        from_address: str = "",
        unread_only: bool = False,
        limit: int = 25,
    ) -> dict[str, Any]:
        key = self._folder_key(folder) if folder else None
        limit = max(1, min(limit, self.settings.max_list))
        hits = []
        for mail in self.mails.values():
            if key and mail["folder"] != key:
                continue
            if unread_only and not mail["unread"]:
                continue
            blob = " ".join(
                [mail["subject"], mail["sender"], mail["sender_email"], mail["body"], mail["to"]]
            ).lower()
            if query and query.lower() not in blob:
                continue
            if from_address and from_address.lower() not in f"{mail['sender']} {mail['sender_email']}".lower():
                continue
            hits.append(self._summary(mail))
        hits.sort(key=lambda item: item["received"], reverse=True)
        return {"count": len(hits[:limit]), "mails": hits[:limit]}

    def get_mail(self, mail_id: str, include_body: bool = True) -> dict[str, Any]:
        mail = deepcopy(self._mail(mail_id))
        if not include_body:
            mail.pop("body", None)
        elif len(mail.get("body", "")) > self.settings.max_body_chars:
            mail["body"] = mail["body"][: self.settings.max_body_chars]
            mail["body_truncated"] = True
        return mail

    def create_draft(
        self,
        to: str,
        subject: str,
        body: str,
        cc: str = "",
        bcc: str = "",
    ) -> dict[str, Any]:
        mail = self._store_mail(
            folder="drafts",
            subject=subject,
            sender="Me",
            sender_email="me@example.com",
            to=to,
            cc=cc,
            body=body,
            unread=False,
            draft=True,
        )
        mail["bcc"] = bcc
        return self.get_mail(mail["id"])

    def update_draft(
        self,
        mail_id: str,
        to: str | None = None,
        subject: str | None = None,
        body: str | None = None,
        cc: str | None = None,
    ) -> dict[str, Any]:
        mail = self._mail(mail_id)
        if not mail["draft"]:
            raise OutlookMcpError("Only drafts can be updated.")
        if to is not None:
            mail["to"] = to
        if subject is not None:
            mail["subject"] = subject
        if body is not None:
            mail["body"] = body
        if cc is not None:
            mail["cc"] = cc
        return self.get_mail(mail_id)

    def send_draft(self, mail_id: str) -> dict[str, Any]:
        mail = self._mail(mail_id)
        if not mail["draft"]:
            raise OutlookMcpError("Only drafts can be sent.")
        mail["draft"] = False
        mail["folder"] = "sent"
        mail["unread"] = False
        return {"sent": True, "id": mail_id, "folder": "sent"}

    def send_mail(self, to: str, subject: str, body: str, cc: str = "", bcc: str = "") -> dict[str, Any]:
        draft = self.create_draft(to, subject, body, cc, bcc)
        return self.send_draft(draft["id"])

    def reply_mail(self, mail_id: str, body: str, reply_all: bool = False, send: bool = False) -> dict[str, Any]:
        original = self._mail(mail_id)
        subject = original["subject"] if original["subject"].lower().startswith("re:") else f"Re: {original['subject']}"
        draft = self.create_draft(original["sender_email"], subject, body)
        if send:
            return self.send_draft(draft["id"])
        draft["in_reply_to"] = mail_id
        draft["reply_all"] = reply_all
        return draft

    def forward_mail(self, mail_id: str, to: str, body: str = "", send: bool = False) -> dict[str, Any]:
        original = self._mail(mail_id)
        subject = original["subject"] if original["subject"].lower().startswith("fw:") else f"FW: {original['subject']}"
        text = body or original["body"]
        draft = self.create_draft(to, subject, text)
        if send:
            return self.send_draft(draft["id"])
        return draft

    def move_mail(self, mail_id: str, folder: str) -> dict[str, Any]:
        mail = self._mail(mail_id)
        mail["folder"] = self._folder_key(folder)
        new_id = self._new_id("mail")
        self.mails[new_id] = mail
        del self.mails[mail_id]
        mail["id"] = new_id
        return {"id": new_id, "previous_id": mail_id, "folder": mail["folder"]}

    def copy_mail(self, mail_id: str, folder: str) -> dict[str, Any]:
        source = deepcopy(self._mail(mail_id))
        source["folder"] = self._folder_key(folder)
        source["id"] = self._new_id("mail")
        self.mails[source["id"]] = source
        return {"id": source["id"], "folder": source["folder"]}

    def delete_mail(self, mail_id: str, hard_delete: bool = False) -> dict[str, Any]:
        mail = self._mail(mail_id)
        if hard_delete or mail["folder"] == "deleted":
            del self.mails[mail_id]
            return {"deleted": True, "id": mail_id, "hard_delete": True}
        return self.move_mail(mail_id, "deleted") | {"deleted": True, "hard_delete": False}

    def mark_mail(
        self,
        mail_id: str,
        unread: bool | None = None,
        importance: str | None = None,
    ) -> dict[str, Any]:
        mail = self._mail(mail_id)
        if unread is not None:
            mail["unread"] = unread
        if importance is not None:
            if importance not in {"low", "normal", "high"}:
                raise OutlookMcpError("importance must be low, normal, or high.")
            mail["importance"] = importance
        return self._summary(mail)

    def list_attachments(self, mail_id: str) -> dict[str, Any]:
        mail = self._mail(mail_id)
        return {"id": mail_id, "attachments": mail["attachments"]}

    def save_attachment(self, mail_id: str, index: int, path: str) -> dict[str, Any]:
        mail = self._mail(mail_id)
        if index < 1 or index > len(mail["attachments"]):
            raise OutlookMcpError("Attachment index is out of range.")
        root = ensure_root(self.settings.attachment_root)
        target = resolve_under_root(root, path)
        target.parent.mkdir(parents=True, exist_ok=True)
        attachment = mail["attachments"][index - 1]
        target.write_bytes(attachment.get("content", b"mock"))
        return {"saved": True, "path": str(target), "name": attachment.get("name")}

    def add_attachment(self, mail_id: str, path: str) -> dict[str, Any]:
        mail = self._mail(mail_id)
        if not mail["draft"]:
            raise OutlookMcpError("Attachments can be added only to drafts.")
        root = ensure_root(self.settings.attachment_root)
        source = resolve_under_root(root, path)
        if not source.is_file():
            raise OutlookMcpError(f"Attachment file not found: {source}")
        mail["attachments"].append({"name": source.name, "size": source.stat().st_size, "content": source.read_bytes()})
        return {"id": mail_id, "attachments": [{"name": item["name"], "size": item["size"]} for item in mail["attachments"]]}

    def list_rules(self) -> dict[str, Any]:
        return {"rules": deepcopy(self.rules)}

    def create_move_rule(
        self,
        name: str,
        move_to_folder: str,
        from_addresses: list[str] | None = None,
        subject_contains: list[str] | None = None,
        body_contains: list[str] | None = None,
        enabled: bool = True,
        stop_processing: bool = True,
        mark_read: bool = False,
    ) -> dict[str, Any]:
        conditions = {
            "from_addresses": from_addresses or [],
            "subject_contains": subject_contains or [],
            "body_contains": body_contains or [],
        }
        try:
            require_conditions(conditions)
        except ValueError as exc:
            raise OutlookMcpError(str(exc)) from exc
        folder = self._folder_key(move_to_folder)
        if any(rule["name"].lower() == name.strip().lower() for rule in self.rules):
            raise OutlookMcpError(f"A rule named {name!r} already exists.")
        rule = {
            "name": name.strip(),
            "enabled": enabled,
            "order": len(self.rules) + 1,
            "move_to_folder": folder,
            "conditions": conditions,
            "stop_processing": stop_processing,
            "mark_read": mark_read,
        }
        self.rules.append(rule)
        return rule

    def set_rule_enabled(self, name: str, enabled: bool) -> dict[str, Any]:
        for rule in self.rules:
            if rule["name"].lower() == name.strip().lower():
                rule["enabled"] = enabled
                return rule
        raise OutlookMcpError(f"Rule not found: {name}")

    def delete_rule(self, name: str) -> dict[str, Any]:
        for index, rule in enumerate(self.rules):
            if rule["name"].lower() == name.strip().lower():
                removed = self.rules.pop(index)
                for order, item in enumerate(self.rules, start=1):
                    item["order"] = order
                return {"deleted": True, "name": removed["name"]}
        raise OutlookMcpError(f"Rule not found: {name}")

    def apply_move(
        self,
        move_to_folder: str,
        folder: str | None = "inbox",
        from_addresses: list[str] | None = None,
        subject_contains: list[str] | None = None,
        body_contains: list[str] | None = None,
        limit: int = 50,
        dry_run: bool = True,
        mark_read: bool = False,
    ) -> dict[str, Any]:
        conditions = {
            "from_addresses": from_addresses or [],
            "subject_contains": subject_contains or [],
            "body_contains": body_contains or [],
        }
        try:
            require_conditions(conditions)
        except ValueError as exc:
            raise OutlookMcpError(str(exc)) from exc
        source = self._folder_key(folder)
        target = self._folder_key(move_to_folder)
        limit = max(1, min(limit, self.settings.max_list))
        matched = [
            mail
            for mail in list(self.mails.values())
            if mail["folder"] == source and mail_matches(mail, conditions)
        ][:limit]
        moved = []
        for mail in matched:
            entry = {"id": mail["id"], "subject": mail["subject"]}
            if not dry_run:
                result = self.move_mail(mail["id"], target)
                entry["id"] = result["id"]
                entry["previous_id"] = result["previous_id"]
                if mark_read:
                    self.mails[result["id"]]["unread"] = False
            moved.append(entry)
        return {
            "dry_run": dry_run,
            "matched": len(moved),
            "move_to_folder": target,
            "mails": moved,
        }

    def list_events(self, limit: int = 25, start: str | None = None, end: str | None = None) -> dict[str, Any]:
        window_start, window_end = resolve_window(start, end)
        items = []
        for event in self.events.values():
            event_start = as_datetime(event.get("start"))
            event_end = as_datetime(event.get("end")) or event_start
            if event_start is None or event_end is None:
                continue
            if overlaps(event_start, event_end, window_start, window_end):
                items.append(event)
        items.sort(key=lambda event: event.get("start") or "")
        items = items[: max(1, min(limit, self.settings.max_list))]
        return {
            "count": len(items),
            "start": window_start.isoformat(timespec="minutes"),
            "end": window_end.isoformat(timespec="minutes"),
            "events": deepcopy(items),
        }

    def get_event(self, event_id: str) -> dict[str, Any]:
        event = self.events.get(event_id)
        if event is None:
            raise OutlookMcpError(f"Event not found: {event_id}")
        return deepcopy(event)

    def create_event(
        self,
        subject: str,
        start: str,
        end: str,
        location: str = "",
        body: str = "",
    ) -> dict[str, Any]:
        event_id = self._new_id("event")
        event = {
            "id": event_id,
            "subject": subject,
            "start": start,
            "end": end,
            "location": location,
            "body": body,
        }
        self.events[event_id] = event
        return deepcopy(event)

    def update_event(
        self,
        event_id: str,
        subject: str | None = None,
        start: str | None = None,
        end: str | None = None,
        location: str | None = None,
        body: str | None = None,
    ) -> dict[str, Any]:
        event = self.get_event(event_id)
        stored = self.events[event_id]
        for key, value in {
            "subject": subject,
            "start": start,
            "end": end,
            "location": location,
            "body": body,
        }.items():
            if value is not None:
                stored[key] = value
        return deepcopy(stored)

    def delete_event(self, event_id: str) -> dict[str, Any]:
        if event_id not in self.events:
            raise OutlookMcpError(f"Event not found: {event_id}")
        del self.events[event_id]
        return {"deleted": True, "id": event_id}

    def search_contacts(self, query: str = "", limit: int = 25) -> dict[str, Any]:
        hits = []
        for contact in self.contacts.values():
            blob = " ".join(str(contact.get(key, "")) for key in ("name", "email", "company")).lower()
            if query and query.lower() not in blob:
                continue
            hits.append(contact)
        hits = hits[: max(1, min(limit, self.settings.max_list))]
        return {"count": len(hits), "contacts": deepcopy(hits)}

    def get_contact(self, contact_id: str) -> dict[str, Any]:
        contact = self.contacts.get(contact_id)
        if contact is None:
            raise OutlookMcpError(f"Contact not found: {contact_id}")
        return deepcopy(contact)

    def create_contact(self, name: str, email: str = "", company: str = "", phone: str = "") -> dict[str, Any]:
        contact_id = self._new_id("contact")
        contact = {"id": contact_id, "name": name, "email": email, "company": company, "phone": phone}
        self.contacts[contact_id] = contact
        return deepcopy(contact)

    def update_contact(
        self,
        contact_id: str,
        name: str | None = None,
        email: str | None = None,
        company: str | None = None,
        phone: str | None = None,
    ) -> dict[str, Any]:
        contact = self.contacts.get(contact_id)
        if contact is None:
            raise OutlookMcpError(f"Contact not found: {contact_id}")
        for key, value in {"name": name, "email": email, "company": company, "phone": phone}.items():
            if value is not None:
                contact[key] = value
        return deepcopy(contact)

    def delete_contact(self, contact_id: str) -> dict[str, Any]:
        if contact_id not in self.contacts:
            raise OutlookMcpError(f"Contact not found: {contact_id}")
        del self.contacts[contact_id]
        return {"deleted": True, "id": contact_id}

    def list_tasks(self, include_complete: bool = False, limit: int = 25) -> dict[str, Any]:
        items = [
            task
            for task in self.tasks.values()
            if include_complete or not task["complete"]
        ][: max(1, min(limit, self.settings.max_list))]
        return {"count": len(items), "tasks": deepcopy(items)}

    def get_task(self, task_id: str) -> dict[str, Any]:
        task = self.tasks.get(task_id)
        if task is None:
            raise OutlookMcpError(f"Task not found: {task_id}")
        return deepcopy(task)

    def create_task(self, subject: str, due: str = "", body: str = "") -> dict[str, Any]:
        task_id = self._new_id("task")
        task = {"id": task_id, "subject": subject, "due": due, "body": body, "complete": False}
        self.tasks[task_id] = task
        return deepcopy(task)

    def update_task(
        self,
        task_id: str,
        subject: str | None = None,
        due: str | None = None,
        body: str | None = None,
    ) -> dict[str, Any]:
        task = self.tasks.get(task_id)
        if task is None:
            raise OutlookMcpError(f"Task not found: {task_id}")
        for key, value in {"subject": subject, "due": due, "body": body}.items():
            if value is not None:
                task[key] = value
        return deepcopy(task)

    def complete_task(self, task_id: str) -> dict[str, Any]:
        task = self.tasks.get(task_id)
        if task is None:
            raise OutlookMcpError(f"Task not found: {task_id}")
        task["complete"] = True
        return deepcopy(task)

    def delete_task(self, task_id: str) -> dict[str, Any]:
        if task_id not in self.tasks:
            raise OutlookMcpError(f"Task not found: {task_id}")
        del self.tasks[task_id]
        return {"deleted": True, "id": task_id}
