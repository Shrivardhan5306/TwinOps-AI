from datetime import datetime, timezone
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session

from app.models.cloud_account import CloudAccount
from app.models.resource import Resource
from app.schemas.resource import DiscoverySummary
from app.cloud_connectors.aws.connector import AWSConnector
from app.cloud_connectors.azure.connector import AzureConnector
from app.cloud_connectors.gcp.connector import GCPConnector
from app.core.config import settings
from app.core.logging import logger


class ResourceService:
    @staticmethod
    def get_connector(cloud_account: CloudAccount, mock_override: Optional[bool] = None):
        provider = cloud_account.provider.lower()
        use_mock = mock_override if mock_override is not None else settings.DEMO_MODE

        if provider == "aws":
            return AWSConnector(
                cloud_account_id=cloud_account.id,
                region=cloud_account.region,
                mock=use_mock
            )
        elif provider == "azure":
            return AzureConnector(
                cloud_account_id=cloud_account.id,
                region=cloud_account.region,
                mock=use_mock
            )
        elif provider == "gcp":
            return GCPConnector(
                cloud_account_id=cloud_account.id,
                region=cloud_account.region,
                mock=use_mock
            )
        else:
            raise ValueError(f"Unsupported cloud provider: {cloud_account.provider}")

    @classmethod
    def discover_resources_for_account(
        cls,
        db: Session,
        account_id: int,
        mock_override: Optional[bool] = None
    ) -> DiscoverySummary:
        cloud_account = db.query(CloudAccount).filter(CloudAccount.id == account_id).first()
        if not cloud_account:
            raise ValueError(f"Cloud account with ID {account_id} not found")

        connector = cls.get_connector(cloud_account, mock_override=mock_override)
        raw_resources = connector.discover_resources()

        created_count = 0
        updated_count = 0
        is_mock_run = connector._is_mock_active

        now = datetime.now(timezone.utc)

        for res_data in raw_resources:
            existing_res = (
                db.query(Resource)
                .filter(
                    Resource.cloud_account_id == cloud_account.id,
                    Resource.resource_id == res_data["resource_id"]
                )
                .first()
            )

            if existing_res:
                existing_res.name = res_data["name"]
                existing_res.provider = res_data["provider"]
                existing_res.resource_type = res_data["resource_type"]
                existing_res.region = res_data.get("region")
                existing_res.status = res_data.get("status")
                existing_res.tags = res_data.get("tags", {})
                existing_res.resource_metadata = res_data.get("resource_metadata", {})
                existing_res.is_mock = res_data.get("is_mock", False)
                existing_res.discovered_at = res_data.get("discovered_at", now)
                existing_res.updated_at = now
                updated_count += 1
            else:
                new_res = Resource(
                    resource_id=res_data["resource_id"],
                    cloud_account_id=cloud_account.id,
                    provider=res_data["provider"],
                    resource_type=res_data["resource_type"],
                    name=res_data["name"],
                    region=res_data.get("region"),
                    status=res_data.get("status"),
                    tags=res_data.get("tags", {}),
                    resource_metadata=res_data.get("resource_metadata", {}),
                    is_mock=res_data.get("is_mock", False),
                    discovered_at=res_data.get("discovered_at", now),
                    created_at=now,
                    updated_at=now
                )
                db.add(new_res)
                created_count += 1

        db.commit()

        logger.info(
            f"Discovery finished for account {account_id} ({cloud_account.provider}): "
            f"{len(raw_resources)} total, {created_count} created, {updated_count} updated (mock={is_mock_run})"
        )

        return DiscoverySummary(
            cloud_account_id=account_id,
            provider=cloud_account.provider,
            resources_discovered=len(raw_resources),
            resources_created=created_count,
            resources_updated=updated_count,
            mock=is_mock_run,
            message="Resource discovery completed successfully"
        )

    @staticmethod
    def get_resources(
        db: Session,
        cloud_account_id: Optional[int] = None,
        provider: Optional[str] = None,
        resource_type: Optional[str] = None,
        is_mock: Optional[bool] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Resource]:
        query = db.query(Resource)

        if cloud_account_id is not None:
            query = query.filter(Resource.cloud_account_id == cloud_account_id)
        if provider is not None:
            query = query.filter(Resource.provider == provider.lower())
        if resource_type is not None:
            query = query.filter(Resource.resource_type == resource_type)
        if is_mock is not None:
            query = query.filter(Resource.is_mock == is_mock)

        return query.offset(skip).limit(limit).all()

    @staticmethod
    def get_resource_by_id(db: Session, resource_db_id: int) -> Optional[Resource]:
        return db.query(Resource).filter(Resource.id == resource_db_id).first()

    @staticmethod
    def get_resource_by_cloud_id(db: Session, cloud_resource_id: str) -> Optional[Resource]:
        return db.query(Resource).filter(Resource.resource_id == cloud_resource_id).first()

    @staticmethod
    def delete_resource(db: Session, resource_db_id: int) -> bool:
        res = db.query(Resource).filter(Resource.id == resource_db_id).first()
        if not res:
            return False
        db.delete(res)
        db.commit()
        return True
