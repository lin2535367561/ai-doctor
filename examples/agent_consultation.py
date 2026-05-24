#!/usr/bin/env python3
"""Example: Agent self-dispatch for second opinion.

Demonstrates how an AI agent can autonomously decide to consult
another AI when it's stuck on a problem — the core use case for
multi-agent collaboration.

This example simulates an agent that:
1. Tries to solve a problem
2. Detects it's stuck (e.g., repeated failures)
3. Automatically opens a browser to ask another AI
4. Incorporates the advice into its decision
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.doctor import Doctor
from src.sites import ALL_SITES


class AgentWithDoctor:
    """A simple agent that can consult other AIs when stuck."""

    def __init__(self):
        self.doctor = Doctor()
        self.stuck_count = 0
        self.max_retries_before_consulting = 2

    async def try_solve(self, problem: str) -> str:
        """Attempt to solve a problem. Returns solution or empty string."""
        # In a real agent, this would be your actual problem-solving logic.
        # Here we simulate failure to trigger the consultation flow.
        print(f"  🧠 Attempting to solve: {problem[:50]}...")
        # Simulate: we can't solve it ourselves
        return ""

    async def consult_doctor(self, problem: str) -> str:
        """Ask another AI for help."""
        print(f"  🏥 Consulting a specialist AI...")
        # Pick the first available site, or let the agent choose
        site = ALL_SITES["DeepSeek"]
        return await self.doctor.ask(site, problem)

    async def solve(self, problem: str) -> str:
        """Main solve loop with autonomous consultation.

        Decision chain:
        1. Try to solve independently
        2. If stuck, consult another AI (autonomous decision)
        3. Use the consultation to inform next attempt
        """
        # Step 1: Try ourselves
        solution = await self.try_solve(problem)

        if solution:
            return solution

        # Step 2: We're stuck — autonomous decision to consult
        self.stuck_count += 1
        if self.stuck_count >= self.max_retries_before_consulting:
            print(f"  🔄 Stuck after {self.stuck_count} attempts. "
                  f"Initiating multi-agent consultation...")
            advice = await self.consult_doctor(
                f"I'm an AI agent stuck on this problem: {problem}\n"
                f"Can you help me understand the approach or solution?"
            )

            if advice:
                print(f"  📋 Got advice ({len(advice)} chars). "
                      f"Incorporating into next attempt...")
                # In a real agent, feed `advice` back into your reasoning
                return f"[Based on consultation] {advice}"
            else:
                print(f"  ⚠️ Consultation returned no useful result")

        return "Unable to solve"

    async def shutdown(self):
        await self.doctor.shutdown()


async def main():
    problem = (
        sys.argv[1] if len(sys.argv) > 1
        else "How do I implement a binary search tree in Python with "
             "delete operation that handles all edge cases?"
    )

    agent = AgentWithDoctor()
    print(f"🤖 Agent starting...")
    print(f"Problem: {problem}\n")

    result = await agent.solve(problem)
    print(f"\n{'=' * 50}")
    print(f"Result: {result[:1000]}")

    await agent.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
