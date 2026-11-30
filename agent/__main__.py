"""CLI entrypoint: `python -m agent "task"` or `python -m agent --demo`."""

from __future__ import annotations

import argparse
import asyncio
import sys

from dotenv import load_dotenv

from agent.llm import build_llm_provider_from_env
from agent.mcp_client import build_mcp_client_from_env
from agent.runner import DEFAULT_MAX_STEPS, run_agent_task

DEMO_TASK = (
    "Evaluate this PUBG listing: "
    "'حساب ببجي لفل 75 امفور تلجي لفل 5 مع مومياء وسعره 6000 جنيه'. "
    "If the fair price is under 10000 EGP, create an alert rule named 'Glacier Watch' "
    "for item_keyword 'glacier' with max_price_egp set to that fair price."
)


async def _run(task: str, max_steps: int) -> int:
    mcp_client = build_mcp_client_from_env()
    llm = build_llm_provider_from_env()
    async with mcp_client.connect() as connected:
        await run_agent_task(task, mcp_client=connected, llm=llm, max_steps=max_steps)
    return 0


def main() -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(description="PUBG Oracle AI Agent (MCP Streamable HTTP client)")
    parser.add_argument("task", nargs="?", help="Natural-language task for the agent")
    parser.add_argument("--demo", action="store_true", help="Run the built-in multi-step chained demo task")
    parser.add_argument("--max-steps", type=int, default=DEFAULT_MAX_STEPS, help="Max tool-calling steps")
    args = parser.parse_args()

    task = DEMO_TASK if args.demo else (args.task or "").strip()
    if not task:
        parser.error("Provide a task string or pass --demo")

    return asyncio.run(_run(task, args.max_steps))


if __name__ == "__main__":
    sys.exit(main())
