import asyncio
from app.agent import mcp_tools
mcp_tools.MCP_ENABLED = True
mcp_tools.MCP_SERVERS["time"]["command"] = "uvx-wrong"
print(asyncio.run(mcp_tools.get_mcp_tools()))