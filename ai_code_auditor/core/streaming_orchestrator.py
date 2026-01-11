"""
Streaming Orchestrator with Real-time Capabilities
Handles real-time code analysis, WebSocket connections, and live updates
"""

import asyncio
import json
import logging
import uuid
from collections import deque
from dataclasses import asdict, dataclass
from datetime import datetime
from enum import Enum
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional

import websockets

from ..agents.base_agent import BaseAgent
from .communication import (
    AgentCommunicationInterface,
    CollaborationManager,
    MessageBus,
)
from .memory_system import AgentMemorySystem

logger = logging.getLogger(__name__)


class AnalysisStatus(Enum):
    """Status of real-time analysis"""

    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"
    STREAMING = "streaming"


@dataclass
class StreamingAnalysisRequest:
    """Request for streaming analysis"""

    request_id: str
    code_content: str
    analysis_type: str
    user_id: str
    timestamp: datetime
    options: Dict[str, Any]
    callback_url: Optional[str] = None


@dataclass
class StreamingResult:
    """Real-time analysis result"""

    request_id: str
    agent_id: str
    status: AnalysisStatus
    progress: float
    partial_results: Dict[str, Any]
    timestamp: datetime
    error_message: Optional[str] = None


@dataclass
class CodeChange:
    """Represents a code change event"""

    change_id: str
    file_path: str
    change_type: str  # "add", "modify", "delete"
    content: str
    line_start: int
    line_end: int
    timestamp: datetime
    user_id: str


