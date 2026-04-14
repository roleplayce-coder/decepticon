"""
MCP Tool Loader
Patches httpx default timeout before creating MCP client connections.
This prevents ReadTimeout errors when nmap (-p-) or hydra brute-force
take longer than httpx's default 5-second read timeout.
"""

import json
import warnings
import httpx
from langchain_mcp_adapters.client import MultiServerMCPClient

# Patch httpx default timeout globally — must be done before any client is created.
# nmap full port scan (-p-) takes 2-3 minutes. hydra brute-force can take longer.
# Default httpx timeout is 5 seconds which is far too short for these tools.
_LONG_TIMEOUT = httpx.Timeout(
    connect=30.0,   # 30s to establish connection
    read=600.0,     # 10 minutes to read response (covers nmap + hydra)
    write=30.0,     # 30s to send request
    pool=30.0,      # 30s to get connection from pool
)

# Monkey-patch httpx.Client and AsyncClient default timeout
httpx._config.DEFAULT_TIMEOUT_CONFIG = _LONG_TIMEOUT


def _load_config() -> dict:
    try:
        with open("mcp_config.json", "r") as f:
            return json.load(f)
    except Exception as e:
        print(f"❌ Failed to load mcp_config.json: {e}")
        return {}


def _select_servers(config: dict, agent_name: list[str] | None) -> dict:
    agents = (
        {a: config[a] for a in agent_name if a in config}
        if agent_name
        else config
    )

    servers = {}
    for agent, agent_servers in agents.items():
        if not agent_servers:
            continue
        for server_name, server_config in agent_servers.items():
            if "transport" not in server_config:
                server_config["transport"] = (
                    "streamable_http" if "url" in server_config else "stdio"
                )
            servers[server_name] = server_config

    return servers


async def load_mcp_tools(agent_name: list[str] | None = None) -> list:
    """Load MCP tools for the specified agents."""
    config = _load_config()
    if not config:
        return []

    servers = _select_servers(config, agent_name)
    if not servers:
        return []

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            client = MultiServerMCPClient(servers)
            tools = await client.get_tools()

        print(f"✅ Loaded {len(tools)} MCP tools for {agent_name}")
        return tools

    except Exception as e:
        print(f"❌ MCP tool loading failed for {agent_name}: {e}")
        return []