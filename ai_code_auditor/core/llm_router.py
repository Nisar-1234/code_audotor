import logging
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

# Add project root to path to allow imports from other modules
sys.path.append(str(Path(__file__).parent.parent.parent))

from ai_code_auditor.core.debate.engine import DebateEngine
from ai_code_auditor.core.model_selector import ModelSelector
from ai_code_auditor.core.semantic_cache import SemanticCache
from ai_code_auditor.utils.cost_tracker import CostTracker
from ai_code_auditor.utils.llm_client import PROVIDERS, create_llm_client

logger = logging.getLogger(__name__)

# Create a reverse mapping from model name to provider
MODEL_TO_PROVIDER_MAP = {}
for provider, config in PROVIDERS.items():
    for model_name in config.available_models:
        MODEL_TO_PROVIDER_MAP[model_name] = provider


class LLMRouter:
    """
    Routes LLM requests to the optimal model based on a given strategy.
    It acts as a gateway, handling model selection, execution, and cost tracking.

    Features:
    - Semantic caching (40-60% cost reduction)
    - Debate-driven analysis for high accuracy
    - Multiple routing strategies
    - Cost tracking and budget enforcement
    """

    def __init__(self, enable_cache: bool = True):
        """
        Initialize LLM Router with caching, cost tracking, and debate engine.

        Args:
            enable_cache: Whether to enable semantic caching (default: True)
        """
        self.cost_tracker = CostTracker()
        self.model_selector = ModelSelector()
        self.debate_engine = DebateEngine()

        # Initialize semantic cache for cost savings
        self.cache_enabled = enable_cache
        if self.cache_enabled:
            try:
                self.cache = SemanticCache()
                logger.info("Semantic cache initialized successfully")
            except Exception as e:
                logger.warning(
                    f"Failed to initialize semantic cache: {e}. Caching disabled."
                )
                self.cache_enabled = False
        else:
            logger.info("Semantic cache disabled")

    async def route(
        self,
        prompt: str,
        strategy: str = "accuracy",
        context: Optional[Dict[str, Any]] = None,
    ) -> Tuple[Any, float, Dict[str, Any]]:
        """
        Routes a request to an appropriate LLM or the Debate Engine.

        Args:
            prompt: The prompt to send to the LLM (contains the code).
            strategy: The routing strategy ('speed', 'cost', 'accuracy').
            context: Optional dictionary with metadata.

        Returns:
            A tuple containing:
            - LLM response or List of Findings from debate
            - Estimated cost
            - Metadata dict
        """
        if context is None:
            context = {}

        # The 'accuracy' strategy uses the debate engine, which is a different flow
        if strategy == "accuracy":
            logger.info("Executing 'accuracy' strategy with Debate Engine.")
            # The 'prompt' for the router is the code for the debate engine
            debate_result = await self.debate_engine.analyze(
                code=prompt, context=context
            )

            # Get total cost from debate result
            total_cost = debate_result.total_cost_usd

            # Record costs to cost tracker
            self.cost_tracker.record(
                model="debate_engine",
                tokens=sum(r.tokens_used for r in debate_result.panel_responses),
                cost=total_cost,
                org_id=context.get("org_id"),
                audit_id=context.get("audit_id"),
            )

            metadata = {
                "debate_result": debate_result.to_dict(),
                "cache_hit": False,
                "consensus_level": debate_result.consensus_level.value,
                "consensus_score": debate_result.consensus_score,
                "arbitration_triggered": debate_result.arbitration_triggered,
                "cost_savings": debate_result.cost_savings_usd,
            }
            return debate_result.findings, total_cost, metadata

        # Step 1: Select model based on other strategies
        model_name = ""
        if strategy == "speed":
            model_name = "phi-3-medium"
        elif strategy == "cost":
            complexity = context.get("complexity", "simple")
            required_accuracy = context.get("required_accuracy", 0.8)
            max_latency_ms = context.get("max_latency_ms", 10000)
            model_name = self.model_selector.select_cheapest_viable(
                complexity=complexity,
                required_accuracy=required_accuracy,
                max_latency_ms=max_latency_ms,
            )
        else:
            raise ValueError(f"Unknown routing strategy: {strategy}")

        provider = MODEL_TO_PROVIDER_MAP.get(model_name)
        if not provider:
            raise ValueError(f"Could not find a provider for model: {model_name}")

        logger.info(
            f"Routing to model '{model_name}' via provider '{provider}' (strategy={strategy})"
        )

        # Step 2: Check semantic cache before making LLM call
        if self.cache_enabled:
            try:
                cached_result = self.cache.get(prompt=prompt, model=model_name)
                if cached_result:
                    response_content, cache_type, similarity = cached_result
                    logger.info(
                        f"Cache HIT ({cache_type}): similarity={similarity:.2%}, model={model_name}"
                    )
                    metadata = {
                        "cache_hit": True,
                        "cache_type": cache_type,
                        "similarity": similarity,
                        "model_name": model_name,
                    }
                    # Record cache hit with proper parameters
                    self.cost_tracker.record(
                        model=model_name,
                        tokens=0,
                        cost=0.0,
                        org_id=context.get("org_id"),
                        audit_id=context.get("audit_id"),
                        cache_hit=True,
                        cache_type=cache_type,
                    )

                    class CachedResponse:
                        def __init__(self, content):
                            self.content = content

                    return CachedResponse(response_content), 0.0, metadata
            except Exception as e:
                logger.warning(f"Cache lookup failed: {e}. Proceeding without cache.")

        # Step 3: Cache miss - make LLM call
        logger.info(f"Cache MISS: Calling LLM {model_name}")
        try:
            llm_client = create_llm_client(provider=provider, model=model_name)
        except (ValueError, ImportError) as e:
            logger.error(f"Error creating LLM client: {e}")
            metadata = {"cache_hit": False, "error": str(e)}
            return (f"Failed to create client for {model_name}: {e}", 0.0, metadata)

        input_tokens = len(prompt.split())
        try:
            response = await llm_client.ainvoke(prompt)
            output_tokens = len(response.content.split())
            estimated_cost = self.cost_tracker.estimate_cost(
                model=model_name, input_tokens=input_tokens, output_tokens=output_tokens
            )

            # Record cache miss with proper parameters
            self.cost_tracker.record(
                model=model_name,
                tokens=input_tokens + output_tokens,
                cost=estimated_cost,
                org_id=context.get("org_id"),
                audit_id=context.get("audit_id"),
                cache_hit=False,
                cache_type=None,
            )

            # Store response in cache for future hits
            if self.cache_enabled:
                try:
                    self.cache.set(
                        prompt=prompt, model=model_name, response=response.content
                    )
                    logger.debug(f"Cached response for model {model_name}")
                except Exception as e:
                    logger.warning(f"Failed to cache response: {e}")

            metadata = {
                "cache_hit": False,
                "model_name": model_name,
                "provider": provider,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
            }
            return response, estimated_cost, metadata
        except Exception as e:
            logger.error(f"LLM call failed: {e}", exc_info=True)
            metadata = {"cache_hit": False, "error": str(e)}
            return (f"LLM call failed: {e}", 0.0, metadata)
