#!/usr/bin/env python3
"""Minimal MCP Client using langchain-mcp-adapters"""

import asyncio
import sys
from pathlib import Path
from typing import List

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_core.tools import Tool

_mcp_tools_cache: List[Tool] | None = None


async def _get_mcp_tools_async() -> List[Tool]:
    """Connect to MCP server and get tools."""
    server_script = Path(__file__).parent / "standalone_mcp_server1.py"
    
    client = MultiServerMCPClient({
        "medscribe": {
            "command": sys.executable,
            "args": [str(server_script.absolute())],
            "transport": "stdio",
        }
    })
    
    return await client.get_tools()


def get_mcp_tools_sync() -> List[Tool]:
    """Synchronously get MCP tools."""
    global _mcp_tools_cache
    
    if _mcp_tools_cache is not None:
        return _mcp_tools_cache
    
    tools = asyncio.run(_get_mcp_tools_async())
    _mcp_tools_cache = tools
    return tools


def clear_mcp_tools_cache():
    """Clear the cached tools."""
    global _mcp_tools_cache
    _mcp_tools_cache = None