class RealTimeAnalysisEngine:
    """Engine for real-time code analysis"""

    def __init__(self, agents: Dict[str, BaseAgent], memory_system: AgentMemorySystem):
        self.agents = agents
        self.memory_system = memory_system
        self.active_requests: Dict[str, StreamingAnalysisRequest] = {}
        self.result_streams: Dict[str, deque] = {}
        self.websocket_connections: Dict[str, websockets.WebSocketServerProtocol] = {}
        self.analysis_queue = asyncio.Queue()
        self.workers = []
        self.running = False

    async def start(self, num_workers: int = 3):
        """Start the real-time analysis engine"""
        self.running = True

        # Start worker tasks
        for i in range(num_workers):
            worker = asyncio.create_task(self._analysis_worker(f"worker_{i}"))
            self.workers.append(worker)

        logger.info(f"Started real-time analysis engine with {num_workers} workers")

    async def stop(self):
        """Stop the analysis engine"""
        self.running = False

        # Cancel all workers
        for worker in self.workers:
            worker.cancel()

        # Wait for workers to complete
        await asyncio.gather(*self.workers, return_exceptions=True)
        self.workers.clear()

        logger.info("Stopped real-time analysis engine")

    async def submit_streaming_request(self, request: StreamingAnalysisRequest) -> str:
        """Submit a request for streaming analysis"""
        self.active_requests[request.request_id] = request
        self.result_streams[request.request_id] = deque(maxlen=1000)

        await self.analysis_queue.put(request)
        logger.info(f"Submitted streaming request {request.request_id}")

        return request.request_id

    async def analyze_code_chunk(
        self, code_chunk: str, chunk_id: str, analysis_type: str = "quality"
    ) -> AsyncGenerator[StreamingResult, None]:
        """Analyze a chunk of code and yield streaming results"""
        request_id = f"chunk_{chunk_id}_{datetime.now().timestamp()}"

        try:
            # Select appropriate agent based on analysis type
            agent = self._select_agent(analysis_type)
            if not agent:
                yield StreamingResult(
                    request_id=request_id,
                    agent_id="orchestrator",
                    status=AnalysisStatus.ERROR,
                    progress=0.0,
                    partial_results={},
                    timestamp=datetime.now(),
                    error_message=f"No agent available for analysis type: {analysis_type}",
                )
                return

            # Yield initial status
            yield StreamingResult(
                request_id=request_id,
                agent_id=agent.__class__.__name__,
                status=AnalysisStatus.PROCESSING,
                progress=0.1,
                partial_results={"status": "Starting analysis"},
                timestamp=datetime.now(),
            )

            # Run analysis
            if hasattr(agent, "stream_analysis"):
                # Agent supports streaming
                async for partial_result in agent.stream_analysis(code_chunk):
                    yield StreamingResult(
                        request_id=request_id,
                        agent_id=agent.__class__.__name__,
                        status=AnalysisStatus.STREAMING,
                        progress=partial_result.get("progress", 0.5),
                        partial_results=partial_result,
                        timestamp=datetime.now(),
                    )
            else:
                # Fall back to regular analysis
                yield StreamingResult(
                    request_id=request_id,
                    agent_id=agent.__class__.__name__,
                    status=AnalysisStatus.PROCESSING,
                    progress=0.5,
                    partial_results={"status": "Running analysis"},
                    timestamp=datetime.now(),
                )

                result = agent.run(code_content=code_chunk)

                yield StreamingResult(
                    request_id=request_id,
                    agent_id=agent.__class__.__name__,
                    status=AnalysisStatus.COMPLETED,
                    progress=1.0,
                    partial_results=result,
                    timestamp=datetime.now(),
                )

        except Exception as e:
            logger.error(f"Error in streaming analysis: {e}")
            yield StreamingResult(
                request_id=request_id,
                agent_id="orchestrator",
                status=AnalysisStatus.ERROR,
                progress=0.0,
                partial_results={},
                timestamp=datetime.now(),
                error_message=str(e),
            )

    async def _analysis_worker(self, worker_id: str):
        """Worker task for processing analysis requests"""
        logger.info(f"Analysis worker {worker_id} started")

        while self.running:
            try:
                # Get request from queue with timeout
                request = await asyncio.wait_for(self.analysis_queue.get(), timeout=1.0)

                # Process the request
                await self._process_streaming_request(request, worker_id)

            except asyncio.TimeoutError:
                # No requests available, continue
                continue
            except Exception as e:
                logger.error(f"Error in analysis worker {worker_id}: {e}")

        logger.info(f"Analysis worker {worker_id} stopped")

    async def _process_streaming_request(
        self, request: StreamingAnalysisRequest, worker_id: str
    ):
        """Process a streaming analysis request"""
        request_id = request.request_id
        results_queue = self.result_streams[request_id]

        try:
            # Analyze code chunks
            async for result in self.analyze_code_chunk(
                request.code_content, request_id, request.analysis_type
            ):
                # Store result
                results_queue.append(result)

                # Notify WebSocket clients
                await self._notify_websocket_clients(request_id, result)

                # Update memory
                await self._update_analysis_memory(request, result)

        except Exception as e:
            error_result = StreamingResult(
                request_id=request_id,
                agent_id=worker_id,
                status=AnalysisStatus.ERROR,
                progress=0.0,
                partial_results={},
                timestamp=datetime.now(),
                error_message=str(e),
            )

            results_queue.append(error_result)
            await self._notify_websocket_clients(request_id, error_result)

        finally:
            # Clean up
            if request_id in self.active_requests:
                del self.active_requests[request_id]

    def _select_agent(self, analysis_type: str) -> Optional[BaseAgent]:
        """Select appropriate agent for analysis type"""
        agent_mapping = {
            "quality": "code_analyzer",
            "security": "code_analyzer",
            "testing": "test_generator",
            "bugs": "debug_agent",
            "metrics": "metrics_agent",
        }

        agent_key = agent_mapping.get(analysis_type)
        return self.agents.get(agent_key) if agent_key else None

    async def _notify_websocket_clients(self, request_id: str, result: StreamingResult):
        """Notify WebSocket clients of new results"""
        message = {"type": "analysis_result", "data": asdict(result)}

        # Find relevant WebSocket connections
        connections_to_notify = []
        for conn_id, connection in self.websocket_connections.items():
            # Check if this connection is interested in this request
            if conn_id.startswith(request_id) or conn_id == "global":
                connections_to_notify.append(connection)

        # Send to all relevant connections
        for connection in connections_to_notify:
            try:
                await connection.send(json.dumps(message))
            except websockets.exceptions.ConnectionClosed:
                # Connection closed, will be cleaned up later
                pass
            except Exception as e:
                logger.error(f"Error sending WebSocket message: {e}")

    async def _update_analysis_memory(
        self, request: StreamingAnalysisRequest, result: StreamingResult
    ):
        """Update agent memory with analysis results"""
        try:
            # Store analysis patterns in memory
            if result.status == AnalysisStatus.COMPLETED and result.partial_results:
                memory_key = f"analysis_{request.analysis_type}_{result.request_id}"
                context = {
                    "analysis_type": request.analysis_type,
                    "agent_id": result.agent_id,
                    "timestamp": result.timestamp.isoformat(),
                }

                await self.memory_system.remember(
                    key=memory_key,
                    value=result.partial_results,
                    memory_type="long_term",
                    context=context,
                    importance=0.8,
                )

        except Exception as e:
            logger.error(f"Error updating analysis memory: {e}")

    async def get_streaming_results(self, request_id: str) -> List[StreamingResult]:
        """Get all streaming results for a request"""
        if request_id in self.result_streams:
            return list(self.result_streams[request_id])
        return []

    async def register_websocket(
        self, connection: websockets.WebSocketServerProtocol, connection_id: str
    ):
        """Register a WebSocket connection"""
        self.websocket_connections[connection_id] = connection
        logger.info(f"Registered WebSocket connection {connection_id}")

    async def unregister_websocket(self, connection_id: str):
        """Unregister a WebSocket connection"""
        if connection_id in self.websocket_connections:
            del self.websocket_connections[connection_id]
            logger.info(f"Unregistered WebSocket connection {connection_id}")


