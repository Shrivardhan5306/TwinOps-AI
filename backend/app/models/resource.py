from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, JSON, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database.connection import Base


class Resource(Base):
    __tablename__ = "resources"

    id = Column(Integer, primary_key=True, index=True)
    resource_id = Column(String(255), nullable=False, index=True)
    cloud_account_id = Column(
        Integer,
        ForeignKey("cloud_accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    provider = Column(String(50), nullable=False, index=True)
    resource_type = Column(String(100), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    region = Column(String(100), nullable=True)
    status = Column(String(50), nullable=True)
    tags = Column(JSON, default=dict)
    resource_metadata = Column(JSON, default=dict)
    is_mock = Column(Boolean, default=False)
    discovered_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    cloud_account = relationship("CloudAccount", back_populates="resources")

    __table_args__ = (
        UniqueConstraint("cloud_account_id", "resource_id", name="uq_account_resource_id"),
    )
