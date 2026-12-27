"""
Unit tests for source adapters.
"""
from __future__ import annotations

import os
import json
import pytest
from app.sources.manual_import import ManualImportSource
from app.sources.normalized_listing import NormalizedListing

@pytest.mark.asyncio
async def test_manual_import_json(tmp_path):
    """Verifies that ManualImportSource correctly parses a JSON file."""
    data = [
        {"external_id": "1", "url": "https://example.com/1", "title": "Apartment A", "price": 1000, "city": "Barcelona", "rooms": 2},
        {"external_id": "2", "url": "https://example.com/2", "title": "Room B", "price": 500, "city": "Madrid", "rental_type": "room"}
    ]
    file_path = tmp_path / "test.json"
    file_path.write_text(json.dumps(data))
    
    source = ManualImportSource(str(file_path))
    listings = await source.fetch_listings()
    
    assert len(listings) == 2
    assert listings[0].title == "Apartment A"
    assert listings[0].price == 1000
    assert listings[1].city == "Madrid"
    assert listings[1].rental_type == "room"
    assert isinstance(listings[0], NormalizedListing)


@pytest.mark.asyncio
async def test_manual_import_csv(tmp_path):
    """Verifies that ManualImportSource correctly parses a CSV file."""
    csv_content = (
        "external_id,url,title,price,city,rooms\n"
        "1,https://example.com/1,Flat X,1500,Barcelona,3\n"
        "2,https://example.com/2,Studio Y,900,Barcelona,1"
    )
    file_path = tmp_path / "test.csv"
    file_path.write_text(csv_content)
    
    source = ManualImportSource(str(file_path))
    listings = await source.fetch_listings()
    
    assert len(listings) == 2
    assert listings[0].title == "Flat X"
    assert listings[0].price == 1500.0
    assert listings[1].rooms == 1
    assert isinstance(listings[0], NormalizedListing)