class StreamingOrchestrator:
    """Main orchestrator with streaming capabilities"""

    def __init__(self, agents: Dict[str, BaseAgent], config: Dict[str, Any]):
        self.agents = agents
        self.config = config

        # Initialize core components
        self.message_bus = MessageBus()
        self.collaboration_manager = CollaborationManager(self.message_bus)
        self.memory_systems = {}
        self.agent_interfaces = {}

        # Initialize memory systems for each agent
        for agent_id in agents.keys():
            memory_config = config.get("memory", {})
            self.memory_systems[agent_id] = AgentMemorySystem(agent_id, memory_config)

        # Initialize real-time analysis engine
        self.analysis_engine = RealTimeAnalysisEngine(
            agents,
            self.memory_systems.get("orchestrator", AgentMemorySystem("orchestrator")),
        )

        # WebSocket server
        self.websocket_server = None
        self.websocket_port = config.get("websocket_port", 8765)

        # Change tracking
        self.code_changes: deque = deque(maxlen=1000)
        self.change_handlers: List[Callable] = []

    async def initialize(self):
        """Initialize the streaming orchestrator"""
        # Initialize agent communication interfaces
        for agent_id in self.agents.keys():
            interface = AgentCommunicationInterface(
                agent_id, self.message_bus, self.collaboration_manager
            )
            await interface.initialize()
            self.agent_interfaces[agent_id] = interface

        # Start analysis engine
        await self.analysis_engine.start()

        # Start WebSocket server
        await self.start_websocket_server()

        logger.info("Streaming orchestrator initialized")

    async def shutdown(self):
        """Shutdown the orchestrator"""
        # Stop analysis engine
        await self.analysis_engine.stop()

        # Stop WebSocket server
        if self.websocket_server:
            self.websocket_server.close()
            await self.websocket_server.wait_closed()

        logger.info("Streaming orchestrator shutdown")

    async def start_websocket_server(self):
        """Start WebSocket server for real-time communication"""
        try:
            self.websocket_server = await websockets.serve(
                self.websocket_handler, "localhost", self.websocket_port
            )
            logger.info(f"WebSocket server started on port {self.websocket_port}")
        except Exception as e:
            logger.error(f"Failed to start WebSocket server: {e}")

    async def websocket_handler(self, websocket, path):
        """Handle WebSocket connections"""
        connection_id = str(uuid.uuid4())
        await self.analysis_engine.register_websocket(websocket, connection_id)

        try:
            logger.info(f"WebSocket client connected: {connection_id}")

            async for message in websocket:
                await self.handle_websocket_message(websocket, message, connection_id)

        except websockets.exceptions.ConnectionClosed:
            logger.info(f"WebSocket client disconnected: {connection_id}")
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
        finally:
            await self.analysis_engine.unregister_websocket(connection_id)

    async def handle_websocket_message(
        self, websocket, message: str, connection_id: str
    ):
        """Handle incoming WebSocket messages"""
        try:
            data = json.loads(message)
            message_type = data.get("type")

            if message_type == "analyze_code":
                await self.handle_code_analysis_request(websocket, data, connection_id)
            elif message_type == "code_change":
                await self.handle_code_change(websocket, data, connection_id)
            elif message_type == "subscribe":
                await self.handle_subscription(websocket, data, connection_id)
            else:
                logger.warning(f"Unknown WebSocket message type: {message_type}")

        except json.JSONDecodeError:
            logger.error("Invalid JSON in WebSocket message")
        except Exception as e:
            logger.error(f"Error handling WebSocket message: {e}")

    async def handle_code_analysis_request(
        self, websocket, data: Dict[str, Any], connection_id: str
    ):
        """Handle real-time code analysis request"""
        code_content = data.get("code")
        analysis_type = data.get("analysis_type", "quality")
        user_id = data.get("user_id", "anonymous")

        if not code_content:
            await websocket.send(
                json.dumps({"type": "error", "message": "No code content provided"})
            )
            return

        # Create streaming request
        request = StreamingAnalysisRequest(
            request_id=str(uuid.uuid4()),
            code_content=code_content,
            analysis_type=analysis_type,
            user_id=user_id,
            timestamp=datetime.now(),
            options=data.get("options", {}),
        )

        # Submit for analysis
        await self.analysis_engine.submit_streaming_request(request)

        # Send confirmation
        await websocket.send(
            json.dumps({"type": "analysis_started", "request_id": request.request_id})
        )

    async def handle_code_change(
        self, websocket, data: Dict[str, Any], connection_id: str
    ):
        """Handle real-time code change events"""
        change = CodeChange(
            change_id=str(uuid.uuid4()),
            file_path=data.get("file_path", ""),
            change_type=data.get("change_type", "modify"),
            content=data.get("content", ""),
            line_start=data.get("line_start", 1),
            line_end=data.get("line_end", 1),
            timestamp=datetime.now(),
            user_id=data.get("user_id", "anonymous"),
        )

        # Store change
        self.code_changes.append(change)

        # Trigger incremental analysis
        await self.trigger_incremental_analysis(change)

        # Notify change handlers
        for handler in self.change_handlers:
            try:
                await handler(change)
            except Exception as e:
                logger.error(f"Error in change handler: {e}")

    async def handle_subscription(
        self, websocket, data: Dict[str, Any], connection_id: str
    ):
        """Handle subscription requests"""
        subscribe_to = data.get("subscribe_to", [])

        # Update connection to listen to specific types
        # This is a simplified implementation
        await websocket.send(
            json.dumps(
                {"type": "subscription_confirmed", "subscriptions": subscribe_to}
            )
        )

    async def trigger_incremental_analysis(self, change: CodeChange):
        """Trigger incremental analysis for code changes"""
        if change.change_type in ["add", "modify"] and change.content.strip():
            # Create analysis request for the changed code
            request = StreamingAnalysisRequest(
                request_id=f"incremental_{change.change_id}",
                code_content=change.content,
                analysis_type="quality",
                user_id=change.user_id,
                timestamp=datetime.now(),
                options={"incremental": True, "file_path": change.file_path},
            )

            await self.analysis_engine.submit_streaming_request(request)

    async def analyze_repository_streaming(
        self, repo_path: str, user_id: str
    ) -> AsyncGenerator[StreamingResult, None]:
        """Analyze entire repository with streaming results"""
        import os

        try:
            # Walk through repository files
            for root, _, files in os.walk(repo_path):
                for file in files:
                    if file.endswith((".py", ".js", ".java", ".cpp", ".c", ".cs")):
                        file_path = os.path.join(root, file)

                        try:
                            with open(file_path, "r", encoding="utf-8") as f:
                                file_content = f.read()

                            # Analyze file
                            async for result in self.analysis_engine.analyze_code_chunk(
                                file_content, f"repo_file_{file_path}", "quality"
                            ):
                                # Add file context to result
                                result.partial_results["file_path"] = file_path
                                result.partial_results["repository"] = repo_path
                                yield result

                        except Exception as e:
                            yield StreamingResult(
                                request_id=f"repo_error_{file_path}",
                                agent_id="orchestrator",
                                status=AnalysisStatus.ERROR,
                                progress=0.0,
                                partial_results={"file_path": file_path},
                                timestamp=datetime.now(),
                                error_message=f"Error reading file {file_path}: {e}",
                            )

        except Exception as e:
            yield StreamingResult(
                request_id="repo_error",
                agent_id="orchestrator",
                status=AnalysisStatus.ERROR,
                progress=0.0,
                partial_results={},
                timestamp=datetime.now(),
                error_message=f"Error analyzing repository: {e}",
            )

    async def get_real_time_metrics(self) -> Dict[str, Any]:
        """Get real-time metrics about the system"""
        return {
            "active_requests": len(self.analysis_engine.active_requests),
            "websocket_connections": len(self.analysis_engine.websocket_connections),
            "recent_changes": len(self.code_changes),
            "analysis_queue_size": self.analysis_engine.analysis_queue.qsize(),
            "memory_stats": {
                agent_id: await memory.get_memory_statistics()
                for agent_id, memory in self.memory_systems.items()
            },
            "timestamp": datetime.now().isoformat(),
        }

    def add_change_handler(self, handler: Callable):
        """Add a handler for code change events"""
        self.change_handlers.append(handler)

    async def collaborate_on_analysis(
        self, task_description: str, code_content: str
    ) -> Optional[str]:
        """Start collaborative analysis between agents"""
        # Find agents that can help with this analysis
        required_capabilities = ["code_analysis", "quality_assessment"]

        # Create collaboration session
        session_id = await self.collaboration_manager.create_collaboration_session(
            coordinator_id="orchestrator",
            task_description=task_description,
            required_capabilities=required_capabilities,
        )

        if session_id:
            # Share the code content in the collaboration workspace
            workspace = self.collaboration_manager.shared_workspaces[session_id]
            await workspace.put("code_content", code_content, "orchestrator")

            logger.info(f"Started collaborative analysis session: {session_id}")

        return session_id
