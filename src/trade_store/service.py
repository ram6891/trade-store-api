from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from trade_store.exception import (
    LowerVersionTradeError,
    PastMaturityDateError,
    TradeNotFoundError,
)
from trade_store.models import TradeRecord
from trade_store.schemas import TradeCreate


class TradeStoreService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def expire_matured_trades(self, as_of: date | None = None) -> int:
        reference_date = as_of or date.today()
        stmt = select(TradeRecord).where(
            TradeRecord.maturity_date < reference_date,
            TradeRecord.expired != "Y",
        )
        trades_to_expire = list(self.db.scalars(stmt).all())
        for trade in trades_to_expire:
            trade.expired = "Y"
        if trades_to_expire:
            self.db.commit()
            for trade in trades_to_expire:
                self.db.refresh(trade)
        return len(trades_to_expire)

    def ingest_trade(self, payload: TradeCreate, as_of: date | None = None) -> TradeRecord:
        reference_date = as_of or date.today()

        # Rule 2: Reject trades with maturity date earlier than today's date
        if payload.maturity_date < reference_date:
            raise PastMaturityDateError(
                f"Trade {payload.trade_id} v{payload.version} has maturity_date "
                f"{payload.maturity_date.isoformat()} earlier than today ({reference_date.isoformat()})."
            )

        existing_versions = list(
            self.db.scalars(
                select(TradeRecord)
                .where(TradeRecord.trade_id == payload.trade_id)
                .order_by(TradeRecord.version.asc())
            ).all()
        )

        effective_created_date = payload.created_date or reference_date
        computed_expired = "Y" if payload.maturity_date < reference_date else "N"

        if existing_versions:
            max_version = existing_versions[-1].version

            # Rule 1a: Reject lower version
            if payload.version < max_version:
                raise LowerVersionTradeError(
                    f"Incoming trade {payload.trade_id} version {payload.version} is lower "
                    f"than existing max version {max_version}."
                )

            # Rule 1b: Same version replaces existing record
            if payload.version == max_version:
                target = existing_versions[-1]
                target.counter_party_id = payload.counter_party_id
                target.portfolio_id = payload.portfolio_id
                target.maturity_date = payload.maturity_date
                target.created_date = effective_created_date
                target.expired = computed_expired
                self.db.commit()
                self.db.refresh(target)
                return target

        # Rule 1c: Higher version (or first version for trade_id) is inserted
        record = TradeRecord(
            trade_id=payload.trade_id,
            version=payload.version,
            counter_party_id=payload.counter_party_id,
            portfolio_id=payload.portfolio_id,
            maturity_date=payload.maturity_date,
            created_date=effective_created_date,
            expired=computed_expired,
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def list_trades(self, trade_id: str | None = None, as_of: date | None = None) -> list[TradeRecord]:
        self.expire_matured_trades(as_of=as_of)
        stmt = select(TradeRecord)
        if trade_id:
            stmt = stmt.where(TradeRecord.trade_id == trade_id)
        stmt = stmt.order_by(TradeRecord.trade_id.asc(), TradeRecord.version.asc())
        return list(self.db.scalars(stmt).all())

    def get_trade_version(
        self, trade_id: str, version: int, as_of: date | None = None
    ) -> TradeRecord:
        self.expire_matured_trades(as_of=as_of)
        record = self.db.scalar(
            select(TradeRecord).where(
                TradeRecord.trade_id == trade_id,
                TradeRecord.version == version,
            )
        )
        if not record:
            raise TradeNotFoundError(f"Trade {trade_id} version {version} not found.")
        return record
