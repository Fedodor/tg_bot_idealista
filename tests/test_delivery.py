from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import select

from app.db.models import Language, Listing, Match, Notification, NotificationStatus, RentalType, User
from app.services.notifications import send_listing_alert


@pytest.mark.parametrize("timeout", [False, True])
async def test_delivery_is_claimed_before_contacting_telegram(sessions, timeout):
    async with sessions() as db:
        user = User(telegram_id=-123456, language=Language.RU)
        flat = Listing(title="Example", url="https://example.org/1", source="fixture",
                       external_id="test", rental_type=RentalType.APARTMENT, price=800,
                       analysis=None)
        match = Match(user=user, listing=flat, match_score=80, should_notify=True)
        db.add(match)
        await db.commit()

    async def send(**kwargs):
        assert "Квартира" in kwargs["text"]
        async with sessions() as db:
            state = await db.scalar(select(Notification.status).where(Notification.match_id == match.id))
            assert state == NotificationStatus.PENDING
        if timeout:
            raise TimeoutError
        return SimpleNamespace(message_id=7, date=datetime.now(timezone.utc))

    bot = SimpleNamespace(send_message=AsyncMock(side_effect=send))
    assert await send_listing_alert(bot, match, flat, user) == (not timeout)
    assert not await send_listing_alert(bot, match, flat, user)
    bot.send_message.assert_awaited_once()
    async with sessions() as db:
        row = (await db.scalars(select(Notification).where(Notification.match_id == match.id))).one()
        assert row.status == (NotificationStatus.PENDING if timeout else NotificationStatus.SENT)
        assert row.telegram_message_id == (None if timeout else 7)
