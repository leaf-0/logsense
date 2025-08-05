"""
LogSense - Main FastAPI Application
Real-time Network Log Analysis & Anomaly Detection
"""

import os
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import asyncio
import logging
from typing import List

# Import API routers
from api.logs import router as logs_router
from api.analysis import router as analysis_router
from api.upload import router as upload_router
from api.realtime import router as realtime_router

# Import database and models
from models.database import engine, Base, get_db
from utils.websocket_manager import ConnectionManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# WebSocket connection manager
manager = ConnectionManager()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting LogSense application...")
    
    # Create database tables
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created")
    
    # Create necessary directories
    os.makedirs("../logs", exist_ok=True)
    os.makedirs("../data", exist_ok=True)
    logger.info("Directories created")
    
    yield
    
    # Shutdown
    logger.info("Shutting down LogSense application...")

# Create FastAPI app
app = FastAPI(
    title="LogSense API",
    description="Real-time Network Log Analysis & Anomaly Detection",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(logs_router, prefix="/api/logs", tags=["logs"])
app.include_router(analysis_router, prefix="/api/analysis", tags=["analysis"])
app.include_router(upload_router, prefix="/api/upload", tags=["upload"])
app.include_router(realtime_router, prefix="/api/realtime", tags=["realtime"])

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "LogSense API",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "LogSense API"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive and handle incoming messages
            data = await websocket.receive_text()
            logger.info(f"Received WebSocket message: {data}")
            
            # Echo back for now (can be extended for specific commands)
            await manager.send_personal_message(f"Echo: {data}", websocket)
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info("WebSocket client disconnected")

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
