from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.knowledge_graph import (
    GraphResponse,
    GraphSyncSummary,
    DependencyResponse,
    DependentResponse,
    ImpactAnalysisResponse
)
from app.services.knowledge_graph_service import KnowledgeGraphService


router = APIRouter(
    prefix="/knowledge-graph",
    tags=["Knowledge Graph"]
)


@router.post(
    "/sync/{account_id}",
    response_model=GraphSyncSummary,
    status_code=status.HTTP_200_OK
)
def sync_knowledge_graph(
    account_id: int,
    db: Session = Depends(get_db)
):
    """
    Synchronize PostgreSQL Digital Twin state into Neo4j Knowledge Graph.
    """
    try:
        return KnowledgeGraphService.sync_account_graph(db, account_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Knowledge Graph synchronization failed: {str(e)}"
        )


@router.get(
    "/account/{account_id}",
    response_model=GraphResponse
)
def get_account_graph(
    account_id: int,
    provider: Optional[str] = Query(None, description="Filter by provider (aws, azure)"),
    region: Optional[str] = Query(None, description="Filter by cloud region"),
    resource_type: Optional[str] = Query(None, description="Filter by resource type"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status"),
    db: Session = Depends(get_db)
):
    """
    Retrieve Knowledge Graph topology for a cloud account with optional filtering.
    """
    try:
        return KnowledgeGraphService.get_account_graph(
            db=db,
            account_id=account_id,
            provider=provider,
            region=region,
            resource_type=resource_type,
            status=status_filter
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get(
    "/twin/{twin_id}",
    response_model=GraphResponse
)
def get_twin_graph(
    twin_id: int,
    db: Session = Depends(get_db)
):
    """
    Retrieve Knowledge Graph focused on a specific Digital Twin and its connected neighbors.
    """
    try:
        return KnowledgeGraphService.get_twin_graph(db=db, twin_id=twin_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get(
    "/twin/{twin_id}/dependencies",
    response_model=DependencyResponse
)
def get_twin_dependencies(
    twin_id: int,
    max_depth: int = Query(3, ge=1, le=10, description="Bounded graph traversal depth"),
    db: Session = Depends(get_db)
):
    """
    Retrieve outgoing resource dependencies for a Digital Twin up to max_depth.
    """
    try:
        return KnowledgeGraphService.get_resource_dependencies(db=db, twin_id=twin_id, max_depth=max_depth)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get(
    "/twin/{twin_id}/dependents",
    response_model=DependentResponse
)
def get_twin_dependents(
    twin_id: int,
    max_depth: int = Query(3, ge=1, le=10, description="Bounded graph traversal depth"),
    db: Session = Depends(get_db)
):
    """
    Retrieve incoming resource dependents relying on a Digital Twin up to max_depth.
    """
    try:
        return KnowledgeGraphService.get_resource_dependents(db=db, twin_id=twin_id, max_depth=max_depth)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get(
    "/twin/{twin_id}/impact",
    response_model=ImpactAnalysisResponse
)
def get_twin_impact(
    twin_id: int,
    db: Session = Depends(get_db)
):
    """
    Perform graph impact analysis for a Digital Twin to identify directly affected resources.
    """
    try:
        return KnowledgeGraphService.get_resource_impact(db=db, twin_id=twin_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get(
    "/provider/{provider}",
    response_model=GraphResponse
)
def get_graph_by_provider(
    provider: str,
    db: Session = Depends(get_db)
):
    """
    Retrieve Knowledge Graph nodes and edges filtered by cloud provider.
    """
    return KnowledgeGraphService.get_graph_by_provider(db=db, provider=provider)


@router.get(
    "/region/{region}",
    response_model=GraphResponse
)
def get_graph_by_region(
    region: str,
    db: Session = Depends(get_db)
):
    """
    Retrieve Knowledge Graph nodes and edges filtered by region.
    """
    return KnowledgeGraphService.get_graph_by_region(db=db, region=region)


@router.get(
    "/resource-type/{resource_type}",
    response_model=GraphResponse
)
def get_graph_by_resource_type(
    resource_type: str,
    db: Session = Depends(get_db)
):
    """
    Retrieve Knowledge Graph nodes and edges filtered by resource type.
    """
    return KnowledgeGraphService.get_graph_by_resource_type(db=db, resource_type=resource_type)
