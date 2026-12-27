"""Rank a bounded batch with the same filters and scoring as the bot."""
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.db.models import Listing, RentalType, UserSearch
from app.services.deduplication import generate_dedup_hash
from app.services.matching import check_hard_filters
from app.services.scoring import calculate_score, get_score_band
from app.sources.manual_import import ManualImportSource
from app.sources.normalized_listing import NormalizedListing


class Preferences(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    city: str = Field(default="Barcelona", min_length=1, max_length=100)
    max_price: int = Field(default=1000, gt=0, le=1_000_000)
    rental_type: Literal["apartment", "room", "both"] = "both"
    preferred_areas: list[str] = Field(default_factory=list, max_length=30)


class Result(BaseModel):
    title: str
    price: float
    score: int
    band: str
    reasons: list[str]


def rank(items: list[NormalizedListing], preferences: Preferences) -> list[Result]:
    search = UserSearch(city=preferences.city, max_price=preferences.max_price,
                        rental_type=RentalType(preferences.rental_type.upper()),
                        preferred_areas=preferences.preferred_areas)
    seen = set()
    matches = []
    for item in items:
        listing = Listing(
            **item.model_dump(exclude={"raw_data", "extracted_at", "rental_type", "has_elevator"}),
            has_elevator=item.has_lift if item.has_elevator is None else item.has_elevator,
            rental_type=RentalType(item.rental_type.upper()),
        )
        if not check_hard_filters(listing, search):
            continue
        key = generate_dedup_hash(item)
        if key in seen:
            continue
        seen.add(key)
        score, reasons = calculate_score(listing, search)
        matches.append(Result(title=item.title, price=item.price, score=score,
                              band=get_score_band(score), reasons=reasons))
    return sorted(matches, key=lambda match: (-match.score, match.price, match.title))


async def sample_matches(budget: int = 1000) -> list[Result]:
    path = Path(__file__).resolve().parents[2] / "import_samples.json"
    items = await ManualImportSource(str(path)).fetch_listings()
    return rank(items, Preferences(max_price=budget, preferred_areas=["Gràcia", "Eixample"]))
