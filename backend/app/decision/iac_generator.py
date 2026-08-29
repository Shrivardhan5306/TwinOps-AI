from typing import Dict, Any
from app.decision.schemas import CandidateEvaluation, DeploymentRequirements, IaCPlanResponse


class IaCGenerator:
    """
    Generates structured, reviewable Terraform HCL configurations based on decision engine output.
    Enforces safe execution policy: NON_EXECUTABLE review mode (no auto-apply).
    """

    @staticmethod
    def generate_terraform(
        decision_id: str,
        req: DeploymentRequirements,
        winner: CandidateEvaluation
    ) -> IaCPlanResponse:
        provider_lower = winner.provider.lower()
        region = winner.region
        app_name = req.application_name.lower().replace(" ", "-")

        # 1. Main TF HCL snippet
        if provider_lower == "aws":
            main_tf = f"""# TwinOps AI Generated Infrastructure Specification
# Decision ID: {decision_id} | Provider: AWS ({region})
# NOTE: Reviewable IaC Plan only. Do not execute without security review.

terraform {{
  required_version = ">= 1.5.0"
  required_providers {{
    aws = {{
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }}
  }}
}}

provider "aws" {{
  region = var.region
}}

module "vpc" {{
  source = "terraform-aws-modules/vpc/aws"
  name   = "{app_name}-vpc"
  cidr   = "10.0.0.0/16"

  azs             = ["{region}a", "{region}b", "{region}c"]
  private_subnets = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]
  public_subnets  = ["10.0.101.0/24", "10.0.102.0/24", "10.0.103.0/24"]

  enable_nat_gateway = true
  single_nat_gateway = true
}}

module "eks" {{
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 19.0"

  cluster_name    = "{app_name}-cluster"
  cluster_version = "1.28"

  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.private_subnets

  eks_managed_node_groups = {{
    primary = {{
      min_size     = 2
      max_size     = {winner.instances * 2}
      desired_size = {winner.instances}

      instance_types = ["t3.medium", "m5.large"]
      capacity_type  = "ON_DEMAND"
    }}
  }}
}}

resource "aws_db_instance" "postgres" {{
  allocated_storage    = {int(req.storage_required)}
  db_name              = "{app_name}_db"
  engine               = "postgres"
  engine_version       = "15.3"
  instance_class       = "db.t3.medium"
  username             = "twinops_admin"
  password             = var.db_password
  parameter_group_name = "default.postgres15"
  skip_final_snapshot  = true
}}
"""
        elif provider_lower == "azure":
            main_tf = f"""# TwinOps AI Generated Infrastructure Specification
# Decision ID: {decision_id} | Provider: Azure ({region})

terraform {{
  required_version = ">= 1.5.0"
  required_providers {{
    azurerm = {{
      source  = "hashicorp/azurerm"
      version = "~> 3.0"
    }}
  }}
}}

provider "azurerm" {{
  features {{}}
}}

resource "azurerm_resource_group" "rg" {{
  name     = "{app_name}-rg"
  location = "{region}"
}}

resource "azurerm_kubernetes_cluster" "aks" {{
  name                = "{app_name}-aks"
  location            = azurerm_resource_group.rg.location
  resource_group_name = azurerm_resource_group.rg.name
  dns_prefix          = "{app_name}-k8s"

  default_node_pool {{
    name       = "default"
    node_count = {winner.instances}
    vm_size    = "Standard_D2s_v5"
  }}

  identity {{
    type = "SystemAssigned"
  }}
}}
"""
        else:
            main_tf = f"""# TwinOps AI Generated Infrastructure Specification
# Decision ID: {decision_id} | Provider: GCP ({region})

terraform {{
  required_version = ">= 1.5.0"
  required_providers {{
    google = {{
      source  = "hashicorp/google"
      version = "~> 4.0"
    }}
  }}
}}

provider "google" {{
  project = var.gcp_project
  region  = "{region}"
}}

resource "google_container_cluster" "gke" {{
  name     = "{app_name}-gke"
  location = "{region}"

  initial_node_count = {winner.instances}

  node_config {{
    machine_type = "n2-standard-4"
    oauth_scopes = [
      "https://www.googleapis.com/auth/cloud-platform"
    ]
  }}
}}
"""

        # 2. Variables TF snippet
        variables_tf = f"""variable "region" {{
  description = "Target deployment cloud region"
  type        = string
  default     = "{region}"
}}

variable "db_password" {{
  description = "Administrator password for managed database"
  type        = string
  sensitive   = true
}}
"""

        return IaCPlanResponse(
            decision_id=decision_id,
            provider=winner.provider,
            region=winner.region,
            iac_format="Terraform HCL",
            main_tf=main_tf.strip(),
            variables_tf=variables_tf.strip(),
            review_status="REVIEWABLE_ONLY (NON_EXECUTABLE_SAFETY_MODE)"
        )
