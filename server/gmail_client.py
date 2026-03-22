"""
Async Gmail API client using httpx.

Handles OAuth2 token refresh, sending, listing, searching, and reading emails.
"""

from __future__ import annotations

import base64
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import httpx

from .config import QUOTA_PROJECT, GoogleCredentials

GMAIL_BASE = "https://gmail.googleapis.com/gmail/v1/users/me"
TOKEN_URL = "https://oauth2.googleapis.com/token"


class GmailClient:
    def __init__(self, credentials: GoogleCredentials) -> None:
        self._creds = credentials
        self._access_token: str | None = None
        self._token_expiry: float = 0
        self._http = httpx.AsyncClient(timeout=30)

    # ------------------------------------------------------------------
    # Token management
    # ------------------------------------------------------------------

    async def _ensure_token(self) -> str:
        if self._access_token and time.time() < self._token_expiry - 60:
            return self._access_token

        resp = await self._http.post(
            TOKEN_URL,
            data={
                "client_id": self._creds.client_id,
                "client_secret": self._creds.client_secret,
                "refresh_token": self._creds.refresh_token,
                "grant_type": "refresh_token",
            },
        )
        resp.raise_for_status()
        body = resp.json()
        self._access_token = body["access_token"]
        self._token_expiry = time.time() + body.get("expires_in", 3600)
        return self._access_token

    async def _headers(self) -> dict[str, str]:
        token = await self._ensure_token()
        h: dict[str, str] = {"Authorization": f"Bearer {token}"}
        if QUOTA_PROJECT:
            h["x-goog-user-project"] = QUOTA_PROJECT
        return h

    async def _get(self, path: str, params: dict | None = None) -> dict:
        headers = await self._headers()
        resp = await self._http.get(f"{GMAIL_BASE}{path}", headers=headers, params=params)
        resp.raise_for_status()
        return resp.json()

    async def _post(self, path: str, json_body: dict) -> dict:
        headers = await self._headers()
        resp = await self._http.post(
            f"{GMAIL_BASE}{path}", headers=headers, json=json_body
        )
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def get_my_email(self) -> str:
        """Return the authenticated user's email address."""
        profile = await self._get("/profile")
        return profile["emailAddress"]

    async def send(self, *, to: str, subject: str, body: str, html: str | None = None) -> dict:
        """Send an email. If *html* is provided, send as multipart/alternative."""
        if html:
            msg = MIMEMultipart("alternative")
            msg.attach(MIMEText(body, "plain"))
            msg.attach(MIMEText(html, "html"))
        else:
            msg = MIMEText(body, "plain")

        msg["To"] = to
        msg["Subject"] = subject

        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")
        return await self._post("/messages/send", {"raw": raw})

    async def list_messages(
        self,
        *,
        max_results: int = 10,
        label: str = "INBOX",
        query: str | None = None,
    ) -> list[dict]:
        """List messages matching optional query, returning lightweight summaries."""
        params: dict[str, str | int] = {"maxResults": max_results}
        if label:
            params["labelIds"] = label
        if query:
            params["q"] = query
            params.pop("labelIds", None)  # query and labelIds don't mix well

        data = await self._get("/messages", params=params)
        messages = data.get("messages", [])

        summaries = []
        for stub in messages:
            detail = await self._get(f"/messages/{stub['id']}", params={"format": "metadata"})
            summaries.append(_extract_summary(detail))
        return summaries

    async def search(self, *, query: str, max_results: int = 10) -> list[dict]:
        """Search messages using Gmail query syntax."""
        return await self.list_messages(max_results=max_results, label="", query=query)

    async def read_message(self, message_id: str) -> dict:
        """Return full message content for a given message ID."""
        detail = await self._get(f"/messages/{message_id}", params={"format": "full"})
        summary = _extract_summary(detail)
        summary["body"] = _extract_body(detail)
        return summary

    async def close(self) -> None:
        await self._http.aclose()


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def _header_value(headers: list[dict], name: str) -> str:
    """Pull a header value from the Gmail API headers list."""
    for h in headers:
        if h["name"].lower() == name.lower():
            return h["value"]
    return ""


def _extract_summary(msg: dict) -> dict:
    headers = msg.get("payload", {}).get("headers", [])
    return {
        "id": msg["id"],
        "threadId": msg.get("threadId", ""),
        "snippet": msg.get("snippet", ""),
        "from": _header_value(headers, "From"),
        "to": _header_value(headers, "To"),
        "subject": _header_value(headers, "Subject"),
        "date": _header_value(headers, "Date"),
    }


def _extract_body(msg: dict) -> str:
    """Decode the plain-text body from a full-format message."""
    payload = msg.get("payload", {})

    # Simple single-part message
    body_data = payload.get("body", {}).get("data")
    if body_data:
        return base64.urlsafe_b64decode(body_data).decode("utf-8", errors="replace")

    # Multipart: find text/plain part first, fall back to text/html
    for part in payload.get("parts", []):
        if part.get("mimeType") == "text/plain":
            data = part.get("body", {}).get("data", "")
            if data:
                return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")

    for part in payload.get("parts", []):
        if part.get("mimeType") == "text/html":
            data = part.get("body", {}).get("data", "")
            if data:
                return base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")

    return "(no readable body)"
