"""
Real-time log processing API endpoints
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, Query
from typing import Optional
import logging
import os

from utils.realtime_simulator import RealTimeLogSimulator, FolderMonitor

logger = logging.getLogger(__name__)
router = APIRouter()

# Global instances
simulator = RealTimeLogSimulator()
folder_monitor = FolderMonitor()

@router.post("/simulate/start")
async def start_simulation(
    background_tasks: BackgroundTasks,
    file_path: str,
    speed_multiplier: float = Query(1.0, ge=0.1, le=10.0, description="Simulation speed multiplier")
):
    """
    Start real-time simulation from a log file
    """
    try:
        # Check if file exists
        if not os.path.exists(file_path):
            # Try relative path from logs directory
            relative_path = os.path.join("../logs", file_path)
            if os.path.exists(relative_path):
                file_path = relative_path
            else:
                raise HTTPException(status_code=404, detail=f"File not found: {file_path}")
        
        # Check if simulation is already running
        if simulator.is_running:
            raise HTTPException(status_code=400, detail="Simulation is already running")
        
        # Start simulation in background
        background_tasks.add_task(simulator.simulate_from_file, file_path, speed_multiplier)
        
        return {
            "message": "Real-time simulation started",
            "file": file_path,
            "speed_multiplier": speed_multiplier,
            "status": "running"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting simulation: {e}")
        raise HTTPException(status_code=500, detail="Error starting simulation")

@router.post("/simulate/stop")
async def stop_simulation():
    """
    Stop the current real-time simulation
    """
    try:
        if not simulator.is_running:
            return {
                "message": "No simulation is currently running",
                "status": "stopped"
            }
        
        simulator.stop_simulation()
        
        return {
            "message": "Real-time simulation stopped",
            "status": "stopped"
        }
        
    except Exception as e:
        logger.error(f"Error stopping simulation: {e}")
        raise HTTPException(status_code=500, detail="Error stopping simulation")

@router.get("/simulate/status")
async def get_simulation_status():
    """
    Get current simulation status
    """
    try:
        return {
            "is_running": simulator.is_running,
            "speed_multiplier": simulator.simulation_speed,
            "batch_size": simulator.batch_size
        }
        
    except Exception as e:
        logger.error(f"Error getting simulation status: {e}")
        raise HTTPException(status_code=500, detail="Error getting simulation status")

@router.post("/generate/start")
async def start_live_generation(
    background_tasks: BackgroundTasks,
    duration_minutes: int = Query(60, ge=1, le=1440, description="Duration in minutes"),
    logs_per_minute: int = Query(100, ge=1, le=1000, description="Logs per minute")
):
    """
    Start generating live log data
    """
    try:
        # Check if simulation is already running
        if simulator.is_running:
            raise HTTPException(status_code=400, detail="Simulation is already running")
        
        # Start live generation in background
        background_tasks.add_task(simulator.generate_live_logs, duration_minutes, logs_per_minute)
        
        return {
            "message": "Live log generation started",
            "duration_minutes": duration_minutes,
            "logs_per_minute": logs_per_minute,
            "total_logs_expected": duration_minutes * logs_per_minute,
            "status": "running"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting live generation: {e}")
        raise HTTPException(status_code=500, detail="Error starting live generation")

@router.post("/monitor/start")
async def start_folder_monitoring(
    background_tasks: BackgroundTasks,
    watch_directory: Optional[str] = None
):
    """
    Start monitoring a folder for new log files
    """
    try:
        if watch_directory:
            folder_monitor.watch_directory = watch_directory
            # Create directory if it doesn't exist
            os.makedirs(watch_directory, exist_ok=True)
        
        # Start monitoring in background
        background_tasks.add_task(folder_monitor.start_monitoring)
        
        return {
            "message": "Folder monitoring started",
            "watch_directory": folder_monitor.watch_directory,
            "status": "monitoring"
        }
        
    except Exception as e:
        logger.error(f"Error starting folder monitoring: {e}")
        raise HTTPException(status_code=500, detail="Error starting folder monitoring")

@router.post("/monitor/stop")
async def stop_folder_monitoring():
    """
    Stop folder monitoring
    """
    try:
        folder_monitor.stop_monitoring()
        
        return {
            "message": "Folder monitoring stopped",
            "status": "stopped"
        }
        
    except Exception as e:
        logger.error(f"Error stopping folder monitoring: {e}")
        raise HTTPException(status_code=500, detail="Error stopping folder monitoring")

@router.get("/monitor/status")
async def get_monitor_status():
    """
    Get folder monitoring status
    """
    try:
        is_monitoring = folder_monitor.observer.is_alive() if folder_monitor.observer else False
        
        return {
            "is_monitoring": is_monitoring,
            "watch_directory": folder_monitor.watch_directory,
            "directory_exists": os.path.exists(folder_monitor.watch_directory)
        }
        
    except Exception as e:
        logger.error(f"Error getting monitor status: {e}")
        raise HTTPException(status_code=500, detail="Error getting monitor status")

@router.get("/files/available")
async def get_available_files():
    """
    Get list of available log files for simulation
    """
    try:
        log_directories = ["../logs/samples", "../logs/uploaded", "../logs"]
        available_files = []
        
        for directory in log_directories:
            if os.path.exists(directory):
                for file in os.listdir(directory):
                    if file.endswith(('.csv', '.log', '.txt', '.json')):
                        file_path = os.path.join(directory, file)
                        file_size = os.path.getsize(file_path)
                        
                        available_files.append({
                            "filename": file,
                            "path": file_path,
                            "size": file_size,
                            "directory": os.path.basename(directory)
                        })
        
        return {
            "available_files": available_files,
            "total_files": len(available_files)
        }
        
    except Exception as e:
        logger.error(f"Error getting available files: {e}")
        raise HTTPException(status_code=500, detail="Error getting available files")

@router.post("/config/update")
async def update_simulation_config(
    batch_size: Optional[int] = Query(None, ge=1, le=10000),
    speed_multiplier: Optional[float] = Query(None, ge=0.1, le=10.0)
):
    """
    Update simulation configuration
    """
    try:
        config_updated = {}
        
        if batch_size is not None:
            simulator.batch_size = batch_size
            config_updated["batch_size"] = batch_size
        
        if speed_multiplier is not None:
            simulator.simulation_speed = speed_multiplier
            config_updated["speed_multiplier"] = speed_multiplier
        
        return {
            "message": "Configuration updated",
            "updated_config": config_updated,
            "current_config": {
                "batch_size": simulator.batch_size,
                "speed_multiplier": simulator.simulation_speed
            }
        }
        
    except Exception as e:
        logger.error(f"Error updating configuration: {e}")
        raise HTTPException(status_code=500, detail="Error updating configuration")
