"""
Database models for log entries and analysis results
"""

from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Text, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Dict, Any

from .database import Base

class LogEntry(Base):
    """
    Database model for log entries
    """
    __tablename__ = "log_entries"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=func.now(), index=True)
    source_ip = Column(String(45), index=True)  # IPv4/IPv6
    destination_ip = Column(String(45), index=True)
    source_port = Column(Integer)
    destination_port = Column(Integer)
    protocol = Column(String(10))
    packet_size = Column(Integer)
    duration = Column(Float)
    flags = Column(String(20))
    raw_log = Column(Text)
    parsed_data = Column(JSON)
    
    # Anomaly detection results
    is_anomaly = Column(Boolean, default=False, index=True)
    anomaly_score = Column(Float)
    anomaly_type = Column(String(50))
    confidence = Column(Float)
    
    # Metadata
    file_source = Column(String(255))
    processed_at = Column(DateTime, default=func.now())
    model_version = Column(String(50))

class LogEntryResponse(BaseModel):
    """
    Pydantic model for API responses
    """
    id: int
    timestamp: datetime
    source_ip: Optional[str] = None
    destination_ip: Optional[str] = None
    source_port: Optional[int] = None
    destination_port: Optional[int] = None
    protocol: Optional[str] = None
    packet_size: Optional[int] = None
    duration: Optional[float] = None
    flags: Optional[str] = None
    raw_log: Optional[str] = None
    parsed_data: Optional[Dict[str, Any]] = None
    
    # Anomaly detection results
    is_anomaly: bool = False
    anomaly_score: Optional[float] = None
    anomaly_type: Optional[str] = None
    confidence: Optional[float] = None
    
    # Metadata
    file_source: Optional[str] = None
    processed_at: datetime
    model_version: Optional[str] = None
    
    class Config:
        from_attributes = True

class LogUploadRequest(BaseModel):
    """
    Request model for log upload
    """
    auto_analyze: bool = True
    model_preference: Optional[str] = None

class AnalysisResult(Base):
    """
    Database model for analysis results and model performance
    """
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=func.now())
    model_name = Column(String(50), index=True)
    total_logs_processed = Column(Integer)
    anomalies_detected = Column(Integer)
    processing_time = Column(Float)
    accuracy_score = Column(Float)
    false_positive_rate = Column(Float)
    false_negative_rate = Column(Float)
    model_parameters = Column(JSON)

class Alert(Base):
    """
    Database model for anomaly alerts
    """
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=func.now(), index=True)
    severity = Column(String(20), index=True)  # low, medium, high, critical
    message = Column(Text)
    log_entry_id = Column(Integer, index=True)
    anomaly_type = Column(String(50))
    confidence = Column(Float)
    acknowledged = Column(Boolean, default=False, index=True)
    acknowledged_at = Column(DateTime)
    acknowledged_by = Column(String(100))

class AnomalyAlert(BaseModel):
    """
    Pydantic model for anomaly alerts API responses
    """
    id: int
    timestamp: datetime
    severity: str  # low, medium, high, critical
    message: str
    log_entry_id: int
    anomaly_type: str
    confidence: float
    acknowledged: bool = False
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None

    class Config:
        from_attributes = True
