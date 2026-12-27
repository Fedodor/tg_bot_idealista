"""Run the offline example without credentials or network access."""
import asyncio

from app.services.ranking import sample_matches


async def run_demo():
    for result in await sample_matches():
        print(f"{result.title} | EUR {result.price:.0f} | {result.score}/100 ({result.band})")
        print(", ".join(result.reasons))


if __name__ == "__main__":
    asyncio.run(run_demo())
