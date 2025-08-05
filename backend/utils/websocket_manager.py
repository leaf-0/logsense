"""
WebSocket connection manager for real-time updates
"""

import json
import logging
from typing import List
from fastapi import WebSocket

logger = logging.getLogger(__name__)

class ConnectionManager:
    """Manages WebSocket connections for real-time updates"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        """Accept a new WebSocket connection"""
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"New WebSocket connection. Total connections: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(f"WebSocket disconnected. Total connections: {len(self.active_connections)}")
    
    async def send_personal_message(self, message: str, websocket: WebSocket):
        """Send a message to a specific WebSocket connection"""
        try:
            await websocket.send_text(message)
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")
            self.disconnect(websocket)
    
    async def broadcast(self, message: str):
        """Broadcast a message to all connected clients"""
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"Error broadcasting message: {e}")
                disconnected.append(connection)
        
        # Remove disconnected clients
        for connection in disconnected:
            self.disconnect(connection)
    
    async def broadcast_json(self, data: dict):
        """Broadcast JSON data to all connected clients"""
        message = json.dumps(data)
        await self.broadcast(message)
    
    async def send_anomaly_alert(self, anomaly_data: dict):
        """Send anomaly alert to all connected clients"""
        alert_message = {
            "type": "anomaly_alert",
            "timestamp": anomaly_data.get("timestamp"),
            "severity": anomaly_data.get("severity", "medium"),
            "message": f"Anomaly detected: {anomaly_data.get('description', 'Unknown anomaly')}",
            "data": anomaly_data
        }
        await self.broadcast_json(alert_message)
    
    async def send_log_update(self, log_data: dict):
        """Send log processing update to all connected clients"""
        update_message = {
            "type": "log_update",
            "timestamp": log_data.get("timestamp"),
            "message": "New logs processed",
            "count": log_data.get("count", 0),
            "anomalies": log_data.get("anomalies", 0)
        }
        await self.broadcast_json(update_message)
    
    def get_connection_count(self) -> int:
        """Get the number of active connections"""
        return len(self.active_connections)
