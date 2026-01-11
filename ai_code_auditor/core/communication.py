"""
Inter-Agent Communication System
Enables agents to collaborate, share information, and coordinate tasks
"""

import asyncio
import logging
import uuid
from collections import defaultdict, deque
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


class MessageType(Enum):
    """Types of messages agents can exchange"""

    REQUEST = "request"
    RESPONSE = "response"
    BROADCAST = "broadcast"
    NOTIFICATION = "notification"
    COLLABORATION_REQUEST = "collaboration_request"
    COLLABORATION_RESPONSE = "collaboration_response"
    KNOWLEDGE_SHARE = "knowledge_share"
    FEEDBACK = "feedback"
    TASK_ASSIGNMENT = "task_assignment"
    RESULT_SHARE = "result_share"


class Priority(Enum):
    """Message priority levels"""

    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class AgentMessage:
    """Message structure for inter-agent communication"""

    message_id: str
    sender_id: str
    receiver_id: Optional[str]  # None for broadcast messages
    message_type: MessageType
    priority: Priority
    payload: Dict[str, Any]
    timestamp: datetime
    expires_at: Optional[datetime] = None
    requires_response: bool = False
    conversation_id: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3


@dataclass
class CollaborationSession:
    """Represents a collaboration session between multiple agents"""

    session_id: str
    participants: List[str]
    coordinator: str
    task_description: str
    status: str  # "active", "completed", "failed"
    created_at: datetime
    updated_at: datetime
    shared_workspace: Dict[str, Any]
    results: Dict[str, Any]


@dataclass
class AgentCapability:
    """Describes what an agent can do"""

    agent_id: str
    capabilities: List[str]
    specializations: List[str]
    current_load: float  # 0.0 to 1.0
    availability: bool
    performance_metrics: Dict[str, float]


