import asyncio

from mcp import Client

from outlook_mcp.server import mcp, reset_backend


def test_mcp_lists_mail_and_blocks_send() -> None:
    reset_backend()

    async def run() -> None:
        async with Client(mcp) as client:
            tools = await client.list_tools()
            names = {tool.name for tool in tools.tools}
            assert "list_mails" in names
            assert "create_move_rule" in names
            assert "apply_move" in names
            assert "create_event" in names
            listed_tools = {tool.name: tool for tool in tools.tools}
            event_props = listed_tools["list_events"].input_schema["properties"]
            assert "start" in event_props
            assert "end" in event_props
            assert "create_contact" in names
            assert "create_task" in names

            prompts = await client.list_prompts()
            prompt_names = {prompt.name for prompt in prompts.prompts}
            assert "teach_move_rule" in prompt_names
            taught = await client.get_prompt(
                "teach_move_rule",
                {"instruction": "Rule A: move mail from accounts@example.com to Inbox/Accounts"},
            )
            text = taught.messages[0].content.text
            assert "accounts@example.com" in text
            assert "dry_run true" in text

            listed = await client.call_tool("list_mails", {"folder": "inbox", "limit": 10})
            assert listed.is_error is False
            assert listed.structured_content["ok"] is True
            assert listed.structured_content["count"] >= 1

            blocked = await client.call_tool(
                "send_mail",
                {"to": "pat@example.com", "subject": "Hello", "body": "Hi"},
            )
            assert blocked.structured_content["ok"] is False
            assert "OUTLOOK_MCP_ALLOW_SEND" in blocked.structured_content["error"]

            draft = await client.call_tool(
                "create_draft",
                {"to": "pat@example.com", "subject": "Hello", "body": "Hi"},
            )
            assert draft.structured_content["ok"] is True
            assert draft.structured_content["draft"] is True

    asyncio.run(run())
