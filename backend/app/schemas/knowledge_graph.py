from typing import List, Optional, Dict, Any
from pydantic import BaseModel, ConfigDict, Field


class GraphNode(BaseModel):
    id: str
    label: str = "DigitalTwin"
    twin_id: int
    resource_id: str
    resource_type: str
    name: str
    provider: str
    region: Optional[str] = None
    status: Optional[str] = None
    is_mock: bool = False

    model_config = ConfigDict(from_attributes=True)


class GraphEdge(BaseModel):
    source: str
    target: str
    relationship: str

    model_config = ConfigDict(from_attributes=True)


class GraphResponse(BaseModel):
    nodes: List[GraphNode]
    edges: List[GraphEdge]

    model_config = ConfigDict(from_attributes=True)


class DependencyItem(BaseModel):
    id: str
    twin_id: int
    name: str
    type: str
    provider: str
    relationship: str


class DependencyResponse(BaseModel):
    target_twin_id: int
    target_name: str
    target_type: str
    dependencies: List[DependencyItem]
    depth: int


class DependentResponse(BaseModel):
    target_twin_id: int
    target_name: str
    target_type: str
    dependents: List[DependencyItem]
    depth: int


class ImpactAnalysisResponse(BaseModel):
    target_twin_id: int
    target_name: str
    target_type: str
    direct_dependencies: List[DependencyItem]
    direct_dependents: List[DependencyItem]
    connected_resources: List[DependencyItem]
    total_affected_count: int


class GraphSyncSummary(BaseModel):
    cloud_account_id: int
    nodes_synced: int
    relationships_synced: int
    neo4j_active: bool
    message: str
