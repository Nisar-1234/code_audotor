"""
Advanced Memory System for AI Agents
Supports short-term, long-term, episodic, and semantic memory
"""

import asyncio
import json
import logging
import pickle
import sqlite3
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class MemoryItem:
    """Base memory item structure"""

    key: str
    value: Any
    timestamp: datetime
    context: Dict[str, Any]
    importance: float = 1.0
    access_count: int = 0
    last_accessed: Optional[datetime] = None


@dataclass
class CodePattern:
    """Code pattern memory item"""

    pattern_id: str
    code_snippet: str
    issue_type: str
    severity: str
    frequency: int
    success_rate: float
    fix_suggestions: List[str]
    related_patterns: List[str]


@dataclass
class LearningEpisode:
    """Learning episode for episodic memory"""

    episode_id: str
    task_type: str
    inputs: Dict[str, Any]
    outputs: Dict[str, Any]
    feedback: Optional[Dict[str, Any]]
    success: bool
    learned_patterns: List[str]
    timestamp: datetime


class InMemoryStore:
    """High-speed in-memory storage for short-term memory"""

    def __init__(self, max_size: int = 10000):
        self.max_size = max_size
        self.data: Dict[str, MemoryItem] = {}
        self.access_order = deque(maxlen=max_size)
        self.lock = asyncio.Lock()

    async def store(
        self,
        key: str,
        value: Any,
        context: Dict[str, Any] = None,
        importance: float = 1.0,
    ):
        async with self.lock:
            if len(self.data) >= self.max_size:
                # Remove least recently used item
                oldest_key = self.access_order.popleft()
                if oldest_key in self.data:
                    del self.data[oldest_key]

            memory_item = MemoryItem(
                key=key,
                value=value,
                timestamp=datetime.now(),
                context=context or {},
                importance=importance,
            )

            self.data[key] = memory_item
            self.access_order.append(key)

    async def retrieve(self, key: str) -> Optional[MemoryItem]:
        async with self.lock:
            if key in self.data:
                item = self.data[key]
                item.access_count += 1
                item.last_accessed = datetime.now()

                # Move to end of access order
                if key in self.access_order:
                    self.access_order.remove(key)
                self.access_order.append(key)

                return item
            return None

    async def search(self, query: str, limit: int = 10) -> List[MemoryItem]:
        async with self.lock:
            results = []
            for item in self.data.values():
                # Simple text matching - can be enhanced with embeddings
                if (
                    query.lower() in str(item.value).lower()
                    or query.lower() in str(item.context).lower()
                ):
                    results.append(item)

            # Sort by importance and recency
            results.sort(key=lambda x: (x.importance, x.timestamp), reverse=True)
            return results[:limit]


