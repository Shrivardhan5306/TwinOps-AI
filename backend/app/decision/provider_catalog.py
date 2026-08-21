from typing import List, Dict, Any


class CloudProviderCandidate:
    """
    Normalized representation of a candidate Cloud Provider + Region deployment option.
    Uses deterministic pricing and capability metadata for decision intelligence.
    """

    def __init__(
        self,
        provider: str,
        region: str,
        base_cpu_hourly_rate: float,
        base_ram_hourly_rate: float,
        base_storage_monthly_rate: float,
        base_latency_ms: float,
        availability_sla: float,
        security_rating: float,
        sustainability_rating: float,
        network_bandwidth_gbps: float
    ):
        self.provider = provider
        self.region = region
        self.base_cpu_hourly_rate = base_cpu_hourly_rate
        self.base_ram_hourly_rate = base_ram_hourly_rate
        self.base_storage_monthly_rate = base_storage_monthly_rate
        self.base_latency_ms = base_latency_ms
        self.availability_sla = availability_sla
        self.security_rating = security_rating
        self.sustainability_rating = sustainability_rating
        self.network_bandwidth_gbps = network_bandwidth_gbps

    def estimate_monthly_cost(self, cpu_cores: float, ram_gb: float, storage_gb: float) -> float:
        """
        Estimates total monthly cost in USD (730 hours/month baseline).
        """
        hours_per_month = 730.0
        compute_cost = (cpu_cores * self.base_cpu_hourly_rate + ram_gb * self.base_ram_hourly_rate) * hours_per_month
        storage_cost = storage_gb * self.base_storage_monthly_rate
        return round(compute_cost + storage_cost, 2)


# Provider catalog dataset (Deterministic, normalized sample datasets for decision intelligence)
PROVIDER_CANDIDATE_CATALOG: List[CloudProviderCandidate] = [
    # AWS Candidates
    CloudProviderCandidate(
        provider="AWS",
        region="us-east-1",
        base_cpu_hourly_rate=0.032,
        base_ram_hourly_rate=0.004,
        base_storage_monthly_rate=0.08,
        base_latency_ms=35.0,
        availability_sla=99.99,
        security_rating=92.0,
        sustainability_rating=75.0,
        network_bandwidth_gbps=10.0
    ),
    CloudProviderCandidate(
        provider="AWS",
        region="ap-south-1",
        base_cpu_hourly_rate=0.034,
        base_ram_hourly_rate=0.0042,
        base_storage_monthly_rate=0.088,
        base_latency_ms=25.0,
        availability_sla=99.99,
        security_rating=90.0,
        sustainability_rating=70.0,
        network_bandwidth_gbps=10.0
    ),
    # Azure Candidates
    CloudProviderCandidate(
        provider="Azure",
        region="East US",
        base_cpu_hourly_rate=0.033,
        base_ram_hourly_rate=0.0041,
        base_storage_monthly_rate=0.078,
        base_latency_ms=38.0,
        availability_sla=99.95,
        security_rating=89.0,
        sustainability_rating=82.0,
        network_bandwidth_gbps=8.0
    ),
    CloudProviderCandidate(
        provider="Azure",
        region="Central India",
        base_cpu_hourly_rate=0.035,
        base_ram_hourly_rate=0.0044,
        base_storage_monthly_rate=0.085,
        base_latency_ms=28.0,
        availability_sla=99.95,
        security_rating=88.0,
        sustainability_rating=78.0,
        network_bandwidth_gbps=8.0
    ),
    # GCP Candidates
    CloudProviderCandidate(
        provider="GCP",
        region="us-central1",
        base_cpu_hourly_rate=0.030,
        base_ram_hourly_rate=0.0038,
        base_storage_monthly_rate=0.075,
        base_latency_ms=40.0,
        availability_sla=99.90,
        security_rating=87.0,
        sustainability_rating=90.0,
        network_bandwidth_gbps=12.0
    ),
    CloudProviderCandidate(
        provider="GCP",
        region="asia-south1",
        base_cpu_hourly_rate=0.033,
        base_ram_hourly_rate=0.0040,
        base_storage_monthly_rate=0.082,
        base_latency_ms=30.0,
        availability_sla=99.90,
        security_rating=86.0,
        sustainability_rating=85.0,
        network_bandwidth_gbps=12.0
    ),
]


def get_candidate_options(target_providers: List[str]) -> List[CloudProviderCandidate]:
    """
    Returns candidate options filtered by target provider names (case-insensitive).
    """
    normalized_targets = [p.upper() for p in target_providers]
    candidates = [c for c in PROVIDER_CANDIDATE_CATALOG if c.provider.upper() in normalized_targets]
    return candidates or PROVIDER_CANDIDATE_CATALOG
