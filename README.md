# Gmail MCP Server for Databricks Genie Code

An MCP (Model Context Protocol) server that exposes Gmail as tools for
Databricks Genie Code. Send emails, read your inbox, and search messages
directly from the AI assistant.

## Tools

| Tool | Description |
|------|-------------|
| `send_email` | Send an email (defaults to yourself) |
| `list_recent_emails` | List recent inbox messages |
| `search_emails` | Search using Gmail query syntax |
| `read_email` | Read the full content of an email |

## Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) installed
- Google OAuth configured with Gmail scopes

### Google Auth Setup

```bash
gcloud auth application-default login \
  --scopes="openid,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/gmail.modify,https://www.googleapis.com/auth/gmail.send"
```

This stores credentials at `~/.config/gcloud/application_default_credentials.json`.
The server reads them automatically for local development.

## Local Development

```bash
# Install dependencies
uv sync

# Start the server
uv run gmail-mcp-server

# Or with a custom port
uv run gmail-mcp-server --port 9000
```

The MCP endpoint is available at `http://localhost:8000/mcp`.

## Deploy as Databricks App

```bash
# Authenticate to your workspace
databricks auth login --host https://<workspace-hostname>

# Create the app
databricks apps create gmail-mcp-server

# Upload source code
DATABRICKS_USERNAME=$(databricks current-user me | jq -r .userName)
databricks sync . "/Users/$DATABRICKS_USERNAME/gmail-mcp-server"

# Deploy
databricks apps deploy gmail-mcp-server \
  --source-code-path "/Workspace/Users/$DATABRICKS_USERNAME/gmail-mcp-server"
```

Set Google credentials as app environment variables before deploying:
- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`
- `GOOGLE_REFRESH_TOKEN`

## Connect to Genie Code

1. Go to **Catalog > Connections > Create connection**
2. Select **HTTP** as the connection type
3. Enter the app URL + `/mcp` as the endpoint
4. Add the MCP server to Genie Code in Agent Mode
