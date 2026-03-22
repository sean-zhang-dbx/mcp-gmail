"""
Entry point for the Gmail MCP Server.

Starts uvicorn serving the combined FastAPI + FastMCP application.
"""

import argparse

import uvicorn


def main():
    parser = argparse.ArgumentParser(description="Gmail MCP Server")
    parser.add_argument(
        "--port", type=int, default=8000, help="Port to listen on (default 8000)"
    )
    args = parser.parse_args()

    uvicorn.run(
        "server.app:combined_app",
        host="0.0.0.0",
        port=args.port,
    )


if __name__ == "__main__":
    main()
