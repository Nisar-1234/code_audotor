"""
Test script to demonstrate semantic cache integration with LLM Router.

This script shows:
1. First request (cache miss) - calls LLM and stores in cache
2. Second identical request (exact cache hit) - retrieves from cache, no LLM call
3. Third similar request (semantic cache hit) - finds similar cached result
4. Cost savings and performance improvements from caching

Expected output:
- First call: ~3-5 seconds, full LLM cost
- Second call: <0.1 seconds, $0.00 cost (exact hit)
- Third call: <0.5 seconds, $0.00 cost (semantic hit, ~90% similarity)
"""

import asyncio
import sys
import time
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent))

import logging

from ai_code_auditor.core.llm_router import LLMRouter

# Configure logging to show cache operations
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)


async def test_cache_integration():
    """Test semantic cache integration with LLM router."""

    print("=" * 80)
    print("SEMANTIC CACHE INTEGRATION TEST")
    print("=" * 80)
    print()

    # Initialize router with caching enabled
    print("Initializing LLM Router with semantic caching...")
    router = LLMRouter(enable_cache=True)
    print(f"✓ Cache enabled: {router.cache_enabled}")
    print()

    # Test context with org_id for budget tracking
    context = {
        "org_id": "test_org",
        "audit_id": "test_audit_001",
        "complexity": "simple",
        "required_accuracy": 0.8,
        "max_latency_ms": 5000,
    }

    # Test prompt
    prompt = "Analyze this Python code for security vulnerabilities: def process_user_input(data): eval(data)"

    # Test 1: Cache MISS (first request)
    print("=" * 80)
    print("TEST 1: First request (CACHE MISS)")
    print("=" * 80)
    start = time.time()
    try:
        response1, cost1, metadata1 = await router.route(
            prompt=prompt, strategy="cost", context=context
        )
        elapsed1 = time.time() - start

        print("✓ Response received")
        print(f"  • Time: {elapsed1:.2f}s")
        print(f"  • Cost: ${cost1:.6f}")
        print(f"  • Cache hit: {metadata1.get('cache_hit', False)}")
        print(f"  • Model: {metadata1.get('model_name', 'unknown')}")
        print()
    except Exception as e:
        print(f"✗ Error: {e}")
        return

    # Test 2: Cache HIT - Exact match
    print("=" * 80)
    print("TEST 2: Identical request (EXACT CACHE HIT expected)")
    print("=" * 80)
    start = time.time()
    try:
        response2, cost2, metadata2 = await router.route(
            prompt=prompt, strategy="cost", context=context  # Same exact prompt
        )
        elapsed2 = time.time() - start

        print("✓ Response received")
        print(f"  • Time: {elapsed2:.2f}s (speedup: {elapsed1/elapsed2:.1f}x)")
        print(f"  • Cost: ${cost2:.6f} (savings: ${cost1-cost2:.6f})")
        print(f"  • Cache hit: {metadata2.get('cache_hit', False)}")
        print(f"  • Cache type: {metadata2.get('cache_type', 'N/A')}")
        print(f"  • Similarity: {metadata2.get('similarity', 0.0):.1%}")
        print()
    except Exception as e:
        print(f"✗ Error: {e}")
        return

    # Test 3: Cache HIT - Semantic match
    print("=" * 80)
    print("TEST 3: Similar request (SEMANTIC CACHE HIT expected)")
    print("=" * 80)
    # Similar prompt with slightly different wording
    similar_prompt = "Check this Python function for security issues: def process_user_input(data): eval(data)"

    start = time.time()
    try:
        response3, cost3, metadata3 = await router.route(
            prompt=similar_prompt,  # Similar but not identical
            strategy="cost",
            context=context,
        )
        elapsed3 = time.time() - start

        print("✓ Response received")
        print(f"  • Time: {elapsed3:.2f}s")
        print(f"  • Cost: ${cost3:.6f}")
        print(f"  • Cache hit: {metadata3.get('cache_hit', False)}")
        print(f"  • Cache type: {metadata3.get('cache_type', 'N/A')}")
        print(f"  • Similarity: {metadata3.get('similarity', 0.0):.1%}")
        print()
    except Exception as e:
        print(f"✗ Error: {e}")
        return

    # Display cost tracker summary
    print("=" * 80)
    print("COST TRACKER SUMMARY")
    print("=" * 80)
    summary = router.cost_tracker.get_session_summary()

    total_cost = 0.0
    total_requests = 0
    total_cache_hits = 0

    for model, stats in summary.items():
        print(f"Model: {model}")
        print(f"  • Requests: {stats['requests']}")
        print(f"  • Cache hits: {stats['cache_hits']}")
        print(f"  • Cache hit rate: {stats['cache_hits'] / stats['requests']:.1%}")
        print(f"  • Total cost: ${stats['cost']:.6f}")
        print(f"  • Total tokens: {stats['tokens']}")
        print()

        total_cost += stats["cost"]
        total_requests += stats["requests"]
        total_cache_hits += stats["cache_hits"]

    print("Overall Statistics:")
    print(f"  • Total requests: {total_requests}")
    print(f"  • Total cache hits: {total_cache_hits}")
    print(f"  • Overall cache hit rate: {total_cache_hits / total_requests:.1%}")
    print(f"  • Total cost: ${total_cost:.6f}")
    print()

    # Cache statistics
    if router.cache_enabled:
        print("=" * 80)
        print("CACHE STATISTICS")
        print("=" * 80)
        cache_stats = router.cache.get_stats()
        print(f"Total requests: {cache_stats.total_requests}")
        print(f"Exact hits: {cache_stats.exact_hits}")
        print(f"Semantic hits: {cache_stats.semantic_hits}")
        print(f"Misses: {cache_stats.misses}")
        print(f"Overall hit rate: {cache_stats.hit_rate():.1%}")
        print(f"Exact hit rate: {cache_stats.exact_hit_rate():.1%}")
        print(f"Semantic hit rate: {cache_stats.semantic_hit_rate():.1%}")
        print(f"Average semantic similarity: {cache_stats.avg_similarity:.1%}")
        print(f"Cache size: {cache_stats.cache_size} entries")
        print()

    # Cost savings calculation
    print("=" * 80)
    print("COST SAVINGS ANALYSIS")
    print("=" * 80)
    potential_cost_without_cache = cost1 * 3  # If all 3 requests hit LLM
    actual_cost_with_cache = total_cost
    savings = potential_cost_without_cache - actual_cost_with_cache
    savings_pct = (
        (savings / potential_cost_without_cache * 100)
        if potential_cost_without_cache > 0
        else 0
    )

    print(f"Potential cost (no cache): ${potential_cost_without_cache:.6f}")
    print(f"Actual cost (with cache): ${actual_cost_with_cache:.6f}")
    print(f"Cost savings: ${savings:.6f} ({savings_pct:.1f}%)")
    print()

    print("=" * 80)
    print("✓ SEMANTIC CACHE INTEGRATION TEST COMPLETED")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(test_cache_integration())
