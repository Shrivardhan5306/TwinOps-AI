from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.cloud_account import CloudAccount
from app.schemas.cloud_account import (
    CloudAccountCreate,
    CloudAccountUpdate,
    CloudAccountResponse
)


router = APIRouter(
    prefix="/cloud-accounts",
    tags=["Cloud Accounts"]
)


@router.get(
    "/",
    response_model=list[CloudAccountResponse]
)
def get_cloud_accounts(
    db: Session = Depends(get_db)
):
    return db.query(CloudAccount).all()


@router.get(
    "/{account_id}",
    response_model=CloudAccountResponse
)
def get_cloud_account(
    account_id: int,
    db: Session = Depends(get_db)
):
    account = (
        db.query(CloudAccount)
        .filter(CloudAccount.id == account_id)
        .first()
    )

    if not account:
        raise HTTPException(
            status_code=404,
            detail="Cloud account not found"
        )

    return account


@router.post(
    "/",
    response_model=CloudAccountResponse,
    status_code=201
)
def create_cloud_account(
    data: CloudAccountCreate,
    db: Session = Depends(get_db)
):
    existing_account = (
        db.query(CloudAccount)
        .filter(
            CloudAccount.account_id == data.account_id
        )
        .first()
    )

    if existing_account:
        raise HTTPException(
            status_code=400,
            detail="Cloud account already exists"
        )

    account = CloudAccount(
        provider=data.provider,
        account_name=data.account_name,
        account_id=data.account_id,
        region=data.region
    )

    db.add(account)
    db.commit()
    db.refresh(account)

    return account


@router.put(
    "/{account_id}",
    response_model=CloudAccountResponse
)
def update_cloud_account(
    account_id: int,
    data: CloudAccountUpdate,
    db: Session = Depends(get_db)
):
    account = (
        db.query(CloudAccount)
        .filter(CloudAccount.id == account_id)
        .first()
    )

    if not account:
        raise HTTPException(
            status_code=404,
            detail="Cloud account not found"
        )

    update_data = data.model_dump(
        exclude_unset=True
    )

    for key, value in update_data.items():
        setattr(account, key, value)

    db.commit()
    db.refresh(account)

    return account


@router.delete("/{account_id}")
def delete_cloud_account(
    account_id: int,
    db: Session = Depends(get_db)
):
    account = (
        db.query(CloudAccount)
        .filter(CloudAccount.id == account_id)
        .first()
    )

    if not account:
        raise HTTPException(
            status_code=404,
            detail="Cloud account not found"
        )

    db.delete(account)
    db.commit()

    return {
        "message": "Cloud account deleted successfully"
    }