class PersistentStore:
    """SQLite-based persistent storage for long-term memory"""

    def __init__(self, db_path: str = "memory.db"):
        self.db_path = db_path
        self.init_database()

    def init_database(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_items (
                    key TEXT PRIMARY KEY,
                    value BLOB,
                    timestamp TEXT,
                    context TEXT,
                    importance REAL,
                    access_count INTEGER,
                    last_accessed TEXT
                )
            """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS code_patterns (
                    pattern_id TEXT PRIMARY KEY,
                    code_snippet TEXT,
                    issue_type TEXT,
                    severity TEXT,
                    frequency INTEGER,
                    success_rate REAL,
                    fix_suggestions TEXT,
                    related_patterns TEXT,
                    created_at TEXT
                )
            """
            )

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS learning_episodes (
                    episode_id TEXT PRIMARY KEY,
                    task_type TEXT,
                    inputs TEXT,
                    outputs TEXT,
                    feedback TEXT,
                    success BOOLEAN,
                    learned_patterns TEXT,
                    timestamp TEXT
                )
            """
            )

    async def store(
        self,
        key: str,
        value: Any,
        context: Dict[str, Any] = None,
        importance: float = 1.0,
    ):
        memory_item = MemoryItem(
            key=key,
            value=value,
            timestamp=datetime.now(),
            context=context or {},
            importance=importance,
        )

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO memory_items
                (key, value, timestamp, context, importance, access_count, last_accessed)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    key,
                    pickle.dumps(value),
                    memory_item.timestamp.isoformat(),
                    json.dumps(context or {}),
                    importance,
                    0,
                    None,
                ),
            )

    async def retrieve(self, key: str) -> Optional[MemoryItem]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                SELECT key, value, timestamp, context, importance, access_count, last_accessed
                FROM memory_items WHERE key = ?
            """,
                (key,),
            )

            row = cursor.fetchone()
            if row:
                # Update access statistics
                conn.execute(
                    """
                    UPDATE memory_items
                    SET access_count = access_count + 1, last_accessed = ?
                    WHERE key = ?
                """,
                    (datetime.now().isoformat(), key),
                )

                return MemoryItem(
                    key=row[0],
                    value=pickle.loads(row[1]),
                    timestamp=datetime.fromisoformat(row[2]),
                    context=json.loads(row[3]),
                    importance=row[4],
                    access_count=row[5] + 1,
                    last_accessed=datetime.now(),
                )
            return None

    async def store_code_pattern(self, pattern: CodePattern):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO code_patterns
                (pattern_id, code_snippet, issue_type, severity, frequency,
                 success_rate, fix_suggestions, related_patterns, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    pattern.pattern_id,
                    pattern.code_snippet,
                    pattern.issue_type,
                    pattern.severity,
                    pattern.frequency,
                    pattern.success_rate,
                    json.dumps(pattern.fix_suggestions),
                    json.dumps(pattern.related_patterns),
                    datetime.now().isoformat(),
                ),
            )

    async def get_similar_patterns(
        self, issue_type: str, severity: str = None
    ) -> List[CodePattern]:
        with sqlite3.connect(self.db_path) as conn:
            query = "SELECT * FROM code_patterns WHERE issue_type = ?"
            params = [issue_type]

            if severity:
                query += " AND severity = ?"
                params.append(severity)

            query += " ORDER BY frequency DESC, success_rate DESC LIMIT 10"

            cursor = conn.execute(query, params)
            patterns = []

            for row in cursor.fetchall():
                pattern = CodePattern(
                    pattern_id=row[0],
                    code_snippet=row[1],
                    issue_type=row[2],
                    severity=row[3],
                    frequency=row[4],
                    success_rate=row[5],
                    fix_suggestions=json.loads(row[6]),
                    related_patterns=json.loads(row[7]),
                )
                patterns.append(pattern)

            return patterns


class EventStore:
    """Event-based storage for episodic memory"""

    def __init__(self, max_episodes: int = 1000):
        self.max_episodes = max_episodes
        self.episodes: deque = deque(maxlen=max_episodes)
        self.episode_index: Dict[str, LearningEpisode] = {}

    async def record_episode(self, episode: LearningEpisode):
        if len(self.episodes) >= self.max_episodes:
            # Remove oldest episode
            oldest = self.episodes.popleft()
            if oldest.episode_id in self.episode_index:
                del self.episode_index[oldest.episode_id]

        self.episodes.append(episode)
        self.episode_index[episode.episode_id] = episode

    async def get_episodes_by_task(
        self, task_type: str, limit: int = 10
    ) -> List[LearningEpisode]:
        episodes = [ep for ep in self.episodes if ep.task_type == task_type]
        episodes.sort(key=lambda x: x.timestamp, reverse=True)
        return episodes[:limit]

    async def get_successful_episodes(
        self, task_type: str = None
    ) -> List[LearningEpisode]:
        episodes = [ep for ep in self.episodes if ep.success]
        if task_type:
            episodes = [ep for ep in episodes if ep.task_type == task_type]
        return episodes

    async def analyze_learning_trends(self) -> Dict[str, Any]:
        if not self.episodes:
            return {}

        task_success_rates = defaultdict(list)
        for episode in self.episodes:
            task_success_rates[episode.task_type].append(episode.success)

        trends = {}
        for task_type, successes in task_success_rates.items():
            success_rate = sum(successes) / len(successes)
            trends[task_type] = {
                "success_rate": success_rate,
                "total_episodes": len(successes),
                "recent_trend": sum(successes[-10:]) / min(10, len(successes))
                if successes
                else 0,
            }

        return trends


