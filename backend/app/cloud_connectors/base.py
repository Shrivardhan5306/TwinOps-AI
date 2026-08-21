from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class CloudConnector(ABC):
    """
    Abstract base class for all cloud connectors (AWS, Azure, GCP, etc.)
    Provides a standardized interface for authentication and resource discovery.
    """

    def __init__(self, cloud_account_id: int, provider: str, region: Optional[str] = None, mock: bool = False):
        self.cloud_account_id = cloud_account_id
        self.provider = provider
        self.region = region
        self.mock = mock

    @abstractmethod
    def authenticate(self) -> bool:
        """
        Validates cloud credentials.
        Returns True if authentication succeeds or if operating in mock mode, False otherwise.
        """
        pass

    @abstractmethod
    def discover_resources(self) -> List[Dict[str, Any]]:
        """
        Discovers cloud resources and returns a list of normalized dictionary objects.
        """
        pass

    @abstractmethod
    def get_resource(self, resource_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieves normalized information for a single resource by ID.
        """
        pass

    @abstractmethod
    def health_check(self) -> Dict[str, Any]:
        """
        Checks connector health and connectivity status.
        """
        pass
