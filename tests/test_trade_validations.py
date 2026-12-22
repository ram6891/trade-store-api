from datetime import date, timedelta

import pytest

from trade_store.exception import LowerVersionTradeError, PastMaturityDateError
from trade_store.schemas import TradeCreate
from trade_store.service import TradeStoreService


def test_reject_lower_version_trade(db_session):
    today = date(2026, 12, 13)
    service = TradeStoreService(db_session)

    service.ingest_trade(
        TradeCreate(
            trade_id="T2",
            version=2,
            counter_party_id="CP-2",
            portfolio_id="B1",
            maturity_date=date(2027, 5, 20),
        ),
        as_of=today,
    )

    with pytest.raises(LowerVersionTradeError):
        service.ingest_trade(
            TradeCreate(
                trade_id="T2",
                version=1,
                counter_party_id="CP-1",
                portfolio_id="B1",
                maturity_date=date(2027, 5, 20),
            ),
            as_of=today,
        )


def test_same_version_replaces_existing_record(db_session):
    today = date(2026, 12, 13)
    service = TradeStoreService(db_session)

    service.ingest_trade(
        TradeCreate(
            trade_id="T1",
            version=1,
            counter_party_id="CP-1",
            portfolio_id="B1",
            maturity_date=date(2027, 5, 20),
        ),
        as_of=today,
    )

    updated = service.ingest_trade(
        TradeCreate(
            trade_id="T1",
            version=1,
            counter_party_id="CP-1-UPDATED",
            portfolio_id="B2",
            maturity_date=date(2028, 6, 15),
        ),
        as_of=today,
    )

    trades = service.list_trades(trade_id="T1", as_of=today)
    assert len(trades) == 1
    assert updated.counter_party_id == "CP-1-UPDATED"
    assert updated.portfolio_id == "B2"
    assert updated.maturity_date == date(2028, 6, 15)


def test_reject_trade_with_maturity_earlier_than_today(db_session):
    today = date(2026, 12, 13)
    service = TradeStoreService(db_session)

    with pytest.raises(PastMaturityDateError):
        service.ingest_trade(
            TradeCreate(
                trade_id="T3",
                version=1,
                counter_party_id="CP-3",
                portfolio_id="B2",
                maturity_date=today - timedelta(days=1),
            ),
            as_of=today,
        )


def test_auto_mark_expired_when_maturity_date_passed(db_session):
    initial_day = date(2026, 12, 13)
    future_day = date(2027, 6, 1)
    service = TradeStoreService(db_session)

    service.ingest_trade(
        TradeCreate(
            trade_id="T1",
            version=1,
            counter_party_id="CP-1",
            portfolio_id="B1",
            maturity_date=date(2027, 5, 20),
        ),
        as_of=initial_day,
    )

    before_expiry = service.get_trade_version("T1", 1, as_of=initial_day)
    assert before_expiry.expired == "N"

    after_expiry = service.get_trade_version("T1", 1, as_of=future_day)
    assert after_expiry.expired == "Y"
