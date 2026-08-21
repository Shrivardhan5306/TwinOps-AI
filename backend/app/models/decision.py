from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Text
from app.database.connection import Base


class DecisionRecord(Base):
    """
    SQLAlchemy model for storing multi-cloud decision intelligence records in PostgreSQL.
    """
    __tablename__ = "decision_records"

    id = Column(Integer, primary_key=True, index=True)
    decision_id = Column(String(64), unique=True, index=True, nullable=False)
    application_name = Column(String(128), nullable=False)
    cloud_account_id = Column(Integer, nullable=True, index=True)
    recommended_provider = Column(String(32), nullable=False)
    recommended_region = Column(String(64), nullable=False)
    final_score = Column(Float, nullable=False)
    decision_timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    criteria_scores = Column(JSON, nullable=False)
    weights_used = Column(JSON, nullable=False)
    candidate_rankings = Column(JSON, nullable=False)
    explanation = Column(JSON, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "decision_id": self.decision_id,
            "application_name": self.application_name,
            "cloud_account_id": self.cloud_account_id,
            "recommended_provider": self.recommended_provider,
            "recommended_region": self.recommended_region,
            "final_score": round(self.final_score, 2),
            "decision_timestamp": self.decision_timestamp.isoformat() if self.decision_timestamp else None,
            "criteria_scores": self.criteria_scores,
            "weights_used": self.weights_used,
            "candidate_rankings": self.candidate_rankings,
            "explanation": self.explanation
        }