class MessageBus:
    """Central message bus for agent communication"""

    def __init__(self):
        self.subscribers: Dict[str, Dict[MessageType, List[Callable]]] = defaultdict(
            lambda: defaultdict(list)
        )
        self.message_queue: Dict[str, deque] = defaultdict(deque)
        self.message_history: deque = deque(maxlen=10000)
        self.pending_responses: Dict[str, asyncio.Future] = {}
        self.rate_limits: Dict[str, Dict[str, datetime]] = defaultdict(dict)
        self.lock = asyncio.Lock()

    async def subscribe(
        self, agent_id: str, message_types: List[MessageType], handler: Callable
    ):
        """Subscribe an agent to specific message types"""
        async with self.lock:
            for msg_type in message_types:
                self.subscribers[agent_id][msg_type].append(handler)
            logger.info(
                f"Agent {agent_id} subscribed to {[mt.value for mt in message_types]}"
            )

    async def unsubscribe(self, agent_id: str, message_types: List[MessageType] = None):
        """Unsubscribe an agent from message types"""
        async with self.lock:
            if message_types is None:
                # Unsubscribe from all
                if agent_id in self.subscribers:
                    del self.subscribers[agent_id]
            else:
                for msg_type in message_types:
                    if (
                        agent_id in self.subscribers
                        and msg_type in self.subscribers[agent_id]
                    ):
                        del self.subscribers[agent_id][msg_type]

    async def publish(self, message: AgentMessage) -> bool:
        """Publish a message to the bus"""
        # Check rate limits
        if not await self._check_rate_limit(message.sender_id, message.message_type):
            logger.warning(f"Rate limit exceeded for {message.sender_id}")
            return False

        # Add to history
        self.message_history.append(message)

        # Handle different message types
        if message.receiver_id:
            # Direct message
            await self._deliver_direct_message(message)
        else:
            # Broadcast message
            await self._deliver_broadcast_message(message)

        logger.debug(f"Published message {message.message_id} from {message.sender_id}")
        return True

    async def request_response(
        self, message: AgentMessage, timeout: float = 30.0
    ) -> Optional[AgentMessage]:
        """Send a message and wait for response"""
        message.requires_response = True

        # Create future for response
        response_future = asyncio.Future()
        self.pending_responses[message.message_id] = response_future

        # Publish message
        if await self.publish(message):
            try:
                # Wait for response with timeout
                response = await asyncio.wait_for(response_future, timeout=timeout)
                return response
            except asyncio.TimeoutError:
                logger.warning(f"Request {message.message_id} timed out")
                return None
            finally:
                # Clean up
                if message.message_id in self.pending_responses:
                    del self.pending_responses[message.message_id]

        return None

    async def send_response(
        self, original_message: AgentMessage, response_payload: Dict[str, Any]
    ):
        """Send a response to a request message"""
        response_message = AgentMessage(
            message_id=str(uuid.uuid4()),
            sender_id=original_message.receiver_id,
            receiver_id=original_message.sender_id,
            message_type=MessageType.RESPONSE,
            priority=original_message.priority,
            payload=response_payload,
            timestamp=datetime.now(),
            conversation_id=original_message.conversation_id
            or original_message.message_id,
        )

        await self.publish(response_message)

        # Complete the pending response future
        if original_message.message_id in self.pending_responses:
            future = self.pending_responses[original_message.message_id]
            if not future.done():
                future.set_result(response_message)

    async def _deliver_direct_message(self, message: AgentMessage):
        """Deliver message to specific agent"""
        receiver_id = message.receiver_id
        if receiver_id in self.subscribers:
            handlers = self.subscribers[receiver_id].get(message.message_type, [])
            for handler in handlers:
                try:
                    await handler(message)
                except Exception as e:
                    logger.error(f"Error in message handler for {receiver_id}: {e}")

    async def _deliver_broadcast_message(self, message: AgentMessage):
        """Deliver message to all subscribed agents"""
        for agent_id, subscriptions in self.subscribers.items():
            if agent_id != message.sender_id:  # Don't send to sender
                handlers = subscriptions.get(message.message_type, [])
                for handler in handlers:
                    try:
                        await handler(message)
                    except Exception as e:
                        logger.error(f"Error in broadcast handler for {agent_id}: {e}")

    async def _check_rate_limit(self, agent_id: str, message_type: MessageType) -> bool:
        """Check if agent is within rate limits"""
        now = datetime.now()
        key = f"{agent_id}_{message_type.value}"

        if key in self.rate_limits:
            last_message = self.rate_limits[agent_id].get(key)
            if (
                last_message and (now - last_message).total_seconds() < 1.0
            ):  # 1 message per second limit
                return False

        self.rate_limits[agent_id][key] = now
        return True

    async def get_message_statistics(self) -> Dict[str, Any]:
        """Get message bus statistics"""
        stats = {
            "total_messages": len(self.message_history),
            "active_subscribers": len(self.subscribers),
            "pending_responses": len(self.pending_responses),
            "message_types_distribution": defaultdict(int),
        }

        for message in self.message_history:
            stats["message_types_distribution"][message.message_type.value] += 1

        return stats


