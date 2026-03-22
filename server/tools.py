"""
MCP tool definitions for the Gmail MCP Server.

Four tools: send_email, list_recent_emails, search_emails, read_email
"""

from __future__ import annotations

from server.config import get_default_recipient, load_credentials
from server.gmail_client import GmailClient

_client: GmailClient | None = None


def _get_client() -> GmailClient:
    global _client
    if _client is None:
        _client = GmailClient(load_credentials())
    return _client


def load_tools(mcp_server) -> None:
    """Register all Gmail tools with the MCP server."""

    @mcp_server.tool
    async def send_email(
        subject: str,
        body: str,
        to: str = "",
        html: str = "",
    ) -> dict:
        """
        Send an email via Gmail.

        If 'to' is empty, the email is sent to yourself (the authenticated user).
        Provide 'html' for a rich HTML email alongside the plain-text 'body'.

        Args:
            subject: Email subject line.
            body: Plain-text email body.
            to: Recipient email address. Leave empty to send to yourself.
            html: Optional HTML body for rich formatting.
        """
        client = _get_client()
        recipient = to or get_default_recipient() or await client.get_my_email()
        result = await client.send(
            to=recipient,
            subject=subject,
            body=body,
            html=html or None,
        )
        return {
            "status": "sent",
            "to": recipient,
            "message_id": result.get("id", ""),
            "thread_id": result.get("threadId", ""),
        }

    @mcp_server.tool
    async def list_recent_emails(max_results: int = 10, label: str = "INBOX") -> dict:
        """
        List recent emails from your Gmail inbox.

        Args:
            max_results: Number of emails to return (default 10, max 50).
            label: Gmail label to filter by (default INBOX).
        """
        client = _get_client()
        cap = min(max_results, 50)
        messages = await client.list_messages(max_results=cap, label=label)
        return {"count": len(messages), "messages": messages}

    @mcp_server.tool
    async def search_emails(query: str, max_results: int = 10) -> dict:
        """
        Search Gmail using query syntax (same as the Gmail search bar).

        Common operators: from:, to:, subject:, is:unread, has:attachment,
        after:YYYY/MM/DD, before:YYYY/MM/DD, newer_than:7d, label:

        Args:
            query: Gmail search query string, e.g. "from:boss@company.com is:unread".
            max_results: Maximum number of results (default 10, max 50).
        """
        client = _get_client()
        cap = min(max_results, 50)
        messages = await client.search(query=query, max_results=cap)
        return {"query": query, "count": len(messages), "messages": messages}

    @mcp_server.tool
    async def read_email(message_id: str) -> dict:
        """
        Read the full content of a specific email by its message ID.

        Use list_recent_emails or search_emails first to find the message_id.

        Args:
            message_id: The Gmail message ID to read.
        """
        client = _get_client()
        return await client.read_message(message_id)
