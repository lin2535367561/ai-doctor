#!/usr/bin/env python3
"""Basic usage example for AI Doctor.

Before running, make sure Chrome is started with remote debugging:
    chrome --remote-debugging-port=9222

Or on Windows:
    chrome.exe --remote-debugging-port=9222 --user-data-dir=<your-profile>

Also ensure you are logged into the AI sites you want to consult.
"""

import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.doctor import Doctor
from src.sites import ALL_SITES


async def main():
    question = sys.argv[1] if len(sys.argv) > 1 else "What is quantum entanglement?"

    doctor = Doctor()

    print(f"🏥 AI Doctor v2.0")
    print(f"Question: {question}\n")

    # Option 1: Ask a single AI
    answer = await doctor.ask(ALL_SITES["DeepSeek"], question)
    if answer:
        print(f"\n{'=' * 50}")
        print(f"DeepSeek's answer:")
        print(f"{'=' * 50}")
        print(answer[:2000])

    # Option 2: Ask all AIs sequentially
    # results = await doctor.ask_multiple(list(ALL_SITES.values()), question)

    # Option 3: Ask all AIs in parallel (faster)
    # results = await doctor.ask_parallel(list(ALL_SITES.values()), question)

    # Print results
    # for name, answer in results.items():
    #     status = "✅" if answer and len(answer) > 20 else "❌"
    #     print(f"\n{name}: {status} ({len(answer)} chars)")


if __name__ == "__main__":
    asyncio.run(main())
