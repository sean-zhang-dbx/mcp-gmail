"""
Configuration and Google OAuth credential management.

Local dev: reads ~/.config/gcloud/application_default_credentials.json
Databricks App: reads GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET / GOOGLE_REFRESH_TOKEN env vars
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

_ADC_PATH = Path.home() / ".config" / "gcloud" / "application_default_credentials.json"

# GCP project used for quota attribution on Gmail API calls
QUOTA_PROJECT = os.getenv("GOOGLE_QUOTA_PROJECT", "")


@dataclass(frozen=True)
class GoogleCredentials:
    client_id: str
    client_secret: str
    refresh_token: str


def load_credentials() -> GoogleCredentials:
    """Return Google OAuth credentials from env vars or local ADC file."""
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    refresh_token = os.getenv("GOOGLE_REFRESH_TOKEN")

    if client_id and client_secret and refresh_token:
        return GoogleCredentials(
            client_id=client_id,
            client_secret=client_secret,
            refresh_token=refresh_token,
        )

    if _ADC_PATH.exists():
        data = json.loads(_ADC_PATH.read_text())
        if data.get("type") == "authorized_user":
            return GoogleCredentials(
                client_id=data["client_id"],
                client_secret=data["client_secret"],
                refresh_token=data["refresh_token"],
            )

    raise RuntimeError(
        "Google credentials not found. Either set GOOGLE_CLIENT_ID / "
        "GOOGLE_CLIENT_SECRET / GOOGLE_REFRESH_TOKEN env vars, or run "
        "'gcloud auth application-default login' with Gmail scopes."
    )


def get_default_recipient() -> str | None:
    return os.getenv("DEFAULT_RECIPIENT") or None
