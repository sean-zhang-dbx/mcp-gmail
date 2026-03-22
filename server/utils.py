"""
Shared utilities: header capture for Databricks App auth, workspace client factory.
"""

from __future__ import annotations

import contextvars
import os

from databricks.sdk import WorkspaceClient

header_store: contextvars.ContextVar[dict[str, str]] = contextvars.ContextVar("header_store")


def get_workspace_client() -> WorkspaceClient:
    return WorkspaceClient()


def get_user_authenticated_workspace_client() -> WorkspaceClient:
    if "DATABRICKS_APP_NAME" not in os.environ:
        return WorkspaceClient()

    headers = header_store.get({})
    token = headers.get("x-forwarded-access-token")
    if not token:
        raise ValueError(
            "Authentication token not found in request headers (x-forwarded-access-token)."
        )
    return WorkspaceClient(token=token, auth_type="pat")
