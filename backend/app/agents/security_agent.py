from typing import List, Dict, Any
from app.agents.base import BaseAgent
from app.schemas.agent import DecisionContext, AgentResult, EvidenceItem, SecurityIssue
from app.core.logging import logger


class SecurityAgent(BaseAgent):
    """
    Evaluates cloud infrastructure security posture and identifies configuration vulnerabilities.
    Does NOT mutate cloud resources.
    """

    @property
    def agent_name(self) -> str:
        return "security"

    async def analyze(self, context: DecisionContext) -> AgentResult:
        logger.info(f"[SecurityAgent] Starting analysis for request {context.request_id}")

        if context.resource_count == 0:
            return AgentResult(
                agent=self.agent_name,
                score=50,
                confidence=0.30,
                recommendation="Insufficient data available to perform security posture assessment.",
                reasoning="No digital twin resources found in target account context.",
                evidence=[EvidenceItem(source="digital_twin", field_or_relationship="resource_count", value=0)],
                risks=["Unassessed security risks due to missing resource metadata"],
                issues=[],
                provider=self.llm_client.provider_name,
                status="insufficient_data"
            )

        sanitized_dict = self.prepare_sanitized_dict(context)

        # 1. LLM / Mock call
        await self.llm_client.analyze(self.agent_name, sanitized_dict)

        # 2. Heuristic security analysis
        issues: List[SecurityIssue] = []

        has_security_group = False
        public_resources: List[str] = []
        unencrypted_buckets: List[str] = []

        for twin in context.digital_twins:
            res_type = twin.get("resource_type", "")
            res_name = twin.get("name", "")
            res_id = twin.get("resource_id", "")
            config = twin.get("configuration", {})
            tags = config.get("tags", {})
            meta = twin.get("twin_metadata", {})

            if res_type in ("security_group", "network_security_group"):
                has_security_group = True

            # Public network check
            if "public" in res_name.lower() or meta.get("is_public") is True:
                public_resources.append(res_id or res_name)

            # Encryption check for storage
            if res_type in ("s3_bucket", "storage_account"):
                is_encrypted = config.get("encrypted") or tags.get("encrypted")
                if is_encrypted is False:
                    unencrypted_buckets.append(res_id or res_name)

        if not has_security_group:
            issues.append(SecurityIssue(
                issue_type="missing_security_group",
                severity="high",
                resource_id=None,
                description="No network security group or firewall association found for compute instances."
            ))

        if public_resources:
            issues.append(SecurityIssue(
                issue_type="public_access",
                severity="medium",
                resource_id=public_resources[0],
                description=f"Publicly accessible resource or subnet detected: {public_resources[0]}"
            ))

        if unencrypted_buckets:
            issues.append(SecurityIssue(
                issue_type="unencrypted_storage",
                severity="high",
                resource_id=unencrypted_buckets[0],
                description=f"Storage resource missing default server-side encryption: {unencrypted_buckets[0]}"
            ))

        # Calculate security score
        base_score = 95
        for issue in issues:
            if issue.severity == "critical":
                base_score -= 30
            elif issue.severity == "high":
                base_score -= 15
            elif issue.severity == "medium":
                base_score -= 10
            else:
                base_score -= 5

        security_score = max(20, min(100, base_score))
        confidence = self.calculate_confidence(context)

        evidence: List[EvidenceItem] = [
            EvidenceItem(source="digital_twin", field_or_relationship="has_security_group", value=has_security_group),
            EvidenceItem(source="digital_twin", field_or_relationship="public_resources_count", value=len(public_resources)),
            EvidenceItem(source="digital_twin", field_or_relationship="security_issues_detected", value=len(issues))
        ]

        recommendation = (
            "Enforce strict Network Security Group rules, restrict 0.0.0.0/0 ingress on non-web ports, "
            "and mandate default SSE-KMS encryption across all object storage buckets."
        )
        reasoning = (
            f"Security evaluation identified {len(issues)} configuration issue(s). "
            f"Overall security posture score is {security_score}/100."
        )

        risks = [issue.description for issue in issues]

        return AgentResult(
            agent=self.agent_name,
            score=security_score,
            confidence=confidence,
            recommendation=recommendation,
            reasoning=reasoning,
            evidence=evidence,
            risks=risks,
            issues=issues,
            metadata={"security_issues_count": len(issues), "has_security_group": has_security_group},
            provider=self.llm_client.provider_name,
            status="success"
        )
