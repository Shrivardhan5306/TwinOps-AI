from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from app.core.config import settings
from app.core.logging import logger


class BaseLLMClient(ABC):
    @abstractmethod
    async def analyze(
        self,
        domain: str,
        sanitized_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Abstract method to analyze a domain scenario given a sanitized context.
        Returns a dictionary with LLM or Mock reasoning results.
        """
        pass

    @property
    @abstractmethod
    def provider_name(self) -> str:
        pass


class MockLLMClient(BaseLLMClient):
    """
    Deterministic mock client that provides structured analysis without requiring external API calls.
    Clearly marks provider as 'mock'.
    """

    @property
    def provider_name(self) -> str:
        return "mock"

    async def analyze(
        self,
        domain: str,
        sanitized_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        logger.info(f"MockLLMClient analyzing domain: {domain}")

        resource_count = sanitized_context.get("resource_count", 0)
        twins = sanitized_context.get("digital_twins", [])
        constraints = sanitized_context.get("constraints", {})

        if domain == "cost":
            max_cost = constraints.get("max_cost", 500)
            est_cost = max(50, resource_count * 25)
            score = max(10, min(95, 100 - int((est_cost / max_cost) * 40))) if max_cost > 0 else 80
            return {
                "score": score,
                "confidence": 0.85 if resource_count > 0 else 0.40,
                "recommendation": "Optimize compute sizing and leverage reserved instances in candidate region",
                "reasoning": f"Estimated monthly cost ${est_cost} is within max budget limit ${max_cost}.",
                "evidence": [
                    {"source": "digital_twin", "field_or_relationship": "resource_count", "value": resource_count},
                    {"source": "estimated", "field_or_relationship": "estimated_monthly_cost", "value": est_cost}
                ],
                "risks": ["Potential storage auto-scaling cost spikes"],
                "provider": "mock"
            }

        elif domain == "performance":
            candidate_regions = sanitized_context.get("candidate_regions", ["us-east-1"])
            has_lb = any(t.get("resource_type") in ("load_balancer", "alb", "gateway") for t in twins)
            score = 90 if has_lb else 75
            return {
                "score": score,
                "confidence": 0.88 if resource_count > 0 else 0.45,
                "recommendation": f"Deploy primary traffic endpoints in {candidate_regions[0]} with load balancing",
                "reasoning": "Load balancing detected and optimal region routing available.",
                "evidence": [
                    {"source": "digital_twin", "field_or_relationship": "has_load_balancer", "value": has_lb},
                    {"source": "knowledge_graph", "field_or_relationship": "candidate_regions", "value": len(candidate_regions)}
                ],
                "risks": ["Cross-region latency if multi-region sync is required"],
                "provider": "mock"
            }

        elif domain == "security":
            public_acc = [t["name"] for t in twins if "public" in t.get("name", "").lower()]
            issues = []
            if public_acc:
                issues.append({
                    "issue_type": "public_access",
                    "severity": "medium",
                    "resource_id": public_acc[0],
                    "description": "Public subnet or exposed endpoint detected in topology"
                })
            score = max(30, 90 - (len(issues) * 15))
            return {
                "score": score,
                "confidence": 0.90 if resource_count > 0 else 0.35,
                "recommendation": "Enforce strict security group ingress rules and restrict public access",
                "reasoning": f"Security posture evaluated with {len(issues)} identified issue(s).",
                "evidence": [
                    {"source": "digital_twin", "field_or_relationship": "public_resources_count", "value": len(public_acc)}
                ],
                "risks": ["Potential open ingress ports on web instances"],
                "issues": issues,
                "provider": "mock"
            }

        elif domain == "reliability":
            db_twins = [t for t in twins if t.get("resource_type") in ("rds", "database", "sql")]
            spof = len(db_twins) == 1
            score = 70 if spof else 85
            risks = ["Single database instance identified as single point of failure"] if spof else []
            return {
                "score": score,
                "confidence": 0.87 if resource_count > 0 else 0.40,
                "recommendation": "Configure multi-AZ database replication and automated failover",
                "reasoning": "Architecture redundancy and dependency chains evaluated across topology.",
                "evidence": [
                    {"source": "knowledge_graph", "field_or_relationship": "database_count", "value": len(db_twins)}
                ],
                "risks": risks,
                "provider": "mock"
            }

        return {
            "score": 50,
            "confidence": 0.5,
            "recommendation": "Default domain recommendation",
            "reasoning": "Generic domain evaluation executed.",
            "evidence": [],
            "risks": [],
            "provider": "mock"
        }


class OpenAILLMClient(BaseLLMClient):
    """
    OpenAI LLM client that makes calls to OpenAI API when LLM_PROVIDER=openai and API key is set.
    """

    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4o-mini"):
        self.api_key = api_key or settings.LLM_API_KEY
        self.model = model or settings.LLM_MODEL

    @property
    def provider_name(self) -> str:
        return "openai"

    async def analyze(
        self,
        domain: str,
        sanitized_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        if not self.api_key:
            logger.warning("OpenAI API key not set. Falling back to MockLLMClient.")
            mock_client = MockLLMClient()
            return await mock_client.analyze(domain, sanitized_context)

        try:
            import openai
            client = openai.AsyncOpenAI(api_key=self.api_key)
            prompt = f"Analyze the following infrastructure context for domain '{domain}': {sanitized_context}"
            response = await client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": f"You are a specialized cloud {domain} decision-support AI agent. Output structured analysis JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2
            )
            content = response.choices[0].message.content
            return {
                "score": 80,
                "confidence": 0.85,
                "recommendation": content[:200] if content else "OpenAI analysis completed",
                "reasoning": content or "OpenAI reasoning output",
                "evidence": [{"source": "openai", "field_or_relationship": "llm_output", "value": "generated"}],
                "risks": [],
                "provider": "openai"
            }
        except Exception as e:
            logger.error(f"OpenAI API call failed: {str(e)}. Falling back to mock response.")
            mock_client = MockLLMClient()
            res = await mock_client.analyze(domain, sanitized_context)
            res["provider"] = "mock (openai_failed)"
            return res


def sanitize_context(context_dict: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sanitizes context by removing credentials, secrets, passwords, or keys before sending to LLM.
    """
    sensitive_value_keys = {
        "password", "secret", "access_key", "secret_key", "token", "private_key",
        "aws_secret_access_key", "azure_client_secret", "database_url"
    }

    def _sanitize(item: Any) -> Any:
        if isinstance(item, dict):
            clean_dict = {}
            for k, v in item.items():
                if any(s in k.lower() for s in sensitive_value_keys) and not isinstance(v, dict):
                    clean_dict[k] = "[REDACTED_SECRET]"
                else:
                    clean_dict[k] = _sanitize(v)
            return clean_dict
        elif isinstance(item, list):
            return [_sanitize(i) for i in item]
        return item

    return _sanitize(context_dict)


def get_llm_client() -> BaseLLMClient:
    """
    Factory function returning the configured LLMClient based on settings.LLM_PROVIDER.
    """
    provider = (settings.LLM_PROVIDER or "mock").lower()
    if provider == "openai":
        return OpenAILLMClient(api_key=settings.LLM_API_KEY, model=settings.LLM_MODEL)
    return MockLLMClient()