class VectorStore:
    """Vector storage for semantic memory using embeddings"""

    def __init__(self, embedding_dim: int = 768):
        self.embedding_dim = embedding_dim
        self.vectors: Dict[str, np.ndarray] = {}
        self.metadata: Dict[str, Dict[str, Any]] = {}
        self.index_dirty = True
        self.similarity_index = None

    async def store_embedding(
        self, key: str, embedding: np.ndarray, metadata: Dict[str, Any] = None
    ):
        self.vectors[key] = embedding
        self.metadata[key] = metadata or {}
        self.index_dirty = True

    async def find_similar(
        self, query_embedding: np.ndarray, top_k: int = 5, threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        if not self.vectors:
            return []

        similarities = []
        for key, vector in self.vectors.items():
            # Cosine similarity
            similarity = np.dot(query_embedding, vector) / (
                np.linalg.norm(query_embedding) * np.linalg.norm(vector)
            )
            if similarity >= threshold:
                similarities.append(
                    {
                        "key": key,
                        "similarity": similarity,
                        "metadata": self.metadata.get(key, {}),
                    }
                )

        similarities.sort(key=lambda x: x["similarity"], reverse=True)
        return similarities[:top_k]

    async def cluster_embeddings(self, n_clusters: int = 5) -> Dict[str, List[str]]:
        if len(self.vectors) < n_clusters:
            return {}

        try:
            from sklearn.cluster import KMeans

            keys = list(self.vectors.keys())
            embeddings = np.array([self.vectors[key] for key in keys])

            kmeans = KMeans(n_clusters=n_clusters, random_state=42)
            cluster_labels = kmeans.fit_predict(embeddings)

            clusters = defaultdict(list)
            for key, label in zip(keys, cluster_labels):
                clusters[f"cluster_{label}"].append(key)

            return dict(clusters)
        except ImportError:
            logger.warning("sklearn not available for clustering")
            return {}


class AgentMemorySystem:
    """Comprehensive memory system for AI agents"""

    def __init__(self, agent_id: str, config: Dict[str, Any] = None):
        self.agent_id = agent_id
        self.config = config or {}

        # Initialize different memory stores
        self.short_term = InMemoryStore(
            max_size=self.config.get("short_term_size", 1000)
        )
        self.long_term = PersistentStore(
            self.config.get("db_path", f"memory_{agent_id}.db")
        )
        self.episodic = EventStore(max_episodes=self.config.get("max_episodes", 1000))
        self.semantic = VectorStore(embedding_dim=self.config.get("embedding_dim", 768))

        # Memory consolidation settings
        self.consolidation_threshold = self.config.get("consolidation_threshold", 5)
        self.importance_decay_rate = self.config.get("importance_decay_rate", 0.95)

    async def remember(
        self,
        key: str,
        value: Any,
        memory_type: str = "short_term",
        context: Dict[str, Any] = None,
        importance: float = 1.0,
    ):
        """Store information in specified memory type"""
        if memory_type == "short_term":
            await self.short_term.store(key, value, context, importance)
        elif memory_type == "long_term":
            await self.long_term.store(key, value, context, importance)
        else:
            logger.warning(f"Unknown memory type: {memory_type}")

    async def recall(
        self, key: str, memory_type: str = "short_term"
    ) -> Optional[MemoryItem]:
        """Retrieve information from specified memory type"""
        if memory_type == "short_term":
            return await self.short_term.retrieve(key)
        elif memory_type == "long_term":
            return await self.long_term.retrieve(key)
        else:
            logger.warning(f"Unknown memory type: {memory_type}")
            return None

    async def search_memories(
        self, query: str, memory_types: List[str] = None
    ) -> Dict[str, List[MemoryItem]]:
        """Search across multiple memory types"""
        memory_types = memory_types or ["short_term", "long_term"]
        results = {}

        if "short_term" in memory_types:
            results["short_term"] = await self.short_term.search(query)

        # For long_term, we'd need to implement full-text search in SQLite
        # This is a simplified version
        if "long_term" in memory_types:
            results["long_term"] = []

        return results

    async def remember_code_pattern(
        self,
        code_snippet: str,
        issue_type: str,
        severity: str,
        fix_suggestions: List[str],
        context: Dict[str, Any] = None,
    ):
        """Remember a code pattern for future reference"""
        pattern_id = f"{self.agent_id}_{issue_type}_{hash(code_snippet) % 10000}"

        # Check if pattern already exists
        existing_patterns = await self.long_term.get_similar_patterns(
            issue_type, severity
        )

        frequency = 1
        success_rate = 0.5  # Default
        related_patterns = []

        for pattern in existing_patterns:
            if self._code_similarity(code_snippet, pattern.code_snippet) > 0.8:
                frequency = pattern.frequency + 1
                pattern_id = pattern.pattern_id
                related_patterns = pattern.related_patterns
                break

        pattern = CodePattern(
            pattern_id=pattern_id,
            code_snippet=code_snippet,
            issue_type=issue_type,
            severity=severity,
            frequency=frequency,
            success_rate=success_rate,
            fix_suggestions=fix_suggestions,
            related_patterns=related_patterns,
        )

        await self.long_term.store_code_pattern(pattern)

    async def record_learning_episode(
        self,
        task_type: str,
        inputs: Dict[str, Any],
        outputs: Dict[str, Any],
        success: bool,
        feedback: Dict[str, Any] = None,
    ):
        """Record a learning episode for episodic memory"""
        episode_id = f"{self.agent_id}_{task_type}_{datetime.now().timestamp()}"

        episode = LearningEpisode(
            episode_id=episode_id,
            task_type=task_type,
            inputs=inputs,
            outputs=outputs,
            feedback=feedback,
            success=success,
            learned_patterns=[],
            timestamp=datetime.now(),
        )

        await self.episodic.record_episode(episode)

    async def get_learning_insights(self) -> Dict[str, Any]:
        """Get insights from learning episodes"""
        trends = await self.episodic.analyze_learning_trends()
        successful_episodes = await self.episodic.get_successful_episodes()

        insights = {
            "learning_trends": trends,
            "total_episodes": len(self.episodic.episodes),
            "successful_episodes": len(successful_episodes),
            "agent_id": self.agent_id,
        }

        return insights

    async def consolidate_memories(self):
        """Consolidate frequently accessed short-term memories to long-term"""
        # Get frequently accessed items from short-term memory
        important_items = []
        for item in self.short_term.data.values():
            if (
                item.access_count >= self.consolidation_threshold
                and item.importance > 0.5
            ):
                important_items.append(item)

        # Move to long-term storage
        for item in important_items:
            await self.long_term.store(
                key=f"consolidated_{item.key}",
                value=item.value,
                context=item.context,
                importance=item.importance,
            )

        logger.info(
            f"Consolidated {len(important_items)} memories to long-term storage"
        )

    def _code_similarity(self, code1: str, code2: str) -> float:
        """Simple code similarity measure (can be enhanced with AST comparison)"""
        # Simple Jaccard similarity for now
        words1 = set(code1.split())
        words2 = set(code2.split())

        intersection = words1.intersection(words2)
        union = words1.union(words2)

        return len(intersection) / len(union) if union else 0.0

    async def get_memory_statistics(self) -> Dict[str, Any]:
        """Get comprehensive memory statistics"""
        stats = {
            "agent_id": self.agent_id,
            "short_term": {
                "total_items": len(self.short_term.data),
                "memory_usage": len(self.short_term.access_order),
            },
            "episodic": {
                "total_episodes": len(self.episodic.episodes),
                "learning_trends": await self.episodic.analyze_learning_trends(),
            },
            "semantic": {"total_embeddings": len(self.semantic.vectors)},
        }

        return stats

    async def cleanup_old_memories(self, days_threshold: int = 30):
        """Clean up old memories based on age and importance"""
        cutoff_date = datetime.now() - timedelta(days=days_threshold)

        # Clean up short-term memory
        keys_to_remove = []
        for key, item in self.short_term.data.items():
            if item.timestamp < cutoff_date and item.importance < 0.3:
                keys_to_remove.append(key)

        for key in keys_to_remove:
            del self.short_term.data[key]
            if key in self.short_term.access_order:
                self.short_term.access_order.remove(key)

        logger.info(f"Cleaned up {len(keys_to_remove)} old memories")
