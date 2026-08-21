from typing import List, Optional, Dict, Any, Set
from sqlalchemy.orm import Session

from app.models.cloud_account import CloudAccount
from app.models.resource import Resource
from app.models.digital_twin import DigitalTwin, DigitalTwinRelationship
from app.schemas.knowledge_graph import (
    GraphNode,
    GraphEdge,
    GraphResponse,
    DependencyItem,
    DependencyResponse,
    DependentResponse,
    ImpactAnalysisResponse,
    GraphSyncSummary
)
from app.knowledge_graph.connection import driver
from app.knowledge_graph.queries import (
    init_neo4j_constraints,
    sync_cloud_account_node,
    sync_resource_node,
    sync_owns_relationship,
    sync_represents_relationship,
    sync_twin_node,
    sync_twin_relationship,
    query_account_graph
)
from app.core.logging import logger


class KnowledgeGraphService:
    @classmethod
    def sync_account_graph(
        cls,
        db: Session,
        account_id: int
    ) -> GraphSyncSummary:
        cloud_account = db.query(CloudAccount).filter(CloudAccount.id == account_id).first()
        if not cloud_account:
            raise ValueError(f"Cloud account with ID {account_id} not found")

        neo4j_active = bool(driver)
        if neo4j_active:
            init_neo4j_constraints()
            sync_cloud_account_node({
                "id": cloud_account.id,
                "provider": cloud_account.provider,
                "account_name": cloud_account.account_name,
                "account_id": cloud_account.account_id
            })

        twins = db.query(DigitalTwin).filter(DigitalTwin.cloud_account_id == account_id).all()
        resources = db.query(Resource).filter(Resource.cloud_account_id == account_id).all()
        rels = db.query(DigitalTwinRelationship).filter(DigitalTwinRelationship.cloud_account_id == account_id).all()

        nodes_synced = 0
        relationships_synced = 0

        if neo4j_active:
            for r in resources:
                sync_resource_node({
                    "id": r.id,
                    "resource_id": r.resource_id,
                    "provider": r.provider,
                    "resource_type": r.resource_type,
                    "name": r.name,
                    "region": r.region
                })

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
                sync_owns_relationship(account_id, t.id)
                relationships_synced += 1

                if t.resource_db_id:
                    sync_represents_relationship(t.id, t.resource_db_id)

            for rel in rels:
                rel_dict = {
                    "id": rel.id,
                    "source_twin_id": rel.source_twin_id,
                    "target_twin_id": rel.target_twin_id,
                    "relationship_type": rel.relationship_type
                }
                if sync_twin_relationship(rel_dict):
                    relationships_synced += 1

        logger.info(
            f"Knowledge Graph sync completed for account {account_id}: "
            f"neo4j_active={neo4j_active}, nodes_synced={nodes_synced}, rels_synced={relationships_synced}"
        )

        return GraphSyncSummary(
            cloud_account_id=account_id,
            nodes_synced=nodes_synced,
            relationships_synced=relationships_synced,
            neo4j_active=neo4j_active,
            message="Knowledge Graph synchronization completed successfully"
        )

    @classmethod
    def get_account_graph(
        cls,
        db: Session,
        account_id: int,
        provider: Optional[str] = None,
        region: Optional[str] = None,
        resource_type: Optional[str] = None,
        status: Optional[str] = None
    ) -> GraphResponse:
        cloud_account = db.query(CloudAccount).filter(CloudAccount.id == account_id).first()
        if not cloud_account:
            raise ValueError(f"Cloud account with ID {account_id} not found")

        # Try Neo4j graph query first
        neo4j_result = query_account_graph(
            account_id=account_id,
            provider=provider,
            region=region,
            resource_type=resource_type,
            status=status
        )

        if neo4j_result is not None and len(neo4j_result["nodes"]) > 0:
            nodes = [GraphNode(**n) for n in neo4j_result["nodes"]]
            edges = [GraphEdge(**e) for e in neo4j_result["edges"]]
            return GraphResponse(nodes=nodes, edges=edges)

        # Fallback to PostgreSQL source of truth
        return cls._build_graph_from_db(
            db=db,
            cloud_account_id=account_id,
            provider=provider,
            region=region,
            resource_type=resource_type,
            status=status
        )

    @classmethod
    def get_twin_graph(
        cls,
        db: Session,
        twin_id: int
    ) -> GraphResponse:
        twin = db.query(DigitalTwin).filter(DigitalTwin.id == twin_id).first()
        if not twin:
            raise ValueError(f"Digital Twin with ID {twin_id} not found")

        rels = db.query(DigitalTwinRelationship).filter(
            (DigitalTwinRelationship.source_twin_id == twin_id) |
            (DigitalTwinRelationship.target_twin_id == twin_id)
        ).all()

        connected_twin_ids = {twin_id}
        for r in rels:
            connected_twin_ids.add(r.source_twin_id)
            connected_twin_ids.add(r.target_twin_id)

        twins = db.query(DigitalTwin).filter(DigitalTwin.id.in_(connected_twin_ids)).all()

        nodes = [cls._twin_to_node(t) for t in twins]
        edges = [
            GraphEdge(
                source=f"twin-{r.source_twin_id}",
                target=f"twin-{r.target_twin_id}",
                relationship=r.relationship_type.upper()
            )
            for r in rels
        ]

        return GraphResponse(nodes=nodes, edges=edges)

    @classmethod
    def get_resource_dependencies(
        cls,
        db: Session,
        twin_id: int,
        max_depth: int = 3
    ) -> DependencyResponse:
        target_twin = db.query(DigitalTwin).filter(DigitalTwin.id == twin_id).first()
        if not target_twin:
            raise ValueError(f"Digital Twin with ID {twin_id} not found")

        dependencies: List[DependencyItem] = []
        visited: Set[int] = set()

        cls._traverse_outgoing_dependencies(db, twin_id, current_depth=1, max_depth=max_depth, visited=visited, results=dependencies)

        return DependencyResponse(
            target_twin_id=target_twin.id,
            target_name=target_twin.name,
            target_type=target_twin.resource_type,
            dependencies=dependencies,
            depth=max_depth
        )

    @classmethod
    def get_resource_dependents(
        cls,
        db: Session,
        twin_id: int,
        max_depth: int = 3
    ) -> DependentResponse:
        target_twin = db.query(DigitalTwin).filter(DigitalTwin.id == twin_id).first()
        if not target_twin:
            raise ValueError(f"Digital Twin with ID {twin_id} not found")

        dependents: List[DependencyItem] = []
        visited: Set[int] = set()

        cls._traverse_incoming_dependents(db, twin_id, current_depth=1, max_depth=max_depth, visited=visited, results=dependents)

        return DependentResponse(
            target_twin_id=target_twin.id,
            target_name=target_twin.name,
            target_type=target_twin.resource_type,
            dependents=dependents,
            depth=max_depth
        )

    @classmethod
    def get_resource_impact(
        cls,
        db: Session,
        twin_id: int
    ) -> ImpactAnalysisResponse:
        target_twin = db.query(DigitalTwin).filter(DigitalTwin.id == twin_id).first()
        if not target_twin:
            raise ValueError(f"Digital Twin with ID {twin_id} not found")

        deps_resp = cls.get_resource_dependencies(db, twin_id, max_depth=1)
        dependents_resp = cls.get_resource_dependents(db, twin_id, max_depth=1)

        direct_deps = deps_resp.dependencies
        direct_dependents = dependents_resp.dependents

        all_connected_map: Dict[int, DependencyItem] = {}
        for d in direct_deps + direct_dependents:
            all_connected_map[d.twin_id] = d

        return ImpactAnalysisResponse(
            target_twin_id=target_twin.id,
            target_name=target_twin.name,
            target_type=target_twin.resource_type,
            direct_dependencies=direct_deps,
            direct_dependents=direct_dependents,
            connected_resources=list(all_connected_map.values()),
            total_affected_count=len(all_connected_map)
        )

    @classmethod
    def get_graph_by_provider(cls, db: Session, provider: str) -> GraphResponse:
        twins = db.query(DigitalTwin).filter(DigitalTwin.provider == provider.lower()).all()
        twin_ids = {t.id for t in twins}

        all_rels = db.query(DigitalTwinRelationship).all()
        rels = [r for r in all_rels if r.source_twin_id in twin_ids and r.target_twin_id in twin_ids]

        nodes = [cls._twin_to_node(t) for t in twins]
        edges = [
            GraphEdge(
                source=f"twin-{r.source_twin_id}",
                target=f"twin-{r.target_twin_id}",
                relationship=r.relationship_type.upper()
            )
            for r in rels
        ]

        return GraphResponse(nodes=nodes, edges=edges)

    @classmethod
    def get_graph_by_region(cls, db: Session, region: str) -> GraphResponse:
        twins = db.query(DigitalTwin).filter(DigitalTwin.region == region).all()
        twin_ids = {t.id for t in twins}

        all_rels = db.query(DigitalTwinRelationship).all()
        rels = [r for r in all_rels if r.source_twin_id in twin_ids and r.target_twin_id in twin_ids]

        nodes = [cls._twin_to_node(t) for t in twins]
        edges = [
            GraphEdge(
                source=f"twin-{r.source_twin_id}",
                target=f"twin-{r.target_twin_id}",
                relationship=r.relationship_type.upper()
            )
            for r in rels
        ]

        return GraphResponse(nodes=nodes, edges=edges)

    @classmethod
    def get_graph_by_resource_type(cls, db: Session, resource_type: str) -> GraphResponse:
        twins = db.query(DigitalTwin).filter(DigitalTwin.resource_type == resource_type).all()
        twin_ids = {t.id for t in twins}

        all_rels = db.query(DigitalTwinRelationship).all()
        rels = [r for r in all_rels if r.source_twin_id in twin_ids and r.target_twin_id in twin_ids]

        nodes = [cls._twin_to_node(t) for t in twins]
        edges = [
            GraphEdge(
                source=f"twin-{r.source_twin_id}",
                target=f"twin-{r.target_twin_id}",
                relationship=r.relationship_type.upper()
            )
            for r in rels
        ]

        return GraphResponse(nodes=nodes, edges=edges)

    @classmethod
    def _build_graph_from_db(
        cls,
        db: Session,
        cloud_account_id: Optional[int] = None,
        provider: Optional[str] = None,
        region: Optional[str] = None,
        resource_type: Optional[str] = None,
        status: Optional[str] = None
    ) -> GraphResponse:
        query = db.query(DigitalTwin)
        if cloud_account_id is not None:
            query = query.filter(DigitalTwin.cloud_account_id == cloud_account_id)
        if provider is not None:
            query = query.filter(DigitalTwin.provider == provider.lower())
        if region is not None:
            query = query.filter(DigitalTwin.region == region)
        if resource_type is not None:
            query = query.filter(DigitalTwin.resource_type == resource_type)
        if status is not None:
            query = query.filter(DigitalTwin.status == status)

        twins = query.all()
        twin_ids = {t.id for t in twins}

        rel_query = db.query(DigitalTwinRelationship)
        if cloud_account_id is not None:
            rel_query = rel_query.filter(DigitalTwinRelationship.cloud_account_id == cloud_account_id)

        all_rels = rel_query.all()
        rels = [r for r in all_rels if r.source_twin_id in twin_ids and r.target_twin_id in twin_ids]

        nodes = [cls._twin_to_node(t) for t in twins]
        edges = [
            GraphEdge(
                source=f"twin-{r.source_twin_id}",
                target=f"twin-{r.target_twin_id}",
                relationship=r.relationship_type.upper()
            )
            for r in rels
        ]

        return GraphResponse(nodes=nodes, edges=edges)

    @classmethod
    def _traverse_outgoing_dependencies(
        cls,
        db: Session,
        current_twin_id: int,
        current_depth: int,
        max_depth: int,
        visited: Set[int],
        results: List[DependencyItem]
    ):
        if current_depth > max_depth or current_twin_id in visited:
            return

        visited.add(current_twin_id)
        outgoing_rels = db.query(DigitalTwinRelationship).filter(DigitalTwinRelationship.source_twin_id == current_twin_id).all()

        for r in outgoing_rels:
            target_twin = db.query(DigitalTwin).filter(DigitalTwin.id == r.target_twin_id).first()
            if target_twin:
                results.append(DependencyItem(
                    id=f"twin-{target_twin.id}",
                    twin_id=target_twin.id,
                    name=target_twin.name,
                    type=target_twin.resource_type,
                    provider=target_twin.provider,
                    relationship=r.relationship_type.upper()
                ))
                cls._traverse_outgoing_dependencies(
                    db,
                    current_twin_id=target_twin.id,
                    current_depth=current_depth + 1,
                    max_depth=max_depth,
                    visited=visited,
                    results=results
                )

    @classmethod
    def _traverse_incoming_dependents(
        cls,
        db: Session,
        current_twin_id: int,
        current_depth: int,
        max_depth: int,
        visited: Set[int],
        results: List[DependencyItem]
    ):
        if current_depth > max_depth or current_twin_id in visited:
            return

        visited.add(current_twin_id)
        incoming_rels = db.query(DigitalTwinRelationship).filter(DigitalTwinRelationship.target_twin_id == current_twin_id).all()

        for r in incoming_rels:
            source_twin = db.query(DigitalTwin).filter(DigitalTwin.id == r.source_twin_id).first()
            if source_twin:
                results.append(DependencyItem(
                    id=f"twin-{source_twin.id}",
                    twin_id=source_twin.id,
                    name=source_twin.name,
                    type=source_twin.resource_type,
                    provider=source_twin.provider,
                    relationship=r.relationship_type.upper()
                ))
                cls._traverse_incoming_dependents(
                    db,
                    current_twin_id=source_twin.id,
                    current_depth=current_depth + 1,
                    max_depth=max_depth,
                    visited=visited,
                    results=results
                )

    @staticmethod
    def _twin_to_node(twin: DigitalTwin) -> GraphNode:
        return GraphNode(
            id=f"twin-{twin.id}",
            label="DigitalTwin",
            twin_id=twin.id,
            resource_id=twin.resource_id,
            resource_type=twin.resource_type,
            name=twin.name,
            provider=twin.provider,
            region=twin.region,
            status=twin.status,
            is_mock=twin.is_mock
        )