class SharedWorkspace:
    """Shared workspace for agent collaboration"""

    def __init__(self):
        self.data: Dict[str, Any] = {}
        self.access_log: List[Dict[str, Any]] = []
        self.locks: Dict[str, asyncio.Lock] = {}
        self.main_lock = asyncio.Lock()

    async def put(self, key: str, value: Any, agent_id: str):
        """Store data in shared workspace"""
        async with self.main_lock:
            if key not in self.locks:
                self.locks[key] = asyncio.Lock()

        async with self.locks[key]:
            self.data[key] = value
            self.access_log.append(
                {
                    "action": "put",
                    "key": key,
                    "agent_id": agent_id,
                    "timestamp": datetime.now(),
                    "value_type": type(value).__name__,
                }
            )

    async def get(self, key: str, agent_id: str) -> Any:
        """Retrieve data from shared workspace"""
        async with self.main_lock:
            value = self.data.get(key)
            self.access_log.append(
                {
                    "action": "get",
                    "key": key,
                    "agent_id": agent_id,
                    "timestamp": datetime.now(),
                    "found": value is not None,
                }
            )
            return value

    async def update(self, key: str, updater: Callable, agent_id: str):
        """Atomically update data in shared workspace"""
        async with self.main_lock:
            if key not in self.locks:
                self.locks[key] = asyncio.Lock()

        async with self.locks[key]:
            current_value = self.data.get(key)
            new_value = updater(current_value)
            self.data[key] = new_value

            self.access_log.append(
                {
                    "action": "update",
                    "key": key,
                    "agent_id": agent_id,
                    "timestamp": datetime.now(),
                }
            )

    async def list_keys(self) -> List[str]:
        """List all keys in workspace"""
        return list(self.data.keys())

    async def get_access_log(self, agent_id: str = None) -> List[Dict[str, Any]]:
        """Get access log, optionally filtered by agent"""
        if agent_id:
            return [entry for entry in self.access_log if entry["agent_id"] == agent_id]
        return self.access_log.copy()


