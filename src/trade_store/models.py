from datetime import date

from sqlalchemy import Column, Date, Integer, String, UniqueConstraint

from trade_store.database import Base


class TradeRecord(Base):
    __tablename__ = "trades"
    __table_args__ = (UniqueConstraint("trade_id", "version", name="uq_trade_id_version"),)

    id = Column(Integer, primary_key=True, index=True)
    trade_id = Column(String(64), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    counter_party_id = Column(String(64), nullable=False)
    portfolio_id = Column(String(64), nullable=False)
    maturity_date = Column(Date, nullable=False)
    created_date = Column(Date, nullable=False, default=date.today)
    expired = Column(String(1), nullable=False, default="N")
