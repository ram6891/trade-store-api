from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy.orm import Session

from trade_store.config import settings
from trade_store.database import Base, engine, get_db
from trade_store.exception import (
    LowerVersionTradeError,
    PastMaturityDateError,
    TradeNotFoundError,
)
from trade_store.schemas import ExpireSweepResponse, TradeCreate, TradeResponse
from trade_store.service import TradeStoreService


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/trades", response_model=TradeResponse, status_code=status.HTTP_201_CREATED)
def create_or_update_trade(
    payload: TradeCreate,
    db: Session = Depends(get_db),
) -> TradeResponse:
    service = TradeStoreService(db)
    try:
        record = service.ingest_trade(payload)
        return TradeResponse.model_validate(record)
    except PastMaturityDateError as exc:
        raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail={"code": "PAST_MATURITY_DATE", "message": str(exc)},
    ) from exc
    except LowerVersionTradeError as exc:
        raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail={"code": "LOWER_VERSION_REJECTED", "message": str(exc)},
    ) from exc


@app.get("/trades", response_model=list[TradeResponse])
def get_trades(
    trade_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[TradeResponse]:
    service = TradeStoreService(db)
    records = service.list_trades(trade_id=trade_id)
    return [TradeResponse.model_validate(r) for r in records]


@app.get("/trades/{trade_id}/versions/{version}", response_model=TradeResponse)
def get_trade_by_version(
    trade_id: str,
    version: int,
    db: Session = Depends(get_db),
) -> TradeResponse:
    service = TradeStoreService(db)
    try:
        record = service.get_trade_version(trade_id=trade_id, version=version)
        return TradeResponse.model_validate(record)
    except TradeNotFoundError as exc:
        raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={"code": "TRADE_NOT_FOUND", "message": str(exc)},
    ) from exc


@app.post("/trades/expire-sweep", response_model=ExpireSweepResponse)
def run_expiration_sweep(db: Session = Depends(get_db)) -> ExpireSweepResponse:
    from datetime import date

    service = TradeStoreService(db)
    updated = service.expire_matured_trades()
    return ExpireSweepResponse(updated_count=updated, as_of_date=date.today())
