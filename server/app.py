"""
FastAPI + FastMCP combined application.

Sets up the MCP server with Streamable HTTP transport, registers Gmail tools,
and adds a lightweight health-check route. CORS middleware is required because
Genie Code (at *.cloud.databricks.com) makes cross-origin requests to the app
(at *.aws.databricksapps.com).
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastmcp import FastMCP

from .tools import load_tools
from .utils import header_store

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mcp-gmail")

mcp_server = FastMCP(name="mcp-gmail")

load_tools(mcp_server)

mcp_app = mcp_server.http_app()

app = FastAPI(
    title="Gmail MCP Server",
    description="Gmail MCP Server for Databricks Genie Code",
    version="0.1.0",
    lifespan=mcp_app.lifespan,
)


@app.get("/", include_in_schema=False)
async def health():
    return {"message": "Gmail MCP Server is running", "status": "healthy"}


combined_app = FastAPI(
    title="Gmail MCP Server",
    routes=[
        *mcp_app.routes,
        *app.routes,
    ],
    lifespan=mcp_app.lifespan,
)

combined_app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS", "DELETE"],
    allow_headers=["*"],
    expose_headers=["mcp-session-id"],
)


@combined_app.middleware("http")
async def capture_headers(request: Request, call_next):
    header_store.set(dict(request.headers))
    return await call_next(request)
