from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict


class SyncSummaryResponse(BaseModel):
    account_id: int
    provider: str
    account_name: str
    resources_discovered: int
    resources_created: int
    resources_updated: int
    twins_created: int
    twins_updated: int
    relationships_created: int
    neo4j_synced: bool
    is_mock: bool
    sync_timestamp: datetime
    duration_ms: float
    warnings: List[str] = []
    errors: List[str] = []
    status: str  # "success", "partial_success", "failed"

    model_config = ConfigDict(from_attributes=True)


class SyncStatusHistoryResponse(BaseModel):
    account_id: int
    provider: str
    account_name: str
    last_synced_at: Optional[datetime] = None
    total_resources: int
    total_digital_twins: int
    total_relationships: int
    is_mock: bool
    status: str

    model_config = ConfigDict(from_attributes=True)
