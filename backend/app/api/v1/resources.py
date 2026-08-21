from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.resource import ResourceResponse, DiscoverySummary
from app.services.resource_service import ResourceService


router = APIRouter(
    prefix="/resources",
    tags=["Cloud Resources"]
)


@router.get(
    "/",
    response_model=List[ResourceResponse]
)
def list_resources(
    cloud_account_id: Optional[int] = Query(None, description="Filter by cloud account ID"),
    provider: Optional[str] = Query(None, description="Filter by provider (aws, azure)"),
    resource_type: Optional[str] = Query(None, description="Filter by resource type"),
    is_mock: Optional[bool] = Query(None, description="Filter by mock status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    """
    List discovered cloud resources with optional filters.
    """
    return ResourceService.get_resources(
        db=db,
        cloud_account_id=cloud_account_id,
        provider=provider,
        resource_type=resource_type,
        is_mock=is_mock,
        skip=skip,
        limit=limit
    )


@router.post(
    "/discover/{cloud_account_id}",
    response_model=DiscoverySummary,
    status_code=status.HTTP_200_OK
)
def discover_resources(
    cloud_account_id: int,
    mock: Optional[bool] = Query(None, description="Force mock mode for discovery"),
    db: Session = Depends(get_db)
):
    """
    Trigger cloud resource discovery for a specific cloud account.
    """
    try:
        summary = ResourceService.discover_resources_for_account(
            db=db,
            account_id=cloud_account_id,
            mock_override=mock
        )
        return summary
    except ValueError as e:
        error_msg = str(e)
        if "not found" in error_msg:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=error_msg)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error_msg)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Resource discovery failed: {str(e)}"
        )


@router.get(
    "/account/{cloud_account_id}",
    response_model=List[ResourceResponse]
)
def list_account_resources(
    cloud_account_id: int,
    db: Session = Depends(get_db)
):
    """
    Get all discovered resources for a given cloud account ID.
    """
    resources = ResourceService.get_resources(db=db, cloud_account_id=cloud_account_id)
    return resources


@router.get(
    "/{resource_id}",
    response_model=ResourceResponse
)
def get_resource(
    resource_id: str,
    db: Session = Depends(get_db)
):
    """
    Get resource details by database ID (integer) or cloud resource ID (string).
    """
    resource = None
    if resource_id.isdigit():
        resource = ResourceService.get_resource_by_id(db, int(resource_id))

    if not resource:
        resource = ResourceService.get_resource_by_cloud_id(db, resource_id)

    if not resource:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resource with ID or string '{resource_id}' not found"
        )

    return resource


@router.delete(
    "/{id}",
    status_code=status.HTTP_200_OK
)
def delete_resource(
    id: int,
    db: Session = Depends(get_db)
):
    """
    Delete a resource by database ID.
    """
    deleted = ResourceService.delete_resource(db, id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resource with database ID {id} not found"
        )
    return {"message": "Resource deleted successfully"}
