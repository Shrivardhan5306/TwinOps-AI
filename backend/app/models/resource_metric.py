from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship

from app.database.connection import Base


class ResourceMetric(Base):
    __tablename__ = "resource_metrics"

    id = Column(Integer, primary_key=True, index=True)
    resource_id = Column(Integer, ForeignKey("resources.id", ondelete="CASCADE"), nullable=False, index=True)
    cloud_account_id = Column(Integer, ForeignKey("cloud_accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    cpu_utilization_pct = Column(Float, nullable=True)
    memory_utilization_pct = Column(Float, nullable=True)
    storage_utilization_pct = Column(Float, nullable=True)
    network_in_bytes = Column(Float, nullable=True)
    network_out_bytes = Column(Float, nullable=True)
    latency_ms = Column(Float, nullable=True)
    error_rate_pct = Column(Float, nullable=True)
    metric_metadata = Column(JSON, default=dict)

    resource = relationship("Resource")
    cloud_account = relationship("CloudAccount")

    def to_dict(self):
        return {
            "id": self.id,
            "resource_id": self.resource_id,
            "cloud_account_id": self.cloud_account_id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "cpu_utilization_pct": self.cpu_utilization_pct,
            "memory_utilization_pct": self.memory_utilization_pct,
            "storage_utilization_pct": self.storage_utilization_pct,
            "network_in_bytes": self.network_in_bytes,
            "network_out_bytes": self.network_out_bytes,
            "latency_ms": self.latency_ms,
            "error_rate_pct": self.error_rate_pct,
            "metadata": self.metric_metadata or {}
        }
