"""
Initial Access Agent
Memory tools conditionally loaded — Groq does not support langmem's
"read" action and will throw a tool schema validation error if included.
"""

from langgraph.prebuilt import create_react_agent
from langmem import create_manage_memory_tool, create_search_memory_tool
from src.prompts.prompt_loader import load_prompt
from src.tools.handoff import handoff_to_planner, handoff_to_reconnaissance, handoff_to_summary
from src.utils.memory import get_store
from src.utils.llm.config_manager import get_current_llm, get_current_llm_config
from src.utils.mcp.mcp_loader import load_mcp_tools
from src.utils.llm.config_manager import get_llm_for_agent

async def make_initaccess_agent():
    llm = get_llm_for_agent("Initial_Access")
    store = get_store()
    config = get_current_llm_config()

    mcp_tools = await load_mcp_tools(agent_name=["initial_access"])

    swarm_tools = [
        handoff_to_reconnaissance,
        handoff_to_planner,
        handoff_to_summary,
    ]

    mem_tools = []
    if config.provider == "gemini":
        mem_tools = [
            create_manage_memory_tool(namespace=("memories",)),
            create_search_memory_tool(namespace=("memories",)),
        ]

    return create_react_agent(
        model=llm,
        tools=mcp_tools + swarm_tools + mem_tools,
        store=store,
        name="Initial_Access",
        prompt=load_prompt("initial_access", "swarm"),
    )