class CollaborationManager:
    """Manages multi-agent collaboration sessions"""

    def __init__(self, message_bus: MessageBus):
        self.message_bus = message_bus
        self.active_sessions: Dict[str, CollaborationSession] = {}
        self.agent_capabilities: Dict[str, AgentCapability] = {}
        self.shared_workspaces: Dict[str, SharedWorkspace] = {}

    async def register_agent_capabilities(self, capability: AgentCapability):
        """Register agent capabilities for collaboration"""
        self.agent_capabilities[capability.agent_id] = capability
        logger.info(f"Registered capabilities for agent {capability.agent_id}")

    async def find_capable_agents(
        self, required_capabilities: List[str], exclude: List[str] = None
    ) -> List[str]:
        """Find agents with required capabilities"""
        exclude = exclude or []
        capable_agents = []

        for agent_id, capability in self.agent_capabilities.items():
            if agent_id in exclude:
                continue

            if capability.availability and capability.current_load < 0.8:
                if all(cap in capability.capabilities for cap in required_capabilities):
                    capable_agents.append(agent_id)

        # Sort by performance and load
        capable_agents.sort(
            key=lambda aid: (
                -self.agent_capabilities[aid].performance_metrics.get(
                    "success_rate", 0.5
                ),
                self.agent_capabilities[aid].current_load,
            )
        )

        return capable_agents

    async def create_collaboration_session(
        self,
        coordinator_id: str,
        task_description: str,
        required_capabilities: List[str],
        max_participants: int = 5,
    ) -> Optional[str]:
        """Create a new collaboration session"""

        # Find capable agents
        capable_agents = await self.find_capable_agents(
            required_capabilities, exclude=[coordinator_id]
        )
        participants = [coordinator_id] + capable_agents[: max_participants - 1]

        if len(participants) < 2:
            logger.warning("Not enough capable agents for collaboration")
            return None

        session_id = str(uuid.uuid4())
        session = CollaborationSession(
            session_id=session_id,
            participants=participants,
            coordinator=coordinator_id,
            task_description=task_description,
            status="active",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            shared_workspace={},
            results={},
        )

        self.active_sessions[session_id] = session
        self.shared_workspaces[session_id] = SharedWorkspace()

        # Notify participants
        for participant in participants:
            if participant != coordinator_id:
                invite_message = AgentMessage(
                    message_id=str(uuid.uuid4()),
                    sender_id=coordinator_id,
                    receiver_id=participant,
                    message_type=MessageType.COLLABORATION_REQUEST,
                    priority=Priority.HIGH,
                    payload={
                        "session_id": session_id,
                        "task_description": task_description,
                        "participants": participants,
                        "coordinator": coordinator_id,
                    },
                    timestamp=datetime.now(),
                    requires_response=True,
                )

                await self.message_bus.publish(invite_message)

        logger.info(
            f"Created collaboration session {session_id} with {len(participants)} participants"
        )
        return session_id

    async def join_session(self, session_id: str, agent_id: str) -> bool:
        """Agent joins a collaboration session"""
        if session_id not in self.active_sessions:
            return False

        session = self.active_sessions[session_id]
        if agent_id not in session.participants:
            return False

        # Send confirmation to coordinator
        confirmation = AgentMessage(
            message_id=str(uuid.uuid4()),
            sender_id=agent_id,
            receiver_id=session.coordinator,
            message_type=MessageType.COLLABORATION_RESPONSE,
            priority=Priority.MEDIUM,
            payload={
                "session_id": session_id,
                "status": "joined",
                "agent_capabilities": asdict(self.agent_capabilities.get(agent_id, {})),
            },
            timestamp=datetime.now(),
        )

        await self.message_bus.publish(confirmation)
        return True

    async def share_result(
        self, session_id: str, agent_id: str, result_key: str, result_data: Any
    ):
        """Share result within collaboration session"""
        if session_id not in self.active_sessions:
            return False

        session = self.active_sessions[session_id]
        if agent_id not in session.participants:
            return False

        # Store in shared workspace
        workspace = self.shared_workspaces[session_id]
        await workspace.put(result_key, result_data, agent_id)

        # Notify other participants
        for participant in session.participants:
            if participant != agent_id:
                notification = AgentMessage(
                    message_id=str(uuid.uuid4()),
                    sender_id=agent_id,
                    receiver_id=participant,
                    message_type=MessageType.RESULT_SHARE,
                    priority=Priority.MEDIUM,
                    payload={
                        "session_id": session_id,
                        "result_key": result_key,
                        "shared_by": agent_id,
                        "result_summary": str(result_data)[:200],  # Brief summary
                    },
                    timestamp=datetime.now(),
                )

                await self.message_bus.publish(notification)

        return True

    async def complete_session(
        self, session_id: str, coordinator_id: str, final_results: Dict[str, Any]
    ):
        """Complete a collaboration session"""
        if session_id not in self.active_sessions:
            return False

        session = self.active_sessions[session_id]
        if session.coordinator != coordinator_id:
            return False

        session.status = "completed"
        session.results = final_results
        session.updated_at = datetime.now()

        # Notify all participants
        for participant in session.participants:
            completion_message = AgentMessage(
                message_id=str(uuid.uuid4()),
                sender_id=coordinator_id,
                receiver_id=participant,
                message_type=MessageType.NOTIFICATION,
                priority=Priority.MEDIUM,
                payload={
                    "session_id": session_id,
                    "status": "completed",
                    "final_results": final_results,
                },
                timestamp=datetime.now(),
            )

            await self.message_bus.publish(completion_message)

        logger.info(f"Completed collaboration session {session_id}")
        return True

    async def get_session_status(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get status of collaboration session"""
        if session_id not in self.active_sessions:
            return None

        session = self.active_sessions[session_id]
        workspace = self.shared_workspaces[session_id]

        return {
            "session_id": session_id,
            "status": session.status,
            "participants": session.participants,
            "coordinator": session.coordinator,
            "task_description": session.task_description,
            "created_at": session.created_at.isoformat(),
            "updated_at": session.updated_at.isoformat(),
            "shared_data_keys": await workspace.list_keys(),
            "results": session.results,
        }

    async def cleanup_old_sessions(self, max_age_hours: int = 24):
        """Clean up old completed sessions"""
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
        sessions_to_remove = []

        for session_id, session in self.active_sessions.items():
            if session.status == "completed" and session.updated_at < cutoff_time:
                sessions_to_remove.append(session_id)

        for session_id in sessions_to_remove:
            del self.active_sessions[session_id]
            if session_id in self.shared_workspaces:
                del self.shared_workspaces[session_id]

        logger.info(f"Cleaned up {len(sessions_to_remove)} old collaboration sessions")


class AgentCommunicationInterface:
    """High-level interface for agent communication"""

    def __init__(
        self,
        agent_id: str,
        message_bus: MessageBus,
        collaboration_manager: CollaborationManager,
    ):
        self.agent_id = agent_id
        self.message_bus = message_bus
        self.collaboration_manager = collaboration_manager
        self.message_handlers: Dict[MessageType, Callable] = {}

    async def initialize(self):
        """Initialize communication interface"""
        # Subscribe to all message types
        await self.message_bus.subscribe(
            self.agent_id, list(MessageType), self._handle_message
        )

    async def send_message(
        self,
        receiver_id: str,
        message_type: MessageType,
        payload: Dict[str, Any],
        priority: Priority = Priority.MEDIUM,
        requires_response: bool = False,
    ) -> Optional[AgentMessage]:
        """Send a message to another agent"""
        message = AgentMessage(
            message_id=str(uuid.uuid4()),
            sender_id=self.agent_id,
            receiver_id=receiver_id,
            message_type=message_type,
            priority=priority,
            payload=payload,
            timestamp=datetime.now(),
            requires_response=requires_response,
        )

        if requires_response:
            return await self.message_bus.request_response(message)
        else:
            await self.message_bus.publish(message)
            return None

    async def broadcast_message(
        self,
        message_type: MessageType,
        payload: Dict[str, Any],
        priority: Priority = Priority.MEDIUM,
    ):
        """Broadcast a message to all agents"""
        message = AgentMessage(
            message_id=str(uuid.uuid4()),
            sender_id=self.agent_id,
            receiver_id=None,  # Broadcast
            message_type=message_type,
            priority=priority,
            payload=payload,
            timestamp=datetime.now(),
        )

        await self.message_bus.publish(message)

    async def register_handler(self, message_type: MessageType, handler: Callable):
        """Register a handler for specific message type"""
        self.message_handlers[message_type] = handler

    async def _handle_message(self, message: AgentMessage):
        """Internal message handler"""
        if message.message_type in self.message_handlers:
            handler = self.message_handlers[message.message_type]
            await handler(message)

        # Send response if required
        if message.requires_response and message.message_type == MessageType.REQUEST:
            # Default response
            await self.message_bus.send_response(
                message, {"status": "received", "agent_id": self.agent_id}
            )

    async def request_collaboration(
        self, task_description: str, required_capabilities: List[str]
    ) -> Optional[str]:
        """Request collaboration with other agents"""
        return await self.collaboration_manager.create_collaboration_session(
            coordinator_id=self.agent_id,
            task_description=task_description,
            required_capabilities=required_capabilities,
        )

    async def share_knowledge(
        self, knowledge_key: str, knowledge_data: Any, target_agents: List[str] = None
    ):
        """Share knowledge with other agents"""
        if target_agents:
            for agent_id in target_agents:
                await self.send_message(
                    receiver_id=agent_id,
                    message_type=MessageType.KNOWLEDGE_SHARE,
                    payload={
                        "knowledge_key": knowledge_key,
                        "knowledge_data": knowledge_data,
                        "shared_by": self.agent_id,
                    },
                )
        else:
            await self.broadcast_message(
                message_type=MessageType.KNOWLEDGE_SHARE,
                payload={
                    "knowledge_key": knowledge_key,
                    "knowledge_data": knowledge_data,
                    "shared_by": self.agent_id,
                },
            )

    async def get_collaboration_opportunities(self) -> List[Dict[str, Any]]:
        """Get available collaboration opportunities"""
        # This would query the collaboration manager for open sessions
        opportunities = []
        for session_id, session in self.collaboration_manager.active_sessions.items():
            if (
                session.status == "active"
                and self.agent_id not in session.participants
                and len(session.participants) < 5
            ):  # Max participants
                opportunities.append(
                    {
                        "session_id": session_id,
                        "task_description": session.task_description,
                        "coordinator": session.coordinator,
                        "current_participants": len(session.participants),
                    }
                )

        return opportunities
