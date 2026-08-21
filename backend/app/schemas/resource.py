from datetime import datetime
from typing import Dict, Any, Optional
from pydantic import BaseModel, ConfigDict, Field


class NormalizedResource(BaseModel):
    resource_id: str
    provider: str
    cloud_account_id: int
    resource_type: str
    name: str
    region: Optional[str] = None
    status: Optional[str] = None
    tags: Dict[str, Any] = Field(default_factory=dict)
    resource_metadata: Dict[str, Any] = Field(default_factory=dict)
    is_mock: bool = False
    discovered_at: Optional[datetime] = None


class ResourceResponse(BaseModel):
    id: int
    resource_id: str
    cloud_account_id: int
    provider: str
    resource_type: str
    name: str
    region: Optional[str] = None
    status: Optional[str] = None
    tags: Dict[str, Any] = Field(default_factory=dict)
    resource_metadata: Dict[str, Any] = Field(default_factory=dict)
    is_mock: bool
    discovered_at: datetime
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DiscoverySummary(BaseModel):
    cloud_account_id: int
    provider: str
    resources_discovered: int
    resources_created: int
    resources_updated: int
    mock: bool
    message: str
