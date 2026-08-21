import uuid
from datetime import datetime, timezone

from sqlalchemy import Float, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Merchant(Base):
    __tablename__ = "merchants"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(150))
    category: Mapped[str] = mapped_column(String(80))
    dispute_rate: Mapped[float] = mapped_column(Float, default=0.0)  # 0.0 - 1.0
    avg_transaction_amount: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    risk_tier: Mapped[str] = mapped_column(String(20), default="standard")  # standard | elevated | high
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
