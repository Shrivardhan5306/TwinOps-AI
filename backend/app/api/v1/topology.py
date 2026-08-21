from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.digital_twin import TopologyResponse
from app.services.twin_service import DigitalTwinService


router = APIRouter(
    prefix="/topology",
    tags=["Infrastructure Topology"]
)


@router.get(
    "/{cloud_account_id}",
    response_model=TopologyResponse
)
def get_topology(
    cloud_account_id: int,
    db: Session = Depends(get_db)
):
    """
    Get full infrastructure topology (nodes & edges) for a cloud account.
    """
    try:
        return DigitalTwinService.get_topology(db=db, cloud_account_id=cloud_account_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
