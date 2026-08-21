import time
from datetime import datetime, timezone
from typing import Optional, List
from sqlalchemy.orm import Session

from app.models.cloud_account import CloudAccount
from app.models.resource import Resource
from app.models.digital_twin import DigitalTwin, DigitalTwinRelationship
from app.schemas.sync import SyncSummaryResponse, SyncStatusHistoryResponse
from app.services.resource_service import ResourceService
from app.services.twin_service import DigitalTwinService
from app.knowledge_graph.queries import sync_cloud_account_node, sync_owns_relationship
from app.core.logging import logger


class CloudSyncService:
    @classmethod
    def sync_cloud_account(
        cls,
        db: Session,
        account_id: int,
        mock_override: Optional[bool] = None
    ) -> SyncSummaryResponse:
        """
        Orchestrates full cloud resource discovery, normalization, PostgreSQL ingestion,
        Digital Twin state updates, and Neo4j Knowledge Graph projection.
        """
        start_time = time.time()
        warnings: List[str] = []
        errors: List[str] = []

        cloud_account = db.query(CloudAccount).filter(CloudAccount.id == account_id).first()
        if not cloud_account:
            raise ValueError(f"Cloud account with ID {account_id} not found")

        # 1. Discover resources and ingest/upsert into PostgreSQL Resource table
        try:
            disc_summary = ResourceService.discover_resources_for_account(
                db=db,
                account_id=account_id,
                mock_override=mock_override
            )
        except Exception as e:
            err_msg = f"Resource discovery failed for account {account_id}: {str(e)}"
            logger.error(err_msg)
            errors.append(err_msg)
            duration_ms = round((time.time() - start_time) * 1000, 2)
            return SyncSummaryResponse(
                account_id=account_id,
                provider=cloud_account.provider,
                account_name=cloud_account.account_name,
                resources_discovered=0,
                resources_created=0,
                resources_updated=0,
                twins_created=0,
                twins_updated=0,
                relationships_created=0,
                neo4j_synced=False,
                is_mock=True,
                sync_timestamp=datetime.now(timezone.utc),
                duration_ms=duration_ms,
                warnings=warnings,
                errors=errors,
                status="failed"
            )

        # 2. Digital Twin & Knowledge Graph Sync
        twin_summary = None
        try:
            twin_summary = DigitalTwinService.sync_account_digital_twins(
                db=db,
                cloud_account_id=account_id
            )
        except Exception as e:
            err_msg = f"Digital Twin sync failed for account {account_id}: {str(e)}"
            logger.error(err_msg)
            errors.append(err_msg)

        # 3. Sync CloudAccount Node & OWNS relationship in Neo4j if driver available
        neo4j_synced = False
        try:
            acc_dict = {
                "id": cloud_account.id,
                "provider": cloud_account.provider,
                "account_name": cloud_account.account_name,
                "account_id": cloud_account.account_id
            }
            acc_node_ok = sync_cloud_account_node(acc_dict)
            if acc_node_ok:
                twins = db.query(DigitalTwin).filter(DigitalTwin.cloud_account_id == account_id).all()
                for tw in twins:
                    sync_owns_relationship(account_id, tw.id)
                neo4j_synced = twin_summary.neo4j_synced if twin_summary else True
            else:
                warnings.append("Neo4j analytical graph database unavailable; PostgreSQL state synced cleanly.")
        except Exception as e:
            warnings.append(f"Neo4j sync warning: {str(e)}")

        duration_ms = round((time.time() - start_time) * 1000, 2)

        # Determine overall status
        if errors:
            status = "failed"
        elif warnings or (twin_summary and not twin_summary.neo4j_synced):
            status = "partial_success"
        else:
            status = "success"

        logger.info(
            f"CloudSync completed for account {account_id} ({cloud_account.provider}): "
            f"status={status}, duration={duration_ms}ms, mock={disc_summary.mock}"
        )

        return SyncSummaryResponse(
            account_id=account_id,
            provider=cloud_account.provider,
            account_name=cloud_account.account_name,
            resources_discovered=disc_summary.resources_discovered,
            resources_created=disc_summary.resources_created,
            resources_updated=disc_summary.resources_updated,
            twins_created=twin_summary.twins_created if twin_summary else 0,
            twins_updated=twin_summary.twins_updated if twin_summary else 0,
            relationships_created=twin_summary.relationships_created if twin_summary else 0,
            neo4j_synced=neo4j_synced,
            is_mock=disc_summary.mock,
            sync_timestamp=datetime.now(timezone.utc),
            duration_ms=duration_ms,
            warnings=warnings,
            errors=errors,
            status=status
        )

    @classmethod
    def get_sync_status(cls, db: Session, account_id: int) -> SyncStatusHistoryResponse:
        cloud_account = db.query(CloudAccount).filter(CloudAccount.id == account_id).first()
        if not cloud_account:
            raise ValueError(f"Cloud account with ID {account_id} not found")

        resources_count = db.query(Resource).filter(Resource.cloud_account_id == account_id).count()
        twins = db.query(DigitalTwin).filter(DigitalTwin.cloud_account_id == account_id).all()
        twins_count = len(twins)
        rels_count = db.query(DigitalTwinRelationship).filter(DigitalTwinRelationship.cloud_account_id == account_id).count()

        last_synced = None
        is_mock = True
        if twins:
            latest_twin = max(twins, key=lambda t: t.last_synced_at or t.updated_at or t.created_at)
            last_synced = latest_twin.last_synced_at or latest_twin.updated_at
            is_mock = any(t.is_mock for t in twins)

        status = "synced" if twins_count > 0 else "not_synced"

        return SyncStatusHistoryResponse(
            account_id=account_id,
            provider=cloud_account.provider,
            account_name=cloud_account.account_name,
            last_synced_at=last_synced,
            total_resources=resources_count,
            total_digital_twins=twins_count,
            total_relationships=rels_count,
            is_mock=is_mock,
            status=status
        )
