"""Offline demo using the same import, matching and scoring as the bot."""
import asyncio
from pathlib import Path

from app.db.models import Listing, RentalType, UserSearch
from app.services.deduplication import generate_dedup_hash
from app.services.matching import check_hard_filters
from app.services.scoring import calculate_score, get_score_band
from app.sources.manual_import import ManualImportSource


async def run_demo():
    source = ManualImportSource(str(Path(__file__).resolve().parents[1] / "import_samples.json"))
    search = UserSearch(city="Barcelona", max_price=1000, rental_type=RentalType.BOTH,
                        preferred_areas=["Gràcia", "Eixample"])
    seen = set()
    for item in await source.fetch_listings():
        key = generate_dedup_hash(item)
        if key in seen:
            continue
        seen.add(key)
        listing = Listing(**item.model_dump(exclude={"raw_data", "extracted_at", "rental_type"}),
                          rental_type=RentalType(item.rental_type.upper()))
        if check_hard_filters(listing, search):
            score, reasons = calculate_score(listing, search)
            print(f"{listing.title} | EUR {listing.price:.0f} | {score}/100 ({get_score_band(score)})")
            print(", ".join(reasons))


if __name__ == "__main__":
    asyncio.run(run_demo())
