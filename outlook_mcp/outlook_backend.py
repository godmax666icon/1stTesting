"""Outlook Classic access through the local COM object model."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from outlook_mcp.calendar_window import as_datetime, overlaps, resolve_window
from outlook_mcp.com_worker import ComWorker
from outlook_mcp.config import Settings
from outlook_mcp.errors import OutlookMcpError
from outlook_mcp.matching import mail_matches, require_conditions
from outlook_mcp.paths import ensure_root, resolve_under_root

OL_MAIL = 43
OL_APPOINTMENT = 26
OL_CONTACT = 40
OL_TASK = 48

DEFAULT_FOLDERS = {
    "deleted": 3,
    "deleteditems": 3,
    "deleted items": 3,
    "outbox": 4,
    "sent": 5,
    "sentitems": 5,
    "sent items": 5,
    "inbox": 6,
    "calendar": 9,
    "contacts": 10,
    "tasks": 13,
    "drafts": 16,
    "junk": 23,
    "junkemail": 23,
    "junk email": 23,
}

IMPORTANCE = {"low": 0, "normal": 1, "high": 2}
IMPORTANCE_NAME = {0: "low", 1: "normal", 2: "high"}


def _text(value: Any) -> str:
    if value is None:
        return ""
    return str(value)


def _iso(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def _smtp(item: Any) -> str:
    try:
        if _text(getattr(item, "SenderEmailType", "")) == "EX":
            sender = item.Sender
            if sender is not None:
                user = sender.GetExchangeUser()
                if user is not None and user.PrimarySmtpAddress:
                    return _text(user.PrimarySmtpAddress)
    except Exception:
        pass
    return _text(getattr(item, "SenderEmailAddress", ""))


class OutlookBackend:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._worker = ComWorker(settings.com_timeout_seconds)
        self._app = None
        self._ns = None

    def _call(self, fn):
        try:
            return self._worker.call(fn)
        except OutlookMcpError:
            raise
        except Exception as exc:
            raise OutlookMcpError(f"Outlook COM call failed: {exc}") from exc

    def _connect(self) -> None:
        if self._app is not None:
            return
        import win32com.client

        try:
            app = win32com.client.GetActiveObject("Outlook.Application")
        except Exception:
            try:
                app = win32com.client.Dispatch("Outlook.Application")
            except Exception as exc:
                raise OutlookMcpError(
                    "Outlook Classic is not available. Install classic Outlook (OUTLOOK.EXE) and sign in to the Exchange mailbox."
                ) from exc
        self._app = app
        self._ns = app.GetNamespace("MAPI")

    def _folder(self, folder: str | None):
        self._connect()
        if not folder or not folder.strip():
            return self._ns.GetDefaultFolder(6)
        key = folder.strip().lower().replace("\\", "/")
        if key in DEFAULT_FOLDERS:
            try:
                return self._ns.GetDefaultFolder(DEFAULT_FOLDERS[key])
            except Exception as exc:
                raise OutlookMcpError(f"Default folder is unavailable: {folder}") from exc
        parts = [part for part in folder.replace("\\", "/").split("/") if part]
        root = self._ns.DefaultStore.GetRootFolder()
        current = None
        # Accept both "Inbox/Project" and a path that starts at the mailbox root.
        candidates = [self._ns.GetDefaultFolder(6), root]
        if parts and parts[0].lower() == "inbox":
            parts = parts[1:]
            candidates = [self._ns.GetDefaultFolder(6)]
        for start in candidates:
            current = start
            missing = False
            for part in parts:
                found = None
                for child in current.Folders:
                    if _text(child.Name).lower() == part.lower():
                        found = child
                        break
                if found is None:
                    missing = True
                    break
                current = found
            if not missing and current is not None:
                if not parts:
                    return start
                return current
        # EntryID lookup as a last resort.
        try:
            return self._ns.GetFolderFromID(folder)
        except Exception as exc:
            raise OutlookMcpError(f"Folder not found: {folder}") from exc

    def _item(self, entry_id: str):
        self._connect()
        try:
            return self._ns.GetItemFromID(entry_id)
        except Exception as exc:
            raise OutlookMcpError(f"Item not found: {entry_id}") from exc

    def _mail_summary(self, item: Any, folder_name: str) -> dict[str, Any]:
        return {
            "id": _text(item.EntryID),
            "folder": folder_name,
            "subject": _text(getattr(item, "Subject", "")),
            "sender": _text(getattr(item, "SenderName", "")),
            "sender_email": _smtp(item),
            "to": _text(getattr(item, "To", "")),
            "received": _iso(getattr(item, "ReceivedTime", None) or getattr(item, "CreationTime", None)),
            "unread": bool(getattr(item, "UnRead", False)),
            "importance": IMPORTANCE_NAME.get(int(getattr(item, "Importance", 1) or 1), "normal"),
            "has_attachments": int(getattr(item, "Attachments").Count) > 0 if getattr(item, "Attachments", None) else False,
            "draft": folder_name.lower() == "drafts",
        }

    def _iter_mails(self, folder_obj: Any, limit_scan: int = 400):
        items = folder_obj.Items
        try:
            items.Sort("[ReceivedTime]", True)
        except Exception:
            pass
        count = 0
        for item in items:
            if count >= limit_scan:
                break
            try:
                if int(item.Class) != OL_MAIL:
                    continue
            except Exception:
                continue
            count += 1
            yield item

    def status(self) -> dict[str, Any]:
        def work():
            self._connect()
            mailbox = ""
            try:
                mailbox = _text(self._ns.CurrentUser.AddressEntry.GetExchangeUser().PrimarySmtpAddress)
            except Exception:
                mailbox = _text(getattr(self._ns.CurrentUser, "Name", ""))
            return {
                "ok": True,
                "backend": "outlook",
                "outlook_version": _text(getattr(self._app, "Version", "")),
                "profile": _text(getattr(self._ns, "CurrentProfileName", "")),
                "mailbox": mailbox,
                "allow_send": self.settings.allow_send,
                "read_only": self.settings.read_only,
                "attachment_root": str(self.settings.attachment_root),
            }

        return self._call(work)

    def list_folders(self) -> dict[str, Any]:
        def work():
            self._connect()
            folders: list[dict[str, Any]] = []

            def walk(folder_obj: Any, path: str, depth: int) -> None:
                if depth > 6:
                    return
                folders.append(
                    {
                        "id": _text(folder_obj.EntryID),
                        "name": _text(folder_obj.Name),
                        "path": path,
                        "item_count": int(folder_obj.Items.Count),
                    }
                )
                for child in folder_obj.Folders:
                    child_path = f"{path}/{child.Name}" if path else _text(child.Name)
                    walk(child, child_path, depth + 1)

            root = self._ns.DefaultStore.GetRootFolder()
            walk(root, _text(root.Name), 0)
            return {"folders": folders}

        return self._call(work)

    def create_folder(self, name: str, parent: str | None = None) -> dict[str, Any]:
        def work():
            if not name or not name.strip():
                raise OutlookMcpError("Folder name is required.")
            parent_folder = self._folder(parent or "inbox")
            created = parent_folder.Folders.Add(name.strip())
            return {
                "id": _text(created.EntryID),
                "name": _text(created.Name),
                "path": f"{parent or 'Inbox'}/{name.strip()}",
            }

        return self._call(work)

    def list_mails(self, folder: str | None = None, unread_only: bool = False, limit: int = 25) -> dict[str, Any]:
        def work():
            folder_obj = self._folder(folder)
            limit_n = max(1, min(limit, self.settings.max_list))
            mails = []
            for item in self._iter_mails(folder_obj):
                if unread_only and not bool(item.UnRead):
                    continue
                mails.append(self._mail_summary(item, _text(folder_obj.Name)))
                if len(mails) >= limit_n:
                    break
            return {"folder": _text(folder_obj.Name), "count": len(mails), "mails": mails}

        return self._call(work)

    def search_mails(
        self,
        query: str = "",
        folder: str | None = None,
        from_address: str = "",
        unread_only: bool = False,
        limit: int = 25,
    ) -> dict[str, Any]:
        def work():
            folder_obj = self._folder(folder or "inbox")
            limit_n = max(1, min(limit, self.settings.max_list))
            query_l = query.lower().strip()
            from_l = from_address.lower().strip()
            mails = []
            for item in self._iter_mails(folder_obj, limit_scan=800):
                if unread_only and not bool(item.UnRead):
                    continue
                summary = self._mail_summary(item, _text(folder_obj.Name))
                blob = " ".join(
                    [
                        summary["subject"],
                        summary["sender"],
                        summary["sender_email"],
                        summary["to"],
                        _text(getattr(item, "Body", "")),
                    ]
                ).lower()
                if query_l and query_l not in blob:
                    continue
                if from_l and from_l not in f"{summary['sender']} {summary['sender_email']}".lower():
                    continue
                mails.append(summary)
                if len(mails) >= limit_n:
                    break
            return {"count": len(mails), "mails": mails}

        return self._call(work)

    def get_mail(self, mail_id: str, include_body: bool = True) -> dict[str, Any]:
        def work():
            item = self._item(mail_id)
            if int(item.Class) != OL_MAIL:
                raise OutlookMcpError("The item is not a mail message.")
            parent = ""
            try:
                parent = _text(item.Parent.Name)
            except Exception:
                parent = ""
            data = self._mail_summary(item, parent)
            data["cc"] = _text(getattr(item, "CC", ""))
            data["bcc"] = _text(getattr(item, "BCC", ""))
            if include_body:
                body = _text(getattr(item, "Body", ""))
                if len(body) > self.settings.max_body_chars:
                    data["body"] = body[: self.settings.max_body_chars]
                    data["body_truncated"] = True
                else:
                    data["body"] = body
            attachments = []
            for index in range(1, int(item.Attachments.Count) + 1):
                attachment = item.Attachments.Item(index)
                attachments.append(
                    {
                        "index": index,
                        "name": _text(attachment.FileName),
                        "size": int(getattr(attachment, "Size", 0) or 0),
                    }
                )
            data["attachments"] = attachments
            return data

        return self._call(work)

    def create_draft(self, to: str, subject: str, body: str, cc: str = "", bcc: str = "") -> dict[str, Any]:
        def work():
            self._connect()
            mail = self._app.CreateItem(0)
            mail.To = to
            mail.CC = cc
            mail.BCC = bcc
            mail.Subject = subject
            mail.Body = body
            mail.Save()
            return {"id": _text(mail.EntryID), "folder": "Drafts", "subject": subject, "to": to, "draft": True}

        return self._call(work)

    def update_draft(
        self,
        mail_id: str,
        to: str | None = None,
        subject: str | None = None,
        body: str | None = None,
        cc: str | None = None,
    ) -> dict[str, Any]:
        def work():
            item = self._item(mail_id)
            if int(item.Class) != OL_MAIL:
                raise OutlookMcpError("The item is not a mail message.")
            if to is not None:
                item.To = to
            if subject is not None:
                item.Subject = subject
            if body is not None:
                item.Body = body
            if cc is not None:
                item.CC = cc
            item.Save()
            return {"id": _text(item.EntryID), "subject": _text(item.Subject), "to": _text(item.To), "draft": True}

        return self._call(work)

    def send_draft(self, mail_id: str) -> dict[str, Any]:
        def work():
            item = self._item(mail_id)
            item.Send()
            return {"sent": True, "id": mail_id}

        return self._call(work)

    def send_mail(self, to: str, subject: str, body: str, cc: str = "", bcc: str = "") -> dict[str, Any]:
        def work():
            self._connect()
            mail = self._app.CreateItem(0)
            mail.To = to
            mail.CC = cc
            mail.BCC = bcc
            mail.Subject = subject
            mail.Body = body
            mail.Send()
            return {"sent": True, "to": to, "subject": subject}

        return self._call(work)

    def reply_mail(self, mail_id: str, body: str, reply_all: bool = False, send: bool = False) -> dict[str, Any]:
        def work():
            item = self._item(mail_id)
            reply = item.ReplyAll() if reply_all else item.Reply()
            reply.Body = body + "\n\n" + _text(reply.Body)
            if send:
                reply.Send()
                return {"sent": True, "in_reply_to": mail_id}
            reply.Save()
            return {"id": _text(reply.EntryID), "draft": True, "in_reply_to": mail_id, "subject": _text(reply.Subject)}

        return self._call(work)

    def forward_mail(self, mail_id: str, to: str, body: str = "", send: bool = False) -> dict[str, Any]:
        def work():
            item = self._item(mail_id)
            forward = item.Forward()
            forward.To = to
            if body:
                forward.Body = body + "\n\n" + _text(forward.Body)
            if send:
                forward.Send()
                return {"sent": True, "to": to}
            forward.Save()
            return {"id": _text(forward.EntryID), "draft": True, "to": to, "subject": _text(forward.Subject)}

        return self._call(work)

    def move_mail(self, mail_id: str, folder: str) -> dict[str, Any]:
        def work():
            item = self._item(mail_id)
            target = self._folder(folder)
            moved = item.Move(target)
            return {
                "id": _text(moved.EntryID),
                "previous_id": mail_id,
                "folder": _text(target.Name),
            }

        return self._call(work)

    def copy_mail(self, mail_id: str, folder: str) -> dict[str, Any]:
        def work():
            item = self._item(mail_id)
            target = self._folder(folder)
            copied = item.Copy()
            moved = copied.Move(target)
            return {"id": _text(moved.EntryID), "folder": _text(target.Name)}

        return self._call(work)

    def delete_mail(self, mail_id: str, hard_delete: bool = False) -> dict[str, Any]:
        def work():
            item = self._item(mail_id)
            parent_name = ""
            try:
                parent_name = _text(item.Parent.Name)
            except Exception:
                parent_name = ""
            in_deleted = parent_name.lower() in {"deleted items", "deleted"}
            if hard_delete and not in_deleted:
                deleted_folder = self._ns.GetDefaultFolder(3)
                item = item.Move(deleted_folder)
                item.Delete()
                return {"deleted": True, "id": mail_id, "hard_delete": True}
            item.Delete()
            return {
                "deleted": True,
                "id": mail_id,
                "hard_delete": in_deleted or hard_delete,
                "folder": None if in_deleted or hard_delete else "Deleted Items",
            }

        return self._call(work)

    def mark_mail(self, mail_id: str, unread: bool | None = None, importance: str | None = None) -> dict[str, Any]:
        def work():
            item = self._item(mail_id)
            if unread is not None:
                item.UnRead = bool(unread)
            if importance is not None:
                if importance not in IMPORTANCE:
                    raise OutlookMcpError("importance must be low, normal, or high.")
                item.Importance = IMPORTANCE[importance]
            item.Save()
            parent = ""
            try:
                parent = _text(item.Parent.Name)
            except Exception:
                parent = ""
            return self._mail_summary(item, parent)

        return self._call(work)

    def list_attachments(self, mail_id: str) -> dict[str, Any]:
        def work():
            item = self._item(mail_id)
            attachments = []
            for index in range(1, int(item.Attachments.Count) + 1):
                attachment = item.Attachments.Item(index)
                attachments.append(
                    {
                        "index": index,
                        "name": _text(attachment.FileName),
                        "size": int(getattr(attachment, "Size", 0) or 0),
                    }
                )
            return {"id": mail_id, "attachments": attachments}

        return self._call(work)

    def save_attachment(self, mail_id: str, index: int, path: str) -> dict[str, Any]:
        def work():
            item = self._item(mail_id)
            if index < 1 or index > int(item.Attachments.Count):
                raise OutlookMcpError("Attachment index is out of range.")
            root = ensure_root(self.settings.attachment_root)
            target = resolve_under_root(root, path)
            target.parent.mkdir(parents=True, exist_ok=True)
            attachment = item.Attachments.Item(index)
            attachment.SaveAsFile(str(target))
            return {"saved": True, "path": str(target), "name": _text(attachment.FileName)}

        return self._call(work)

    def add_attachment(self, mail_id: str, path: str) -> dict[str, Any]:
        def work():
            item = self._item(mail_id)
            root = ensure_root(self.settings.attachment_root)
            source = resolve_under_root(root, path)
            if not source.is_file():
                raise OutlookMcpError(f"Attachment file not found: {source}")
            item.Attachments.Add(str(source))
            item.Save()
            return {"id": _text(item.EntryID), "added": source.name}

        return self._call(work)

    def _rules(self):
        import comtypes.client

        self._connect()
        outlook = comtypes.client.GetActiveObject("Outlook.Application")
        store = outlook.Session.DefaultStore
        return outlook, store.GetRules()

    def list_rules(self) -> dict[str, Any]:
        def work():
            _outlook, rules = self._rules()
            listed = []
            for index in range(1, int(rules.Count) + 1):
                rule = rules.Item(index)
                listed.append(
                    {
                        "name": _text(rule.Name),
                        "enabled": bool(rule.Enabled),
                        "order": int(rule.ExecutionOrder),
                        "local": bool(getattr(rule, "IsLocalRule", False)),
                    }
                )
            return {"rules": listed}

        return self._call(work)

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
        def work():
            conditions = {
                "from_addresses": from_addresses or [],
                "subject_contains": subject_contains or [],
                "body_contains": body_contains or [],
            }
            try:
                require_conditions(conditions)
            except ValueError as exc:
                raise OutlookMcpError(str(exc)) from exc
            if not name or not name.strip():
                raise OutlookMcpError("Rule name is required.")
            outlook, rules = self._rules()
            for index in range(1, int(rules.Count) + 1):
                if _text(rules.Item(index).Name).lower() == name.strip().lower():
                    raise OutlookMcpError(f"A rule named {name!r} already exists.")
            target = self._folder(move_to_folder)
            # Re-resolve the folder through comtypes so the rule action accepts it.
            com_target = self._comtypes_folder(outlook, move_to_folder, target)
            rule = rules.Create(name.strip(), 0)
            if conditions["from_addresses"]:
                condition = rule.Conditions.SenderAddress
                condition.Address = list(conditions["from_addresses"])
                condition.Enabled = True
            if conditions["subject_contains"]:
                condition = rule.Conditions.Subject
                condition.Text = list(conditions["subject_contains"])
                condition.Enabled = True
            if conditions["body_contains"]:
                condition = rule.Conditions.Body
                condition.Text = list(conditions["body_contains"])
                condition.Enabled = True
            move = rule.Actions.MoveToFolder
            move.__MoveOrCopyRuleAction__com__set_Enabled(True)
            move.__MoveOrCopyRuleAction__com__set_Folder(com_target)
            if mark_read:
                rule.Actions.MarkAsRead.Enabled = True
            if stop_processing:
                rule.Actions.Stop.Enabled = True
            rule.Enabled = bool(enabled)
            rules.Save(False)
            return {
                "name": name.strip(),
                "enabled": bool(enabled),
                "move_to_folder": _text(target.Name),
                "conditions": conditions,
                "stop_processing": stop_processing,
                "mark_read": mark_read,
            }

        return self._call(work)

    def _comtypes_folder(self, outlook: Any, folder: str, fallback: Any) -> Any:
        namespace = outlook.GetNamespace("MAPI")
        try:
            return namespace.GetFolderFromID(fallback.EntryID)
        except Exception:
            pass
        key = (folder or "inbox").strip().lower()
        if key in DEFAULT_FOLDERS:
            return namespace.GetDefaultFolder(DEFAULT_FOLDERS[key])
        return fallback

    def set_rule_enabled(self, name: str, enabled: bool) -> dict[str, Any]:
        def work():
            _outlook, rules = self._rules()
            for index in range(1, int(rules.Count) + 1):
                rule = rules.Item(index)
                if _text(rule.Name).lower() == name.strip().lower():
                    rule.Enabled = bool(enabled)
                    rules.Save(False)
                    return {"name": _text(rule.Name), "enabled": bool(rule.Enabled)}
            raise OutlookMcpError(f"Rule not found: {name}")

        return self._call(work)

    def delete_rule(self, name: str) -> dict[str, Any]:
        def work():
            _outlook, rules = self._rules()
            for index in range(1, int(rules.Count) + 1):
                rule = rules.Item(index)
                if _text(rule.Name).lower() == name.strip().lower():
                    rules.Remove(index)
                    rules.Save(False)
                    return {"deleted": True, "name": name}
            raise OutlookMcpError(f"Rule not found: {name}")

        return self._call(work)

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
        def work():
            conditions = {
                "from_addresses": from_addresses or [],
                "subject_contains": subject_contains or [],
                "body_contains": body_contains or [],
            }
            try:
                require_conditions(conditions)
            except ValueError as exc:
                raise OutlookMcpError(str(exc)) from exc
            source = self._folder(folder or "inbox")
            target = self._folder(move_to_folder)
            limit_n = max(1, min(limit, self.settings.max_list))
            matched = []
            for item in list(self._iter_mails(source, limit_scan=800)):
                mail = {
                    "subject": _text(item.Subject),
                    "sender": _text(item.SenderName),
                    "sender_email": _smtp(item),
                    "body": _text(item.Body),
                }
                if not mail_matches(mail, conditions):
                    continue
                entry = {"id": _text(item.EntryID), "subject": mail["subject"]}
                if not dry_run:
                    if mark_read:
                        item.UnRead = False
                        item.Save()
                    moved = item.Move(target)
                    entry["previous_id"] = entry["id"]
                    entry["id"] = _text(moved.EntryID)
                matched.append(entry)
                if len(matched) >= limit_n:
                    break
            return {
                "dry_run": dry_run,
                "matched": len(matched),
                "move_to_folder": _text(target.Name),
                "mails": matched,
            }

        return self._call(work)

    def list_events(self, limit: int = 25, start: str | None = None, end: str | None = None) -> dict[str, Any]:
        def work():
            window_start, window_end = resolve_window(start, end)
            folder = self._folder("calendar")
            items = folder.Items
            items.Sort("[Start]")
            items.IncludeRecurrences = True
            # DASL avoids the locale-specific date format required by Jet Restrict.
            query = (
                "@SQL=(\"urn:schemas:calendar:dtstart\" < '"
                + window_end.strftime("%Y-%m-%d %H:%M")
                + "' AND \"urn:schemas:calendar:dtend\" > '"
                + window_start.strftime("%Y-%m-%d %H:%M")
                + "')"
            )
            try:
                items = items.Restrict(query)
            except Exception:
                items = folder.Items
                items.Sort("[Start]")
                items.IncludeRecurrences = True
            events = []
            limit_n = max(1, min(limit, self.settings.max_list))
            for item in items:
                try:
                    if int(item.Class) != OL_APPOINTMENT:
                        continue
                except Exception:
                    continue
                event_start = as_datetime(getattr(item, "Start", None))
                event_end = as_datetime(getattr(item, "End", None)) or event_start
                if event_start is None or event_end is None:
                    continue
                if not overlaps(event_start, event_end, window_start, window_end):
                    continue
                status = int(getattr(item, "MeetingStatus", 0) or 0)
                events.append(
                    {
                        "id": _text(item.EntryID),
                        "subject": _text(item.Subject),
                        "start": _iso(item.Start),
                        "end": _iso(item.End),
                        "location": _text(item.Location),
                        "canceled": status in {5, 7},
                    }
                )
                if len(events) >= limit_n:
                    break
            return {
                "count": len(events),
                "start": window_start.isoformat(timespec="minutes"),
                "end": window_end.isoformat(timespec="minutes"),
                "events": events,
            }

        return self._call(work)

    def get_event(self, event_id: str) -> dict[str, Any]:
        def work():
            item = self._item(event_id)
            if int(item.Class) != OL_APPOINTMENT:
                raise OutlookMcpError("The item is not a calendar event.")
            body = _text(item.Body)
            return {
                "id": _text(item.EntryID),
                "subject": _text(item.Subject),
                "start": _iso(item.Start),
                "end": _iso(item.End),
                "location": _text(item.Location),
                "body": body[: self.settings.max_body_chars],
            }

        return self._call(work)

    def create_event(self, subject: str, start: str, end: str, location: str = "", body: str = "") -> dict[str, Any]:
        def work():
            self._connect()
            item = self._app.CreateItem(1)
            item.Subject = subject
            item.Start = start
            item.End = end
            item.Location = location
            item.Body = body
            item.Save()
            return {
                "id": _text(item.EntryID),
                "subject": subject,
                "start": _iso(item.Start),
                "end": _iso(item.End),
                "location": location,
            }

        return self._call(work)

    def update_event(
        self,
        event_id: str,
        subject: str | None = None,
        start: str | None = None,
        end: str | None = None,
        location: str | None = None,
        body: str | None = None,
    ) -> dict[str, Any]:
        def work():
            item = self._item(event_id)
            if subject is not None:
                item.Subject = subject
            if start is not None:
                item.Start = start
            if end is not None:
                item.End = end
            if location is not None:
                item.Location = location
            if body is not None:
                item.Body = body
            item.Save()
            return {"id": _text(item.EntryID), "subject": _text(item.Subject), "start": _iso(item.Start), "end": _iso(item.End)}

        return self._call(work)

    def delete_event(self, event_id: str) -> dict[str, Any]:
        def work():
            item = self._item(event_id)
            item.Delete()
            return {"deleted": True, "id": event_id}

        return self._call(work)

    def search_contacts(self, query: str = "", limit: int = 25) -> dict[str, Any]:
        def work():
            folder = self._folder("contacts")
            query_l = query.lower().strip()
            contacts = []
            limit_n = max(1, min(limit, self.settings.max_list))
            for item in folder.Items:
                try:
                    if int(item.Class) != OL_CONTACT:
                        continue
                except Exception:
                    continue
                contact = {
                    "id": _text(item.EntryID),
                    "name": _text(item.FullName),
                    "email": _text(item.Email1Address),
                    "company": _text(item.CompanyName),
                    "phone": _text(item.BusinessTelephoneNumber),
                }
                blob = " ".join(contact.values()).lower()
                if query_l and query_l not in blob:
                    continue
                contacts.append(contact)
                if len(contacts) >= limit_n:
                    break
            return {"count": len(contacts), "contacts": contacts}

        return self._call(work)

    def get_contact(self, contact_id: str) -> dict[str, Any]:
        def work():
            item = self._item(contact_id)
            if int(item.Class) != OL_CONTACT:
                raise OutlookMcpError("The item is not a contact.")
            return {
                "id": _text(item.EntryID),
                "name": _text(item.FullName),
                "email": _text(item.Email1Address),
                "company": _text(item.CompanyName),
                "phone": _text(item.BusinessTelephoneNumber),
                "body": _text(item.Body)[: self.settings.max_body_chars],
            }

        return self._call(work)

    def create_contact(self, name: str, email: str = "", company: str = "", phone: str = "") -> dict[str, Any]:
        def work():
            self._connect()
            item = self._app.CreateItem(2)
            item.FullName = name
            item.Email1Address = email
            item.CompanyName = company
            item.BusinessTelephoneNumber = phone
            item.Save()
            return {"id": _text(item.EntryID), "name": name, "email": email, "company": company, "phone": phone}

        return self._call(work)

    def update_contact(
        self,
        contact_id: str,
        name: str | None = None,
        email: str | None = None,
        company: str | None = None,
        phone: str | None = None,
    ) -> dict[str, Any]:
        def work():
            item = self._item(contact_id)
            if name is not None:
                item.FullName = name
            if email is not None:
                item.Email1Address = email
            if company is not None:
                item.CompanyName = company
            if phone is not None:
                item.BusinessTelephoneNumber = phone
            item.Save()
            return {"id": _text(item.EntryID), "name": _text(item.FullName), "email": _text(item.Email1Address)}

        return self._call(work)

    def delete_contact(self, contact_id: str) -> dict[str, Any]:
        def work():
            self._item(contact_id).Delete()
            return {"deleted": True, "id": contact_id}

        return self._call(work)

    def list_tasks(self, include_complete: bool = False, limit: int = 25) -> dict[str, Any]:
        def work():
            folder = self._folder("tasks")
            tasks = []
            limit_n = max(1, min(limit, self.settings.max_list))
            for item in folder.Items:
                try:
                    if int(item.Class) != OL_TASK:
                        continue
                except Exception:
                    continue
                complete = bool(item.Complete)
                if complete and not include_complete:
                    continue
                tasks.append(
                    {
                        "id": _text(item.EntryID),
                        "subject": _text(item.Subject),
                        "due": _iso(getattr(item, "DueDate", None)),
                        "complete": complete,
                    }
                )
                if len(tasks) >= limit_n:
                    break
            return {"count": len(tasks), "tasks": tasks}

        return self._call(work)

    def get_task(self, task_id: str) -> dict[str, Any]:
        def work():
            item = self._item(task_id)
            if int(item.Class) != OL_TASK:
                raise OutlookMcpError("The item is not a task.")
            return {
                "id": _text(item.EntryID),
                "subject": _text(item.Subject),
                "due": _iso(getattr(item, "DueDate", None)),
                "body": _text(item.Body)[: self.settings.max_body_chars],
                "complete": bool(item.Complete),
            }

        return self._call(work)

    def create_task(self, subject: str, due: str = "", body: str = "") -> dict[str, Any]:
        def work():
            self._connect()
            item = self._app.CreateItem(3)
            item.Subject = subject
            if due:
                item.DueDate = due
            item.Body = body
            item.Save()
            return {"id": _text(item.EntryID), "subject": subject, "due": due, "complete": False}

        return self._call(work)

    def update_task(self, task_id: str, subject: str | None = None, due: str | None = None, body: str | None = None) -> dict[str, Any]:
        def work():
            item = self._item(task_id)
            if subject is not None:
                item.Subject = subject
            if due is not None:
                item.DueDate = due
            if body is not None:
                item.Body = body
            item.Save()
            return {"id": _text(item.EntryID), "subject": _text(item.Subject), "complete": bool(item.Complete)}

        return self._call(work)

    def complete_task(self, task_id: str) -> dict[str, Any]:
        def work():
            item = self._item(task_id)
            item.MarkComplete()
            return {"id": _text(item.EntryID), "complete": True}

        return self._call(work)

    def delete_task(self, task_id: str) -> dict[str, Any]:
        def work():
            self._item(task_id).Delete()
            return {"deleted": True, "id": task_id}

        return self._call(work)
