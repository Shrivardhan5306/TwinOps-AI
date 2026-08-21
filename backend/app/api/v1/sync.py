from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.sync import SyncSummaryResponse, SyncStatusHistoryResponse
from app.services.sync_service import CloudSyncService
from app.core.exceptions import ResourceNotFoundException

router = APIRouter(prefix="/sync", tags=["Cloud Synchronization"])


@router.post("/account/{account_id}", response_model=SyncSummaryResponse, status_code=status.HTTP_200_OK)
def trigger_cloud_account_sync(
    account_id: int,
    mock_override: Optional[bool] = None,
    db: Session = Depends(get_db)
):
    """
    Triggers end-to-end discovery, normalization, PostgreSQL ingestion,
    Digital Twin state sync, and Neo4j Knowledge Graph projection for a cloud account.
    """
    try:
        return CloudSyncService.sync_cloud_account(
            db=db,
            account_id=account_id,
            mock_override=mock_override
        )
    except ValueError as e:
        raise ResourceNotFoundException(message=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Cloud synchronization failed: {str(e)}"
        )


@router.get("/status/{account_id}", response_model=SyncStatusHistoryResponse)
def get_cloud_account_sync_status(
    account_id: int,
    db: Session = Depends(get_db)
):
    """
    Retrieves current synchronization state, timestamp, and resource counts for a cloud account.
    """
    try:
        return CloudSyncService.get_sync_status(db=db, account_id=account_id)
    except ValueError as e:
        raise ResourceNotFoundException(message=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve sync status: {str(e)}"
        )
