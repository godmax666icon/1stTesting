# Outlook Classic MCP server

This is a local MCP server for an AI agent that needs to read, write, and operate a mailbox in **Outlook Classic**. It talks to Outlook through COM on the same Windows PC. Outlook already holds the signed-in session, so this works with an older on-premises Exchange server. It does not use Microsoft Graph.

The server must run on the Windows machine where Outlook Classic is installed and the Exchange profile is already working. The new Outlook app (`olk.exe`) does not support COM.

## What the agent can do

- Mail: list folders, search, read, draft, reply, forward, move, copy, delete, mark, and handle attachments
- Move rules: create, enable, disable, and delete Outlook rules that move incoming mail
- Apply a move: preview or move mail that is already in a folder
- Calendar, contacts, and tasks. `list_events` defaults to today through the next 30 days. Pass `start` and `end` to choose another range.

Sending is off by default. Replies and new messages are saved as drafts until you set `OUTLOOK_MCP_ALLOW_SEND=1`.

A move rule needs at least one condition: sender address, subject text, or body text. That keeps a rule from moving every message by accident.

## Setup on the Outlook PC

1. Use classic Outlook, connected to the Exchange mailbox, and confirm you can open the Inbox.
2. Install Python 3.11 or newer, 64-bit if Outlook is 64-bit.
3. From this folder:

```powershell
python -m pip install -e .
```

4. Add the server to the MCP client. See `mcp.example.json`. Point `cwd` at this folder.

```json
{
  "mcpServers": {
    "outlook-classic": {
      "command": "python",
      "args": ["-m", "outlook_mcp"],
      "env": {
        "OUTLOOK_MCP_ALLOW_SEND": "0"
      }
    }
  }
}
```

5. Start the MCP client on that same Windows PC. The first tool call starts Outlook if it is not already running.

Keep the server local. Do not publish it on the network.

## Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `OUTLOOK_MCP_ALLOW_SEND` | `0` | Set to `1` to allow send, reply-and-send, and forward-and-send |
| `OUTLOOK_MCP_READ_ONLY` | `0` | Set to `1` to block every mailbox change |
| `OUTLOOK_MCP_ATTACHMENT_ROOT` | `%USERPROFILE%\outlook-mcp-files` | Folder used when saving or attaching files |
| `OUTLOOK_MCP_MAX_BODY` | `20000` | Maximum body characters returned by `get_mail` |
| `OUTLOOK_MCP_BACKEND` | `outlook` | Use `mock` only for tests on a machine without Outlook |

## Move rules

Rule A and Rule B are not built in. Teach them to the agent in chat. The agent should restate the rule, preview matching mail, create the Outlook rule, and move mail that is already in the folder only after you confirm.

The MCP prompt `teach_move_rule` gives the agent those steps. You can also just tell the agent the rule in plain language.

`create_move_rule` writes a real Outlook rule. Example:

```text
name: Rule A
move_to_folder: Inbox/Accounts
from_addresses: ["accounts@example.com"]
```

`apply_move` handles mail that is already sitting in the folder. It stays in preview mode until `dry_run` is false.

Outlook may show a programmatic-access prompt when a rule is saved or a message is sent. If company policy blocks that prompt, read tools can still work while rule or send tools fail.

After a move, Outlook assigns a new EntryID. Use the id returned by `move_mail` or `apply_move`.

## Tests

```powershell
python -m pip install -e ".[dev]"
python -m pytest
```

Tests use the mock backend. They do not need Outlook or Exchange.
