from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
import boto3
from botocore.exceptions import BotoCoreError, ClientError, NoCredentialsError

from app.cloud_connectors.base import CloudConnector
from app.core.config import settings
from app.core.logging import logger


class AWSConnector(CloudConnector):
    def __init__(
        self,
        cloud_account_id: int,
        region: Optional[str] = None,
        aws_access_key_id: Optional[str] = None,
        aws_secret_access_key: Optional[str] = None,
        aws_session_token: Optional[str] = None,
        mock: bool = False
    ):
        target_region = region or settings.AWS_REGION or "us-east-1"
        super().__init__(
            cloud_account_id=cloud_account_id,
            provider="aws",
            region=target_region,
            mock=mock
        )

        has_explicit_creds = bool(aws_access_key_id and aws_secret_access_key)
        self.aws_access_key_id = aws_access_key_id or settings.AWS_ACCESS_KEY_ID
        self.aws_secret_access_key = aws_secret_access_key or settings.AWS_SECRET_ACCESS_KEY
        self.aws_session_token = aws_session_token or settings.AWS_SESSION_TOKEN

        self._session = None
        should_attempt_real = not mock and (has_explicit_creds or (not settings.DEMO_MODE and settings.is_aws_configured))

        if should_attempt_real and self.aws_access_key_id and self.aws_secret_access_key:
            try:
                self._session = boto3.Session(
                    aws_access_key_id=self.aws_access_key_id,
                    aws_secret_access_key=self.aws_secret_access_key,
                    aws_session_token=self.aws_session_token,
                    region_name=self.region
                )
                self._is_mock_active = False
            except Exception as e:
                logger.warning(f"Failed to create AWS session for account {self.cloud_account_id}: {str(e)}. Falling back to mock mode.")
                self._is_mock_active = True
        else:
            self._is_mock_active = True

    def authenticate(self) -> bool:
        if self._is_mock_active:
            logger.info(f"AWS connector for account {self.cloud_account_id} operating in mock mode.")
            return True

        try:
            sts = self._session.client("sts")
            identity = sts.get_caller_identity()
            logger.info(f"Successfully authenticated AWS account {self.cloud_account_id} (Arn: {identity.get('Arn')})")
            return True
        except (ClientError, NoCredentialsError, BotoCoreError) as e:
            logger.error(f"AWS authentication failed for account {self.cloud_account_id}: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Unexpected AWS authentication error for account {self.cloud_account_id}: {str(e)}")
            return False

    def discover_resources(self) -> List[Dict[str, Any]]:
        logger.info(f"Starting AWS resource discovery for account {self.cloud_account_id}")

        if self._is_mock_active or not self.authenticate():
            logger.info(f"Using mock mode for AWS resource discovery on account {self.cloud_account_id}")
            resources = self._generate_mock_resources()
            logger.info(f"AWS discovery completed: {len(resources)} mock resources found for account {self.cloud_account_id}")
            return resources

        resources: List[Dict[str, Any]] = []

        # 1. EC2 Instances
        try:
            ec2_client = self._session.client("ec2", region_name=self.region)
            paginator = ec2_client.get_paginator("describe_instances")
            for page in paginator.paginate():
                for reservation in page.get("Reservations", []):
                    for inst in reservation.get("Instances", []):
                        tags_dict = {t["Key"]: t["Value"] for t in inst.get("Tags", [])}
                        name = tags_dict.get("Name", inst["InstanceId"])
                        resources.append({
                            "resource_id": inst["InstanceId"],
                            "provider": "aws",
                            "cloud_account_id": self.cloud_account_id,
                            "resource_type": "ec2_instance",
                            "name": name,
                            "region": self.region,
                            "status": inst.get("State", {}).get("Name", "unknown"),
                            "tags": tags_dict,
                            "resource_metadata": {
                                "instance_type": inst.get("InstanceType"),
                                "vpc_id": inst.get("VpcId"),
                                "subnet_id": inst.get("SubnetId"),
                                "private_ip": inst.get("PrivateIpAddress"),
                                "public_ip": inst.get("PublicIpAddress"),
                                "architecture": inst.get("Architecture")
                            },
                            "is_mock": False,
                            "discovered_at": datetime.now(timezone.utc)
                        })
        except Exception as e:
            logger.error(f"Error discovering AWS EC2 instances for account {self.cloud_account_id}: {str(e)}")

        # 2. S3 Buckets
        try:
            s3_client = self._session.client("s3")
            buckets = s3_client.list_buckets().get("Buckets", [])
            for bucket in buckets:
                b_name = bucket["Name"]
                resources.append({
                    "resource_id": f"arn:aws:s3:::{b_name}",
                    "provider": "aws",
                    "cloud_account_id": self.cloud_account_id,
                    "resource_type": "s3_bucket",
                    "name": b_name,
                    "region": self.region,
                    "status": "active",
                    "tags": {},
                    "resource_metadata": {
                        "creation_date": bucket.get("CreationDate").isoformat() if bucket.get("CreationDate") else None
                    },
                    "is_mock": False,
                    "discovered_at": datetime.now(timezone.utc)
                })
        except Exception as e:
            logger.error(f"Error discovering AWS S3 buckets for account {self.cloud_account_id}: {str(e)}")

        # 3. VPCs
        try:
            ec2_client = self._session.client("ec2", region_name=self.region)
            vpcs = ec2_client.describe_vpcs().get("Vpcs", [])
            for vpc in vpcs:
                tags_dict = {t["Key"]: t["Value"] for t in vpc.get("Tags", [])}
                v_name = tags_dict.get("Name", vpc["VpcId"])
                resources.append({
                    "resource_id": vpc["VpcId"],
                    "provider": "aws",
                    "cloud_account_id": self.cloud_account_id,
                    "resource_type": "vpc",
                    "name": v_name,
                    "region": self.region,
                    "status": vpc.get("State", "available"),
                    "tags": tags_dict,
                    "resource_metadata": {
                        "cidr_block": vpc.get("CidrBlock"),
                        "is_default": vpc.get("IsDefault", False)
                    },
                    "is_mock": False,
                    "discovered_at": datetime.now(timezone.utc)
                })
        except Exception as e:
            logger.error(f"Error discovering AWS VPCs for account {self.cloud_account_id}: {str(e)}")

        # 4. Subnets
        try:
            ec2_client = self._session.client("ec2", region_name=self.region)
            subnets = ec2_client.describe_subnets().get("Subnets", [])
            for sn in subnets:
                tags_dict = {t["Key"]: t["Value"] for t in sn.get("Tags", [])}
                s_name = tags_dict.get("Name", sn["SubnetId"])
                resources.append({
                    "resource_id": sn["SubnetId"],
                    "provider": "aws",
                    "cloud_account_id": self.cloud_account_id,
                    "resource_type": "subnet",
                    "name": s_name,
                    "region": self.region,
                    "status": sn.get("State", "available"),
                    "tags": tags_dict,
                    "resource_metadata": {
                        "vpc_id": sn.get("VpcId"),
                        "cidr_block": sn.get("CidrBlock"),
                        "availability_zone": sn.get("AvailabilityZone")
                    },
                    "is_mock": False,
                    "discovered_at": datetime.now(timezone.utc)
                })
        except Exception as e:
            logger.error(f"Error discovering AWS Subnets for account {self.cloud_account_id}: {str(e)}")

        # 5. Security Groups
        try:
            ec2_client = self._session.client("ec2", region_name=self.region)
            sgs = ec2_client.describe_security_groups().get("SecurityGroups", [])
            for sg in sgs:
                tags_dict = {t["Key"]: t["Value"] for t in sg.get("Tags", [])}
                sg_name = sg.get("GroupName", sg["GroupId"])
                resources.append({
                    "resource_id": sg["GroupId"],
                    "provider": "aws",
                    "cloud_account_id": self.cloud_account_id,
                    "resource_type": "security_group",
                    "name": sg_name,
                    "region": self.region,
                    "status": "active",
                    "tags": tags_dict,
                    "resource_metadata": {
                        "vpc_id": sg.get("VpcId"),
                        "description": sg.get("Description")
                    },
                    "is_mock": False,
                    "discovered_at": datetime.now(timezone.utc)
                })
        except Exception as e:
            logger.error(f"Error discovering AWS Security Groups for account {self.cloud_account_id}: {str(e)}")

        # 6. RDS DB Instances
        try:
            rds_client = self._session.client("rds", region_name=self.region)
            instances = rds_client.describe_db_instances().get("DBInstances", [])
            for db_inst in instances:
                db_id = db_inst["DBInstanceIdentifier"]
                resources.append({
                    "resource_id": f"arn:aws:rds:{self.region}:{self.cloud_account_id}:db:{db_id}",
                    "provider": "aws",
                    "cloud_account_id": self.cloud_account_id,
                    "resource_type": "rds_instance",
                    "name": db_id,
                    "region": self.region,
                    "status": db_inst.get("DBInstanceStatus", "available"),
                    "tags": {},
                    "resource_metadata": {
                        "engine": db_inst.get("Engine"),
                        "db_class": db_inst.get("DBInstanceClass"),
                        "allocated_storage": db_inst.get("AllocatedStorage"),
                        "vpc_id": db_inst.get("DBSubnetGroup", {}).get("VpcId")
                    },
                    "is_mock": False,
                    "discovered_at": datetime.now(timezone.utc)
                })
        except Exception as e:
            logger.error(f"Error discovering AWS RDS DB Instances for account {self.cloud_account_id}: {str(e)}")

        # 7. IAM Roles
        try:
            iam_client = self._session.client("iam")
            roles = iam_client.list_roles().get("Roles", [])[:10]
            for role in roles:
                r_name = role["RoleName"]
                resources.append({
                    "resource_id": role["Arn"],
                    "provider": "aws",
                    "cloud_account_id": self.cloud_account_id,
                    "resource_type": "iam_role",
                    "name": r_name,
                    "region": "global",
                    "status": "active",
                    "tags": {},
                    "resource_metadata": {
                        "role_id": role.get("RoleId"),
                        "create_date": role.get("CreateDate").isoformat() if role.get("CreateDate") else None
                    },
                    "is_mock": False,
                    "discovered_at": datetime.now(timezone.utc)
                })
        except Exception as e:
            logger.error(f"Error discovering AWS IAM Roles for account {self.cloud_account_id}: {str(e)}")

        logger.info(f"AWS discovery completed: {len(resources)} resources found for account {self.cloud_account_id}")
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
            "provider": "aws",
            "cloud_account_id": self.cloud_account_id,
            "region": self.region,
            "is_mock": self._is_mock_active
        }

    def _generate_mock_resources(self) -> List[Dict[str, Any]]:
        now = datetime.now(timezone.utc)
        return [
            {
                "resource_id": "i-mock-aws-ec2-01",
                "provider": "aws",
                "cloud_account_id": self.cloud_account_id,
                "resource_type": "ec2_instance",
                "name": "mock-web-server",
                "region": self.region,
                "status": "running",
                "tags": {"Environment": "development", "Project": "TwinOps"},
                "resource_metadata": {
                    "instance_type": "t3.medium",
                    "private_ip": "10.0.1.42",
                    "vpc_id": "vpc-mock-aws-01"
                },
                "is_mock": True,
                "discovered_at": now
            },
            {
                "resource_id": "i-mock-aws-ec2-02",
                "provider": "aws",
                "cloud_account_id": self.cloud_account_id,
                "resource_type": "ec2_instance",
                "name": "mock-db-server",
                "region": self.region,
                "status": "running",
                "tags": {"Environment": "production", "Role": "database"},
                "resource_metadata": {
                    "instance_type": "m5.large",
                    "private_ip": "10.0.2.88",
                    "vpc_id": "vpc-mock-aws-01"
                },
                "is_mock": True,
                "discovered_at": now
            },
            {
                "resource_id": "arn:aws:s3:::mock-twinops-storage-bucket",
                "provider": "aws",
                "cloud_account_id": self.cloud_account_id,
                "resource_type": "s3_bucket",
                "name": "mock-twinops-storage-bucket",
                "region": self.region,
                "status": "active",
                "tags": {"Purpose": "TelemetryLogs"},
                "resource_metadata": {"versioning": "Enabled", "encryption": "AES256"},
                "is_mock": True,
                "discovered_at": now
            },
            {
                "resource_id": "vpc-mock-aws-01",
                "provider": "aws",
                "cloud_account_id": self.cloud_account_id,
                "resource_type": "vpc",
                "name": "mock-primary-vpc",
                "region": self.region,
                "status": "available",
                "tags": {"Name": "mock-primary-vpc"},
                "resource_metadata": {"cidr_block": "10.0.0.0/16", "is_default": False},
                "is_mock": True,
                "discovered_at": now
            },
            {
                "resource_id": "subnet-mock-aws-01",
                "provider": "aws",
                "cloud_account_id": self.cloud_account_id,
                "resource_type": "subnet",
                "name": "mock-public-subnet-1a",
                "region": self.region,
                "status": "available",
                "tags": {"Name": "mock-public-subnet-1a"},
                "resource_metadata": {"vpc_id": "vpc-mock-aws-01", "cidr_block": "10.0.1.0/24"},
                "is_mock": True,
                "discovered_at": now
            },
            {
                "resource_id": "sg-mock-aws-01",
                "provider": "aws",
                "cloud_account_id": self.cloud_account_id,
                "resource_type": "security_group",
                "name": "mock-web-security-group",
                "region": self.region,
                "status": "active",
                "tags": {"Name": "mock-web-security-group"},
                "resource_metadata": {"vpc_id": "vpc-mock-aws-01", "description": "Allow HTTP and SSH"},
                "is_mock": True,
                "discovered_at": now
            },
            {
                "resource_id": "arn:aws:rds:us-east-1:123456789012:db:mock-postgres-db",
                "provider": "aws",
                "cloud_account_id": self.cloud_account_id,
                "resource_type": "rds_instance",
                "name": "mock-postgres-db",
                "region": self.region,
                "status": "available",
                "tags": {"Environment": "production"},
                "resource_metadata": {
                    "engine": "postgres",
                    "db_class": "db.t3.medium",
                    "allocated_storage": 100,
                    "vpc_id": "vpc-mock-aws-01"
                },
                "is_mock": True,
                "discovered_at": now
            },
            {
                "resource_id": "arn:aws:iam::123456789012:role/mock-twinops-operator-role",
                "provider": "aws",
                "cloud_account_id": self.cloud_account_id,
                "resource_type": "iam_role",
                "name": "mock-twinops-operator-role",
                "region": "global",
                "status": "active",
                "tags": {"ManagedBy": "TwinOps"},
                "resource_metadata": {
                    "role_id": "AROA123456789MOCKROLE",
                    "create_date": now.isoformat()
                },
                "is_mock": True,
                "discovered_at": now
            }
        ]
