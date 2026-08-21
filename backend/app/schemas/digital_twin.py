from datetime import datetime
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class DigitalTwinBase(BaseModel):
    resource_id: str
    cloud_account_id: int
    provider: str
    resource_type: str
    name: str
    region: Optional[str] = None
    status: Optional[str] = None
    configuration: Dict[str, Any] = Field(default_factory=dict)
    twin_metadata: Dict[str, Any] = Field(default_factory=dict)
    is_mock: bool = False


class DigitalTwinCreate(DigitalTwinBase):
    resource_db_id: Optional[int] = None


class DigitalTwinUpdate(BaseModel):
    name: Optional[str] = None
    region: Optional[str] = None
    status: Optional[str] = None
    configuration: Optional[Dict[str, Any]] = None
    twin_metadata: Optional[Dict[str, Any]] = None
    is_mock: Optional[bool] = None


class RelationshipResponse(BaseModel):
    id: int
    cloud_account_id: int
    source_twin_id: int
    target_twin_id: int
    relationship_type: str
    rel_metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DigitalTwinResponse(BaseModel):
    id: int
    resource_id: str
    cloud_account_id: int
    resource_db_id: Optional[int] = None
    provider: str
    resource_type: str
    name: str
    region: Optional[str] = None
    status: Optional[str] = None
    configuration: Dict[str, Any] = Field(default_factory=dict)
    twin_metadata: Dict[str, Any] = Field(default_factory=dict)
    is_mock: bool
    created_at: datetime
    updated_at: datetime
    last_synced_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TopologyNode(BaseModel):
    id: str
    twin_id: int
    type: str
    name: str
    provider: str
    region: Optional[str] = None
    status: Optional[str] = None


class TopologyEdge(BaseModel):
    source: str
    target: str
    relationship: str


class TopologyResponse(BaseModel):
    nodes: List[TopologyNode]
    edges: List[TopologyEdge]


class TwinSyncSummary(BaseModel):
    cloud_account_id: int
    resources_processed: int
    twins_created: int
    twins_updated: int
    relationships_created: int
    neo4j_synced: bool
    message: str
