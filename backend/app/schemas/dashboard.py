from pydantic import BaseModel

from app.schemas.transaction import TransactionListItem


class DashboardStats(BaseModel):
    total_investigated: int
    pending_review_count: int
    approved_count: int
    verify_recommended_count: int
    held_count: int
    rejected_count: int
    avg_risk_score: float
    recent_high_risk: list[TransactionListItem]
