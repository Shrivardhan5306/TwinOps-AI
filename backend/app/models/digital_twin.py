from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, JSON, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database.connection import Base


class DigitalTwin(Base):
    __tablename__ = "digital_twins"

    id = Column(Integer, primary_key=True, index=True)
    resource_id = Column(String(255), nullable=False, index=True)
    cloud_account_id = Column(
        Integer,
        ForeignKey("cloud_accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    resource_db_id = Column(
        Integer,
        ForeignKey("resources.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    provider = Column(String(50), nullable=False, index=True)
    resource_type = Column(String(100), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    region = Column(String(100), nullable=True)
    status = Column(String(50), nullable=True)
    configuration = Column(JSON, default=dict)
    twin_metadata = Column(JSON, default=dict)
    is_mock = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_synced_at = Column(DateTime, default=datetime.utcnow)

    cloud_account = relationship("CloudAccount")
    resource = relationship("Resource")

    outgoing_relationships = relationship(
        "DigitalTwinRelationship",
        foreign_keys="DigitalTwinRelationship.source_twin_id",
        back_populates="source_twin",
        cascade="all, delete-orphan"
    )
    incoming_relationships = relationship(
        "DigitalTwinRelationship",
        foreign_keys="DigitalTwinRelationship.target_twin_id",
        back_populates="target_twin",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("cloud_account_id", "resource_id", name="uq_twin_account_resource"),
    )


class DigitalTwinRelationship(Base):
    __tablename__ = "digital_twin_relationships"

    id = Column(Integer, primary_key=True, index=True)
    cloud_account_id = Column(
        Integer,
        ForeignKey("cloud_accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    source_twin_id = Column(
        Integer,
        ForeignKey("digital_twins.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    target_twin_id = Column(
        Integer,
        ForeignKey("digital_twins.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    relationship_type = Column(String(50), nullable=False, index=True)
    rel_metadata = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    source_twin = relationship(
        "DigitalTwin",
        foreign_keys=[source_twin_id],
        back_populates="outgoing_relationships"
    )
    target_twin = relationship(
        "DigitalTwin",
        foreign_keys=[target_twin_id],
        back_populates="incoming_relationships"
    )

    __table_args__ = (
        UniqueConstraint("source_twin_id", "target_twin_id", "relationship_type", name="uq_twin_relationship"),
    )
