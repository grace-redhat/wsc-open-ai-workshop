from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.prebuilt import create_react_agent
import os
from .prompts import SYSTEM_PROMPT

_agent = None


async def get_agent():
    """
    Singleton agent. Built once on startup, reused across requests.
    Uses MCP SSE transport to connect to the Jadran Air tool server.
    """
    global _agent
    if _agent is not None:
        return _agent

    llm = ChatOpenAI(
        base_url=os.getenv("VLLM_URL", "http://localhost:11434") + "/v1",
        api_key="unused",
        model=os.getenv("VLLM_MODEL", "granite-3.3-8b-instruct"),
        temperature=0.1,
        max_tokens=2048,
    )

    mcp_url = os.getenv("MCP_URL", "http://localhost:3000")

    async with MultiServerMCPClient(
        {
            "jadranair": {
                "url": mcp_url + "/sse",
                "transport": "sse",
            }
        }
    ) as client:
        tools = client.get_tools()

    _agent = create_react_agent(
        llm,
        tools,
        state_modifier=SYSTEM_PROMPT,
    )
    return _agent


async def run_agent(question: str) -> str:
    """Invoke the agent and return the final text response."""
    agent = await get_agent()
    result = await agent.ainvoke({"messages": [("human", question)]})
    # Last message in the list is the final assistant response
    return result["messages"][-1].content
