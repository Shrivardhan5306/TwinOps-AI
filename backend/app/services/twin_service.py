from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session

from app.models.cloud_account import CloudAccount
from app.models.resource import Resource
from app.models.digital_twin import DigitalTwin, DigitalTwinRelationship
from app.schemas.digital_twin import (
    TwinSyncSummary,
    TopologyResponse,
    TopologyNode,
    TopologyEdge
)
from app.knowledge_graph.queries import sync_twin_node, sync_twin_relationship
from app.core.logging import logger


class DigitalTwinService:
    @classmethod
    def sync_account_digital_twins(
        cls,
        db: Session,
        cloud_account_id: int
    ) -> TwinSyncSummary:
        cloud_account = db.query(CloudAccount).filter(CloudAccount.id == cloud_account_id).first()
        if not cloud_account:
            raise ValueError(f"Cloud account with ID {cloud_account_id} not found")

        resources = db.query(Resource).filter(Resource.cloud_account_id == cloud_account_id).all()
        processed_count = len(resources)
        twins_created = 0
        twins_updated = 0

        now = datetime.now(timezone.utc)

        for res in resources:
            existing_twin = (
                db.query(DigitalTwin)
                .filter(
                    DigitalTwin.cloud_account_id == cloud_account_id,
                    DigitalTwin.resource_id == res.resource_id
                )
                .first()
            )

            config_data = {
                "tags": res.tags or {},
                "metadata": res.resource_metadata or {}
            }

            if existing_twin:
                existing_twin.name = res.name
                existing_twin.provider = res.provider
                existing_twin.resource_type = res.resource_type
                existing_twin.region = res.region
                existing_twin.status = res.status
                existing_twin.configuration = config_data
                existing_twin.twin_metadata = res.resource_metadata or {}
                existing_twin.is_mock = res.is_mock
                existing_twin.resource_db_id = res.id
                existing_twin.last_synced_at = now
                existing_twin.updated_at = now
                twins_updated += 1
            else:
                new_twin = DigitalTwin(
                    resource_id=res.resource_id,
                    cloud_account_id=cloud_account_id,
                    resource_db_id=res.id,
                    provider=res.provider,
                    resource_type=res.resource_type,
                    name=res.name,
                    region=res.region,
                    status=res.status,
                    configuration=config_data,
                    twin_metadata=res.resource_metadata or {},
                    is_mock=res.is_mock,
                    created_at=now,
                    updated_at=now,
                    last_synced_at=now
                )
                db.add(new_twin)
                twins_created += 1

        db.commit()

        # Build relationships
        rel_created = cls.build_relationships(db, cloud_account_id)

        # Graph synchronization
        neo4j_ok = cls.sync_to_neo4j(db, cloud_account_id)

        logger.info(
            f"Digital Twin sync completed for account {cloud_account_id}: "
            f"{processed_count} processed, {twins_created} created, {twins_updated} updated, "
            f"{rel_created} relationships created, neo4j={neo4j_ok}"
        )

        return TwinSyncSummary(
            cloud_account_id=cloud_account_id,
            resources_processed=processed_count,
            twins_created=twins_created,
            twins_updated=twins_updated,
            relationships_created=rel_created,
            neo4j_synced=neo4j_ok,
            message="Digital Twin synchronization completed successfully"
        )

    @classmethod
    def build_relationships(cls, db: Session, cloud_account_id: int) -> int:
        twins = db.query(DigitalTwin).filter(DigitalTwin.cloud_account_id == cloud_account_id).all()
        by_res_id = {t.resource_id: t for t in twins}

        relationships_created = 0

        for twin in twins:
            meta = twin.twin_metadata or {}
            config = twin.configuration or {}

            targets_to_check: List[tuple[str, str]] = []  # (target_resource_id, relationship_type)

            # AWS EC2 Instance -> VPC / Subnet
            if twin.resource_type == "ec2_instance":
                if "vpc_id" in meta and meta["vpc_id"]:
                    targets_to_check.append((meta["vpc_id"], "runs_in"))
                if "subnet_id" in meta and meta["subnet_id"]:
                    targets_to_check.append((meta["subnet_id"], "runs_in"))

            # AWS Subnet -> VPC
            elif twin.resource_type == "subnet":
                if "vpc_id" in meta and meta["vpc_id"]:
                    targets_to_check.append((meta["vpc_id"], "belongs_to"))
                if "vnet_id" in meta and meta["vnet_id"]:
                    targets_to_check.append((meta["vnet_id"], "belongs_to"))

            # AWS Security Group -> VPC
            elif twin.resource_type == "security_group":
                if "vpc_id" in meta and meta["vpc_id"]:
                    targets_to_check.append((meta["vpc_id"], "belongs_to"))

            # Azure Virtual Machine -> Subnet / VNet
            elif twin.resource_type == "virtual_machine":
                if "vnet_id" in meta and meta["vnet_id"]:
                    targets_to_check.append((meta["vnet_id"], "runs_in"))
                if "subnet_id" in meta and meta["subnet_id"]:
                    targets_to_check.append((meta["subnet_id"], "runs_in"))

            for target_res_id, rel_type in targets_to_check:
                target_twin = by_res_id.get(target_res_id)
                if target_twin:
                    existing_rel = (
                        db.query(DigitalTwinRelationship)
                        .filter(
                            DigitalTwinRelationship.source_twin_id == twin.id,
                            DigitalTwinRelationship.target_twin_id == target_twin.id,
                            DigitalTwinRelationship.relationship_type == rel_type
                        )
                        .first()
                    )

                    if not existing_rel:
                        new_rel = DigitalTwinRelationship(
                            cloud_account_id=cloud_account_id,
                            source_twin_id=twin.id,
                            target_twin_id=target_twin.id,
                            relationship_type=rel_type,
                            rel_metadata={"source_type": twin.resource_type, "target_type": target_twin.resource_type}
                        )
                        db.add(new_rel)
                        relationships_created += 1

        db.commit()
        return relationships_created

    @classmethod
    def sync_to_neo4j(cls, db: Session, cloud_account_id: int) -> bool:
        twins = db.query(DigitalTwin).filter(DigitalTwin.cloud_account_id == cloud_account_id).all()
        rels = db.query(DigitalTwinRelationship).filter(DigitalTwinRelationship.cloud_account_id == cloud_account_id).all()

        nodes_synced = 0
        rels_synced = 0

        for t in twins:
            t_dict = {
                "id": t.id,
                "resource_id": t.resource_id,
                "cloud_account_id": t.cloud_account_id,
                "provider": t.provider,
                "resource_type": t.resource_type,
                "name": t.name,
                "region": t.region,
                "status": t.status,
                "is_mock": t.is_mock,
                "updated_at": t.updated_at
            }
            if sync_twin_node(t_dict):
                nodes_synced += 1

        for r in rels:
            r_dict = {
                "id": r.id,
                "source_twin_id": r.source_twin_id,
                "target_twin_id": r.target_twin_id,
                "relationship_type": r.relationship_type
            }
            if sync_twin_relationship(r_dict):
                rels_synced += 1

        return nodes_synced > 0 or len(twins) == 0

    @staticmethod
    def get_digital_twins(
        db: Session,
        cloud_account_id: Optional[int] = None,
        provider: Optional[str] = None,
        resource_type: Optional[str] = None,
        is_mock: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[DigitalTwin]:
        query = db.query(DigitalTwin)
        if cloud_account_id is not None:
            query = query.filter(DigitalTwin.cloud_account_id == cloud_account_id)
        if provider is not None:
            query = query.filter(DigitalTwin.provider == provider.lower())
        if resource_type is not None:
            query = query.filter(DigitalTwin.resource_type == resource_type)
        if is_mock is not None:
            query = query.filter(DigitalTwin.is_mock == is_mock)

        return query.offset(skip).limit(limit).all()

    @staticmethod
    def get_twin_by_id(db: Session, twin_id: int) -> Optional[DigitalTwin]:
        return db.query(DigitalTwin).filter(DigitalTwin.id == twin_id).first()

    @staticmethod
    def delete_twin(db: Session, twin_id: int) -> bool:
        twin = db.query(DigitalTwin).filter(DigitalTwin.id == twin_id).first()
        if not twin:
            return False
        db.delete(twin)
        db.commit()
        return True

    @classmethod
    def get_topology(
        cls,
        db: Session,
        cloud_account_id: Optional[int] = None,
        twin_id: Optional[int] = None
    ) -> TopologyResponse:
        nodes: List[TopologyNode] = []
        edges: List[TopologyEdge] = []

        if twin_id is not None:
            target_twin = db.query(DigitalTwin).filter(DigitalTwin.id == twin_id).first()
            if not target_twin:
                raise ValueError(f"Digital Twin with ID {twin_id} not found")

            # Collect target twin + connected twins via relationships
            rels = db.query(DigitalTwinRelationship).filter(
                (DigitalTwinRelationship.source_twin_id == twin_id) |
                (DigitalTwinRelationship.target_twin_id == twin_id)
            ).all()

            related_twin_ids = {twin_id}
            for r in rels:
                related_twin_ids.add(r.source_twin_id)
                related_twin_ids.add(r.target_twin_id)

            twins = db.query(DigitalTwin).filter(DigitalTwin.id.in_(related_twin_ids)).all()
        elif cloud_account_id is not None:
            twins = db.query(DigitalTwin).filter(DigitalTwin.cloud_account_id == cloud_account_id).all()
            rels = db.query(DigitalTwinRelationship).filter(DigitalTwinRelationship.cloud_account_id == cloud_account_id).all()
        else:
            twins = db.query(DigitalTwin).all()
            rels = db.query(DigitalTwinRelationship).all()

        for t in twins:
            nodes.append(TopologyNode(
                id=f"twin-{t.id}",
                twin_id=t.id,
                type=t.resource_type,
                name=t.name,
                provider=t.provider,
                region=t.region,
                status=t.status
            ))

        for r in rels:
            edges.append(TopologyEdge(
                source=f"twin-{r.source_twin_id}",
                target=f"twin-{r.target_twin_id}",
                relationship=r.relationship_type
            ))

        return TopologyResponse(nodes=nodes, edges=edges)
