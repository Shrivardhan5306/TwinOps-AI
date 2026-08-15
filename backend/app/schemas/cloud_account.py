from pydantic import BaseModel, ConfigDict
from typing import Optional


class CloudAccountCreate(BaseModel):
    provider: str
    account_name: str
    account_id: str
    region: Optional[str] = None


class CloudAccountUpdate(BaseModel):
    provider: Optional[str] = None
    account_name: Optional[str] = None
    region: Optional[str] = None
    is_active: Optional[bool] = None


class CloudAccountResponse(BaseModel):
    id: int
    provider: str
    account_name: str
    account_id: str
    region: Optional[str] = None
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
