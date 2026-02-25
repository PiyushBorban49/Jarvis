import sys
import asyncio

# Core Windows Compatibility: MUST be set before any event loop is created
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from routers import health
from services.websocket_manager import manager
from utils.metrics import get_metrics, track_request
from utils.logging_config import logger
from contextlib import asynccontextmanager
from main import mainGraph
import uvicorn
import json

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events"""
    # Startup logic
    logger.info("Starting JARVIS API v2.0...")
    
    # Initialize graph lazily
    try:
        logger.info("Compiling JARVIS graph...")
        app.state.jarvis_graph = mainGraph()
        logger.info("JARVIS graph compiled")
    except Exception as e:
        logger.error(f"Graph compilation failed: {e}")
    
    # Initialize database
    try:
        from database.models import init_db
        init_db()
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
    
    # Start background services
    try:
        from services.sentinel_service import sentinel_service
        sentinel_service.start()
        logger.info("Sentinel service started")
    except Exception as e:
        logger.error(f"Sentinel service failed: {e}")
    
    # Initialize environment context (weather cache)
    try:
        from services.environment_context import environment_context
        environment_context.start_cache_refresh(interval=1800)
        logger.info("Environment context initialized")
    except Exception as e:
        logger.error(f"Environment context init failed: {e}")
    
    logger.info("✅ JARVIS API ready!")
    
    yield
    
    # Shutdown logic
    logger.info("Shutting down JARVIS API...")
    try:
        from services.sentinel_service import sentinel_service
        sentinel_service.stop()
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")

app = FastAPI(title="JARVIS API", version="2.0.0", lifespan=lifespan)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, tags=["Health"])

@app.get("/")
async def root():
    return {"message": "JARVIS API v2.0 - Production Ready"}

@app.post("/chat")
async def process_query(request: Request):
    """Process a text query through JARVIS"""
    try:
        data = await request.json()
        query = data.get("query")
        user_id = data.get("user_id", "default_user")
        
        if not query:
            return {"error": "No query provided"}
        
        track_request("query")
        logger.info(f"--- Incoming API Query from {user_id}: {query} ---")
        
        if not hasattr(request.app.state, "jarvis_graph"):
            logger.error("JARVIS graph not initialized!")
            return {"status": "error", "message": "Brain not initialized"}
        
        # State for the graph
        state = {
            "userQuery": query,
            "chat_history": [],
            "workflow": [],
            "response": None,
            "agent_context": "",
            "task_plan": []
        }
        
        logger.info("Invoking JARVIS graph...")
        # Run graph
        result = await request.app.state.jarvis_graph.ainvoke(state)
        logger.info("Graph invocation complete")
        
        return {
            "status": "success",
            "response": result.get("response", "I'm sorry, I couldn't process that."),
            "history": result.get("chat_history", [])
        }
    except Exception as e:
        logger.error(f"CRITICAL Query processing error: {e}")
        return {"status": "error", "message": str(e)}

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return Response(content=get_metrics(), media_type="text/plain")

@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    """WebSocket endpoint for real-time updates and queries"""
    await manager.connect(websocket, user_id)
    try:
        while True:
            data = await websocket.receive_json()
            query = data.get("query")
            
            if query:
                track_request("websocket_query")
                logger.info(f"--- Incoming WS Query from {user_id}: {query} ---")
                
                if not hasattr(websocket.app.state, "jarvis_graph"):
                    logger.error("WS: JARVIS graph not initialized!")
                    await manager.send_personal_message({"type": "error", "data": "Brain not initialized"}, websocket)
                    continue

                # State for the graph
                state = {
                    "userQuery": query,
                    "chat_history": data.get("history", []),
                    "workflow": [],
                    "response": None,
                    "agent_context": "",
                    "task_plan": []
                }
                
                try:
                    logger.info("Streaming graph execution...")
                    # Run graph
                    final_result = None
                    async for output in websocket.app.state.jarvis_graph.astream(state, stream_mode="updates"):
                        for node_name, updates in output.items():
                            logger.info(f"Node {node_name} finished")
                            await manager.send_personal_message(
                                {
                                    "type": "progress",
                                    "node": node_name,
                                    "thought": updates.get("task_plan", ["Working..."])[-1] if "task_plan" in updates else None
                                },
                                websocket
                            )
                            # Manually update state for the next step or final collection
                            state.update(updates)
                            final_result = state
                    
                    if final_result:
                        resp_data = final_result.get("response")
                        logger.info(f"Final WS Response: {str(resp_data)[:100]}...")
                        await manager.send_personal_message(
                            {
                                "type": "response",
                                "data": resp_data,
                                "history": final_result.get("chat_history")
                            },
                            websocket
                        )
                    else:
                        logger.warning("Graph finished but final_result is None")
                except Exception as e:
                    logger.error(f"WS Graph Error: {e}")
                    await manager.send_personal_message({"type": "error", "data": str(e)}, websocket)
            else:
                # Handle non-query messages (e.g., heartbeat)
                await manager.send_personal_message(
                    {"type": "ack", "data": "heartbeat"},
                    websocket
                )
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        
    uvicorn.run(
        "index:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
        log_level="info",
        loop="asyncio"
    )
