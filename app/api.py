"""Stateless ranking API. No URLs are fetched and no Telegram data is exposed."""
from typing import Annotated, Literal

from fastapi import FastAPI, Query
from pydantic import BaseModel, ConfigDict, Field

from app.services.ranking import Preferences, Result, rank, sample_matches
from app.sources.normalized_listing import NormalizedListing

app = FastAPI(title="Rental Radar", version="1.0.0")


class Candidate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)

    title: str = Field(min_length=1, max_length=200)
    price: float = Field(gt=0, le=1_000_000, description="Monthly rent in EUR")
    city: str = Field(default="Barcelona", min_length=1, max_length=100)
    district: str | None = Field(default=None, max_length=200)
    rental_type: Literal["apartment", "room"] = "apartment"
    area_m2: float | None = Field(default=None, gt=0, le=1_000_000)
    description: str = Field(default="", max_length=5000)
    is_furnished: bool = False
    has_elevator: bool = False


class Batch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    preferences: Preferences
    listings: list[Candidate] = Field(min_length=1, max_length=100)


@app.get("/v1/demo")
async def demo(budget: Annotated[int, Query(gt=0, le=1_000_000)] = 1000) -> list[Result]:
    """Try a monthly budget against the bundled Barcelona listings."""
    return await sample_matches(budget)


@app.post("/v1/rank")
def rank_listings(batch: Batch) -> list[Result]:
    """Filter duplicate listings and rank the remaining matches by score, then rent."""
    items = [
        NormalizedListing(source="batch", external_id=str(index), url="", **candidate.model_dump())
        for index, candidate in enumerate(batch.listings)
    ]
    return rank(items, batch.preferences)
