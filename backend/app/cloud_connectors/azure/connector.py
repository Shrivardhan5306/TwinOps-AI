from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from azure.identity import ClientSecretCredential
from azure.core.exceptions import AzureError
from azure.mgmt.compute import ComputeManagementClient
from azure.mgmt.network import NetworkManagementClient
from azure.mgmt.storage import StorageManagementClient
from azure.mgmt.resource.resources import ResourceManagementClient

from app.cloud_connectors.base import CloudConnector
from app.core.config import settings
from app.core.logging import logger


class AzureConnector(CloudConnector):
    def __init__(
        self,
        cloud_account_id: int,
        tenant_id: Optional[str] = None,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        subscription_id: Optional[str] = None,
        region: Optional[str] = None,
        mock: bool = False
    ):
        target_region = region or "eastus"
        super().__init__(
            cloud_account_id=cloud_account_id,
            provider="azure",
            region=target_region,
            mock=mock
        )

        has_explicit_creds = bool(tenant_id and client_id and client_secret and subscription_id)
        self.tenant_id = tenant_id or settings.AZURE_TENANT_ID
        self.client_id = client_id or settings.AZURE_CLIENT_ID
        self.client_secret = client_secret or settings.AZURE_CLIENT_SECRET
        self.subscription_id = subscription_id or settings.AZURE_SUBSCRIPTION_ID

        self._credential = None
        should_attempt_real = not mock and (has_explicit_creds or (not settings.DEMO_MODE and settings.is_azure_configured))

        if should_attempt_real and all([self.tenant_id, self.client_id, self.client_secret, self.subscription_id]):
            try:
                self._credential = ClientSecretCredential(
                    tenant_id=self.tenant_id,
                    client_id=self.client_id,
                    client_secret=self.client_secret
                )
                self._is_mock_active = False
            except Exception as e:
                logger.warning(f"Failed to create Azure credentials for account {self.cloud_account_id}: {str(e)}. Falling back to mock mode.")
                self._is_mock_active = True
        else:
            self._is_mock_active = True

    def authenticate(self) -> bool:
        if self._is_mock_active:
            logger.info(f"Azure connector for account {self.cloud_account_id} operating in mock mode.")
            return True

        try:
            resource_client = ResourceManagementClient(self._credential, self.subscription_id)
            next(iter(resource_client.resource_groups.list()), None)
            logger.info(f"Successfully authenticated Azure subscription {self.subscription_id} for account {self.cloud_account_id}")
            return True
        except AzureError as e:
            logger.error(f"Azure authentication failed for account {self.cloud_account_id}: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Unexpected Azure authentication error for account {self.cloud_account_id}: {str(e)}")
            return False

    def discover_resources(self) -> List[Dict[str, Any]]:
        logger.info(f"Starting Azure resource discovery for account {self.cloud_account_id}")

        if self._is_mock_active or not self.authenticate():
            logger.info(f"Using mock mode for Azure resource discovery on account {self.cloud_account_id}")
            resources = self._generate_mock_resources()
            logger.info(f"Azure discovery completed: {len(resources)} mock resources found for account {self.cloud_account_id}")
            return resources

        resources: List[Dict[str, Any]] = []

        # 1. Virtual Machines
        try:
            compute_client = ComputeManagementClient(self._credential, self.subscription_id)
            vms = compute_client.virtual_machines.list_all()
            for vm in vms:
                resources.append({
                    "resource_id": vm.id,
                    "provider": "azure",
                    "cloud_account_id": self.cloud_account_id,
                    "resource_type": "virtual_machine",
                    "name": vm.name,
                    "region": vm.location,
                    "status": "running" if vm.provisioning_state == "Succeeded" else vm.provisioning_state.lower(),
                    "tags": vm.tags or {},
                    "resource_metadata": {
                        "vm_size": vm.hardware_profile.vm_size if vm.hardware_profile else None,
                        "os_type": vm.storage_profile.os_disk.os_type if vm.storage_profile and vm.storage_profile.os_disk else None,
                        "provisioning_state": vm.provisioning_state
                    },
                    "is_mock": False,
                    "discovered_at": datetime.now(timezone.utc)
                })
        except Exception as e:
            logger.error(f"Error discovering Azure Virtual Machines for account {self.cloud_account_id}: {str(e)}")

        # 2. Storage Accounts
        try:
            storage_client = StorageManagementClient(self._credential, self.subscription_id)
            accounts = storage_client.storage_accounts.list()
            for sa in accounts:
                resources.append({
                    "resource_id": sa.id,
                    "provider": "azure",
                    "cloud_account_id": self.cloud_account_id,
                    "resource_type": "storage_account",
                    "name": sa.name,
                    "region": sa.location,
                    "status": "active" if sa.provisioning_state == "Succeeded" else sa.provisioning_state.lower(),
                    "tags": sa.tags or {},
                    "resource_metadata": {
                        "sku": sa.sku.name if sa.sku else None,
                        "kind": sa.kind,
                        "access_tier": sa.access_tier.value if sa.access_tier else None
                    },
                    "is_mock": False,
                    "discovered_at": datetime.now(timezone.utc)
                })
        except Exception as e:
            logger.error(f"Error discovering Azure Storage Accounts for account {self.cloud_account_id}: {str(e)}")

        # 3. Virtual Networks & Subnets
        try:
            network_client = NetworkManagementClient(self._credential, self.subscription_id)
            vnets = network_client.virtual_networks.list_all()
            for vnet in vnets:
                resources.append({
                    "resource_id": vnet.id,
                    "provider": "azure",
                    "cloud_account_id": self.cloud_account_id,
                    "resource_type": "virtual_network",
                    "name": vnet.name,
                    "region": vnet.location,
                    "status": "active",
                    "tags": vnet.tags or {},
                    "resource_metadata": {
                        "address_space": vnet.address_space.address_prefixes if vnet.address_space else []
                    },
                    "is_mock": False,
                    "discovered_at": datetime.now(timezone.utc)
                })

                if vnet.subnets:
                    for subnet in vnet.subnets:
                        resources.append({
                            "resource_id": subnet.id,
                            "provider": "azure",
                            "cloud_account_id": self.cloud_account_id,
                            "resource_type": "subnet",
                            "name": subnet.name,
                            "region": vnet.location,
                            "status": "active",
                            "tags": {},
                            "resource_metadata": {
                                "address_prefix": subnet.address_prefix,
                                "vnet_id": vnet.id
                            },
                            "is_mock": False,
                            "discovered_at": datetime.now(timezone.utc)
                        })
        except Exception as e:
            logger.error(f"Error discovering Azure Virtual Networks/Subnets for account {self.cloud_account_id}: {str(e)}")

        logger.info(f"Azure discovery completed: {len(resources)} resources found for account {self.cloud_account_id}")
        return resources

    def get_resource(self, resource_id: str) -> Optional[Dict[str, Any]]:
        resources = self.discover_resources()
        for res in resources:
            if res["resource_id"] == resource_id:
                return res
        return None

    def health_check(self) -> Dict[str, Any]:
        is_healthy = self.authenticate()
        return {
            "status": "healthy" if is_healthy else "unhealthy",
            "provider": "azure",
            "cloud_account_id": self.cloud_account_id,
            "region": self.region,
            "is_mock": self._is_mock_active
        }

    def _generate_mock_resources(self) -> List[Dict[str, Any]]:
        now = datetime.now(timezone.utc)
        sub_id = self.subscription_id or "00000000-0000-0000-0000-000000000000"
        return [
            {
                "resource_id": f"/subscriptions/{sub_id}/resourceGroups/mock-rg/providers/Microsoft.Compute/virtualMachines/mock-azure-vm-01",
                "provider": "azure",
                "cloud_account_id": self.cloud_account_id,
                "resource_type": "virtual_machine",
                "name": "mock-azure-vm-01",
                "region": self.region,
                "status": "running",
                "tags": {"Environment": "dev", "Role": "web"},
                "resource_metadata": {
                    "vm_size": "Standard_B2s",
                    "os_type": "Linux",
                    "provisioning_state": "Succeeded"
                },
                "is_mock": True,
                "discovered_at": now
            },
            {
                "resource_id": f"/subscriptions/{sub_id}/resourceGroups/mock-rg/providers/Microsoft.Storage/storageAccounts/mockazurestorage01",
                "provider": "azure",
                "cloud_account_id": self.cloud_account_id,
                "resource_type": "storage_account",
                "name": "mockazurestorage01",
                "region": self.region,
                "status": "active",
                "tags": {"Purpose": "analytics"},
                "resource_metadata": {
                    "sku": "Standard_LRS",
                    "kind": "StorageV2",
                    "access_tier": "Hot"
                },
                "is_mock": True,
                "discovered_at": now
            },
            {
                "resource_id": f"/subscriptions/{sub_id}/resourceGroups/mock-rg/providers/Microsoft.Network/virtualNetworks/mock-azure-vnet-01",
                "provider": "azure",
                "cloud_account_id": self.cloud_account_id,
                "resource_type": "virtual_network",
                "name": "mock-azure-vnet-01",
                "region": self.region,
                "status": "active",
                "tags": {"Environment": "dev"},
                "resource_metadata": {
                    "address_space": ["10.1.0.0/16"]
                },
                "is_mock": True,
                "discovered_at": now
            },
            {
                "resource_id": f"/subscriptions/{sub_id}/resourceGroups/mock-rg/providers/Microsoft.Network/virtualNetworks/mock-azure-vnet-01/subnets/mock-azure-subnet-01",
                "provider": "azure",
                "cloud_account_id": self.cloud_account_id,
                "resource_type": "subnet",
                "name": "mock-azure-subnet-01",
                "region": self.region,
                "status": "active",
                "tags": {},
                "resource_metadata": {
                    "address_prefix": "10.1.1.0/24"
                },
                "is_mock": True,
                "discovered_at": now
            }
        ]
