from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.digital_twin import DigitalTwinResponse, TwinSyncSummary, TopologyResponse
from app.services.twin_service import DigitalTwinService


router = APIRouter(
    prefix="/digital-twins",
    tags=["Digital Twin"]
)


@router.post(
    "/sync/{cloud_account_id}",
    response_model=TwinSyncSummary,
    status_code=status.HTTP_200_OK
)
def sync_digital_twins(
    cloud_account_id: int,
    db: Session = Depends(get_db)
):
    """
    Synchronize discovered cloud resources into structured Digital Twins and infer relationships.
    """
    try:
        summary = DigitalTwinService.sync_account_digital_twins(db, cloud_account_id)
        return summary
    except ValueError as e:
        error_msg = str(e)
        if "not found" in error_msg:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=error_msg)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error_msg)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Digital Twin synchronization failed: {str(e)}"
        )


@router.get(
    "/",
    response_model=List[DigitalTwinResponse]
)
def list_digital_twins(
    cloud_account_id: Optional[int] = Query(None, description="Filter by cloud account ID"),
    provider: Optional[str] = Query(None, description="Filter by provider (aws, azure)"),
    resource_type: Optional[str] = Query(None, description="Filter by resource type"),
    is_mock: Optional[bool] = Query(None, description="Filter by mock status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    """
    List Digital Twins with optional filters.
    """
    return DigitalTwinService.get_digital_twins(
        db=db,
        cloud_account_id=cloud_account_id,
        provider=provider,
        resource_type=resource_type,
        is_mock=is_mock,
        skip=skip,
        limit=limit
    )


@router.get(
    "/account/{cloud_account_id}",
    response_model=List[DigitalTwinResponse]
)
def list_account_digital_twins(
    cloud_account_id: int,
    db: Session = Depends(get_db)
):
    """
    Get all Digital Twins for a given cloud account ID.
    """
    return DigitalTwinService.get_digital_twins(db=db, cloud_account_id=cloud_account_id)


@router.get(
    "/topology/{cloud_account_id}",
    response_model=TopologyResponse
)
def get_account_topology(
    cloud_account_id: int,
    db: Session = Depends(get_db)
):
    """
    Get graph topology (nodes & edges) for all Digital Twins in a cloud account.
    """
    return DigitalTwinService.get_topology(db=db, cloud_account_id=cloud_account_id)


@router.get(
    "/{twin_id}/topology",
    response_model=TopologyResponse
)
def get_twin_focused_topology(
    twin_id: int,
    db: Session = Depends(get_db)
):
    """
    Get graph topology focused on a specific Digital Twin and its connected neighbors.
    """
    try:
        return DigitalTwinService.get_topology(db=db, twin_id=twin_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get(
    "/{twin_id}",
    response_model=DigitalTwinResponse
)
def get_digital_twin(
    twin_id: int,
    db: Session = Depends(get_db)
):
    """
    Get Digital Twin details by ID.
    """
    twin = DigitalTwinService.get_twin_by_id(db, twin_id)
    if not twin:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Digital Twin with ID {twin_id} not found"
        )
    return twin


@router.delete(
    "/{twin_id}",
    status_code=status.HTTP_200_OK
)
def delete_digital_twin(
    twin_id: int,
    db: Session = Depends(get_db)
):
    """
    Delete a Digital Twin by ID.
    """
    deleted = DigitalTwinService.delete_twin(db, twin_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Digital Twin with ID {twin_id} not found"
        )
    return {"message": "Digital Twin deleted successfully"}


@router.post(
    "/simulation",
    status_code=status.HTTP_200_OK
)
def run_simulation(
    simulation_req: dict,
    db: Session = Depends(get_db)
):
    """
    Run Digital Twin scenario simulation (e.g. traffic surge +200%).
    Updates digital-twin state with SIMULATED metadata without modifying physical infrastructure.
    """
    from app.decision.schemas import SimulationRequest
    from app.digital_twin.simulation_interface import SimulationEngine
    req = SimulationRequest(**simulation_req)
    return SimulationEngine.run_traffic_simulation(req, db)
