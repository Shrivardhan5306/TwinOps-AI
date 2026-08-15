from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, Boolean
from app.database.connection import Base


class CloudAccount(Base):
    __tablename__ = "cloud_accounts"

    id = Column(Integer, primary_key=True, index=True)

    provider = Column(String(50), nullable=False)

    account_name = Column(String(100), nullable=False)

    account_id = Column(String(150), nullable=False, unique=True)

    region = Column(String(100), nullable=True)

    is_active = Column(Boolean, default=True)

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )
