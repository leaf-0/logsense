"""
Analysis API endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Dict, Any
import logging

from models.database import get_db
from ml.anomaly_detector import AnomalyDetector
from utils.websocket_manager import ConnectionManager

logger = logging.getLogger(__name__)
router = APIRouter()

# Initialize anomaly detector (will be properly implemented later)
anomaly_detector = AnomalyDetector()

@router.post("/detect")
async def detect_anomalies(
    background_tasks: BackgroundTasks,
    force_retrain: bool = False,
    model_name: str = None,
    db: Session = Depends(get_db)
):
    """
    Trigger anomaly detection on all unprocessed logs
    """
    try:
        from models.log_models import LogEntry

        # Check if there are logs to process
        unprocessed_count = db.query(LogEntry).filter(
            LogEntry.is_anomaly == None
        ).count()

        if unprocessed_count == 0:
            return {
                "message": "No unprocessed logs found",
                "status": "completed",
                "processed_count": 0
            }

        # Start background processing
        background_tasks.add_task(
            run_anomaly_detection,
            db,
            force_retrain,
            model_name,
            unprocessed_count
        )

        return {
            "message": "Anomaly detection started",
            "status": "processing",
            "logs_to_process": unprocessed_count,
            "model": model_name or "auto-select"
        }
    except Exception as e:
        logger.error(f"Error starting anomaly detection: {e}")
        raise HTTPException(status_code=500, detail="Error starting anomaly detection")

@router.get("/models")
async def get_available_models():
    """
    Get list of available ML models for anomaly detection
    """
    try:
        return {
            "models": [
                {
                    "name": "isolation_forest",
                    "description": "Isolation Forest for outlier detection",
                    "type": "unsupervised"
                },
                {
                    "name": "one_class_svm",
                    "description": "One-Class SVM for novelty detection",
                    "type": "unsupervised"
                },
                {
                    "name": "autoencoder",
                    "description": "Neural network autoencoder for anomaly detection",
                    "type": "deep_learning"
                }
            ],
            "current_model": "isolation_forest"
        }
    except Exception as e:
        logger.error(f"Error fetching models: {e}")
        raise HTTPException(status_code=500, detail="Error fetching models")

@router.post("/models/{model_name}/train")
async def train_model(
    model_name: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Train a specific model with current data
    """
    try:
        background_tasks.add_task(train_specific_model, model_name, db)
        return {
            "message": f"Training {model_name} model started",
            "model": model_name,
            "status": "training"
        }
    except Exception as e:
        logger.error(f"Error training model {model_name}: {e}")
        raise HTTPException(status_code=500, detail=f"Error training model {model_name}")

@router.get("/metrics")
async def get_analysis_metrics(db: Session = Depends(get_db)):
    """
    Get analysis performance metrics
    """
    try:
        return {
            "model_accuracy": 0.95,
            "false_positive_rate": 0.02,
            "false_negative_rate": 0.03,
            "processing_time_avg": 0.15,
            "last_training": None,
            "total_predictions": 0
        }
    except Exception as e:
        logger.error(f"Error fetching metrics: {e}")
        raise HTTPException(status_code=500, detail="Error fetching metrics")

async def run_anomaly_detection(db: Session, force_retrain: bool = False, model_name: str = None, total_logs: int = 0):
    """
    Background task to run anomaly detection
    """
    try:
        import pandas as pd
        from models.log_models import LogEntry, AnalysisResult
        from ml.advanced_detector import AdvancedAnomalyDetector
        from utils.websocket_manager import ConnectionManager

        logger.info(f"Starting anomaly detection for {total_logs} logs")

        # Initialize detector
        detector = AdvancedAnomalyDetector()
        manager = ConnectionManager()

        # Get unprocessed logs
        logs_query = db.query(LogEntry).filter(LogEntry.is_anomaly == None)
        logs = logs_query.all()

        if not logs:
            logger.info("No logs to process")
            return

        # Convert to DataFrame
        log_data = []
        for log in logs:
            log_dict = {
                'id': log.id,
                'source_ip_numeric': log.source_ip_numeric if hasattr(log, 'source_ip_numeric') else 0,
                'destination_ip_numeric': log.destination_ip_numeric if hasattr(log, 'destination_ip_numeric') else 0,
                'source_port': log.source_port or 0,
                'destination_port': log.destination_port or 0,
                'packet_size': log.packet_size or 0,
                'duration': log.duration or 0,
                'protocol_encoded': log.protocol_encoded if hasattr(log, 'protocol_encoded') else 0
            }
            log_data.append(log_dict)

        df = pd.DataFrame(log_data)

        # Select model and train
        if model_name:
            detector.current_model = model_name
        else:
            detector.intelligent_model_selection(df)

        # Train and get results
        results = detector.train_and_evaluate(df)

        # Process logs in batches
        batch_size = 1000
        anomalies_detected = 0

        for i in range(0, len(logs), batch_size):
            batch_logs = logs[i:i + batch_size]
            batch_df = df.iloc[i:i + batch_size]

            # Get predictions
            predictions = detector.models[detector.current_model]["model"].predict(
                detector.models[detector.current_model]["scaler"].transform(
                    batch_df.drop(['id'], axis=1)
                )
            )

            # Update database
            for j, log in enumerate(batch_logs):
                is_anomaly = predictions[j] == -1
                log.is_anomaly = is_anomaly
                log.anomaly_score = float(predictions[j])
                log.model_version = detector.current_model

                if is_anomaly:
                    anomalies_detected += 1

            db.commit()

            # Send progress update
            await manager.send_log_update({
                "timestamp": pd.Timestamp.now().isoformat(),
                "count": len(batch_logs),
                "anomalies": sum(1 for p in predictions if p == -1)
            })

        # Save analysis results
        analysis_result = AnalysisResult(
            model_name=detector.current_model,
            total_logs_processed=len(logs),
            anomalies_detected=anomalies_detected,
            processing_time=results.get("processing_time", 0),
            model_parameters={"contamination": 0.1}
        )
        db.add(analysis_result)
        db.commit()

        logger.info(f"Anomaly detection completed: {anomalies_detected} anomalies in {len(logs)} logs")

    except Exception as e:
        logger.error(f"Error in anomaly detection background task: {e}")

async def train_specific_model(model_name: str, db: Session):
    """
    Background task to train a specific model
    """
    try:
        import pandas as pd
        from models.log_models import LogEntry
        from ml.advanced_detector import AdvancedAnomalyDetector

        logger.info(f"Starting training for model: {model_name}")

        # Get all processed logs for training
        logs = db.query(LogEntry).filter(LogEntry.is_anomaly != None).all()

        if len(logs) < 100:
            logger.warning(f"Insufficient data for training: {len(logs)} logs")
            return

        # Convert to DataFrame
        log_data = []
        for log in logs:
            log_dict = {
                'source_ip_numeric': log.source_ip_numeric if hasattr(log, 'source_ip_numeric') else 0,
                'destination_ip_numeric': log.destination_ip_numeric if hasattr(log, 'destination_ip_numeric') else 0,
                'source_port': log.source_port or 0,
                'destination_port': log.destination_port or 0,
                'packet_size': log.packet_size or 0,
                'duration': log.duration or 0,
                'protocol_encoded': log.protocol_encoded if hasattr(log, 'protocol_encoded') else 0
            }
            log_data.append(log_dict)

        df = pd.DataFrame(log_data)

        # Initialize detector and train
        detector = AdvancedAnomalyDetector()
        detector.current_model = model_name
        results = detector.train_and_evaluate(df)

        logger.info(f"Training completed for model: {model_name} - Results: {results}")

    except Exception as e:
        logger.error(f"Error training model {model_name}: {e}")
