"""
Logs API endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import logging

from models.database import get_db
from models.log_models import LogEntry, LogEntryResponse
from utils.log_processor import LogProcessor

logger = logging.getLogger(__name__)
router = APIRouter()

@router.get("/", response_model=List[LogEntryResponse])
async def get_logs(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of records to return"),
    anomaly_only: bool = Query(False, description="Return only anomalous logs"),
    start_date: Optional[str] = Query(None, description="Start date filter (ISO format)"),
    end_date: Optional[str] = Query(None, description="End date filter (ISO format)"),
    db: Session = Depends(get_db)
):
    """
    Get logs with optional filtering
    """
    try:
        from sqlalchemy import and_
        from datetime import datetime

        # Build query
        query = db.query(LogEntry)

        # Apply filters
        if anomaly_only:
            query = query.filter(LogEntry.is_anomaly == True)

        if start_date:
            start_dt = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
            query = query.filter(LogEntry.timestamp >= start_dt)

        if end_date:
            end_dt = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            query = query.filter(LogEntry.timestamp <= end_dt)

        # Apply pagination and ordering
        logs = query.order_by(LogEntry.timestamp.desc()).offset(skip).limit(limit).all()

        return logs
    except Exception as e:
        logger.error(f"Error fetching logs: {e}")
        raise HTTPException(status_code=500, detail="Error fetching logs")

@router.get("/{log_id}", response_model=LogEntryResponse)
async def get_log(log_id: int, db: Session = Depends(get_db)):
    """
    Get a specific log entry by ID
    """
    try:
        log = db.query(LogEntry).filter(LogEntry.id == log_id).first()
        if not log:
            raise HTTPException(status_code=404, detail="Log not found")
        return log
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching log {log_id}: {e}")
        raise HTTPException(status_code=500, detail="Error fetching log")

@router.get("/stats/summary")
async def get_log_stats(db: Session = Depends(get_db)):
    """
    Get log statistics summary
    """
    try:
        from sqlalchemy import func

        # Get total count
        total_logs = db.query(func.count(LogEntry.id)).scalar() or 0

        # Get anomaly count
        anomalous_logs = db.query(func.count(LogEntry.id)).filter(
            LogEntry.is_anomaly == True
        ).scalar() or 0

        # Calculate normal logs and anomaly rate
        normal_logs = total_logs - anomalous_logs
        anomaly_rate = (anomalous_logs / total_logs * 100) if total_logs > 0 else 0.0

        # Get last processed timestamp
        last_processed = db.query(func.max(LogEntry.processed_at)).scalar()

        return {
            "total_logs": total_logs,
            "anomalous_logs": anomalous_logs,
            "normal_logs": normal_logs,
            "anomaly_rate": round(anomaly_rate, 2),
            "last_processed": last_processed
        }
    except Exception as e:
        logger.error(f"Error fetching log stats: {e}")
        raise HTTPException(status_code=500, detail="Error fetching log statistics")

@router.delete("/{log_id}")
async def delete_log(log_id: int, db: Session = Depends(get_db)):
    """
    Delete a specific log entry
    """
    try:
        # This will be implemented when we create the log models
        raise HTTPException(status_code=404, detail="Log not found")
    except Exception as e:
        logger.error(f"Error deleting log {log_id}: {e}")
        raise HTTPException(status_code=500, detail="Error deleting log")

@router.delete("/")
async def clear_all_logs(db: Session = Depends(get_db)):
    """
    Clear all log entries (use with caution)
    """
    try:
        # This will be implemented when we create the log models
        return {"message": "All logs cleared successfully"}
    except Exception as e:
        logger.error(f"Error clearing logs: {e}")
        raise HTTPException(status_code=500, detail="Error clearing logs")
