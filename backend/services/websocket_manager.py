"""
WebSocket manager for real-time updates
"""
from fastapi import WebSocket
from typing import List, Dict
from utils.logging_config import logger
import json

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.user_connections: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str = "default"):
        await websocket.accept()
        self.active_connections.append(websocket)
        
        if user_id not in self.user_connections:
            self.user_connections[user_id] = []
        self.user_connections[user_id].append(websocket)
        
        logger.info(f"WebSocket connected: {user_id}")
    
    def disconnect(self, websocket: WebSocket, user_id: str = "default"):
        self.active_connections.remove(websocket)
        if user_id in self.user_connections:
            self.user_connections[user_id].remove(websocket)
        
        logger.info(f"WebSocket disconnected: {user_id}")
    
    async def send_personal_message(self, message: dict, websocket: WebSocket):
        await websocket.send_json(message)
    
    async def send_to_user(self, message: dict, user_id: str):
        """Send message to all connections of a specific user"""
        if user_id in self.user_connections:
            for connection in self.user_connections[user_id]:
                try:
                    await connection.send_json(message)
                except:
                    pass
    
    async def broadcast(self, message: dict):
        """Broadcast to all connected clients"""
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass
    
    async def send_status_update(self, user_id: str, status: str, data: dict = None):
        """Send status update to user"""
        message = {
            "type": "status_update",
            "status": status,
            "data": data or {},
            "timestamp": __import__("time").time()
        }
        await self.send_to_user(message, user_id)
    
    async def send_progress(self, user_id: str, step: str, progress: int):
        """Send progress update"""
        message = {
            "type": "progress",
            "step": step,
            "progress": progress,
            "timestamp": __import__("time").time()
        }
        await self.send_to_user(message, user_id)

# Singleton
manager = ConnectionManager()
