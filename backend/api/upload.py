"""
File upload API endpoints
"""

import os
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
import logging
import aiofiles

from models.database import get_db
from utils.log_processor import LogProcessor
from utils.websocket_manager import ConnectionManager

logger = logging.getLogger(__name__)
router = APIRouter()

# Allowed file extensions
ALLOWED_EXTENSIONS = {".csv", ".log", ".txt", ".json"}
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB

@router.post("/file")
async def upload_log_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    auto_analyze: bool = True,
    db: Session = Depends(get_db)
):
    """
    Upload a log file for processing
    """
    try:
        # Validate file extension
        file_extension = os.path.splitext(file.filename)[1].lower()
        if file_extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"File type not allowed. Supported types: {', '.join(ALLOWED_EXTENSIONS)}"
            )
        
        # Check file size
        if file.size > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Maximum size: {MAX_FILE_SIZE // (1024*1024)}MB"
            )
        
        # Create upload directory if it doesn't exist
        upload_dir = "../logs/uploaded"
        os.makedirs(upload_dir, exist_ok=True)
        
        # Save file
        file_path = os.path.join(upload_dir, file.filename)
        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            await f.write(content)
        
        logger.info(f"File uploaded: {file.filename} ({file.size} bytes)")
        
        # Process file in background if auto_analyze is True
        if auto_analyze:
            background_tasks.add_task(process_uploaded_file, file_path, db)
        
        return {
            "message": "File uploaded successfully",
            "filename": file.filename,
            "size": file.size,
            "path": file_path,
            "auto_analyze": auto_analyze
        }
        
    except Exception as e:
        logger.error(f"Error uploading file: {e}")
        raise HTTPException(status_code=500, detail="Error uploading file")

@router.post("/files")
async def upload_multiple_files(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    auto_analyze: bool = True,
    db: Session = Depends(get_db)
):
    """
    Upload multiple log files for processing
    """
    try:
        uploaded_files = []
        
        for file in files:
            # Validate each file
            file_extension = os.path.splitext(file.filename)[1].lower()
            if file_extension not in ALLOWED_EXTENSIONS:
                continue  # Skip invalid files
            
            if file.size > MAX_FILE_SIZE:
                continue  # Skip large files
            
            # Create upload directory if it doesn't exist
            upload_dir = "../logs/uploaded"
            os.makedirs(upload_dir, exist_ok=True)
            
            # Save file
            file_path = os.path.join(upload_dir, file.filename)
            async with aiofiles.open(file_path, 'wb') as f:
                content = await file.read()
                await f.write(content)
            
            uploaded_files.append({
                "filename": file.filename,
                "size": file.size,
                "path": file_path
            })
            
            # Process file in background if auto_analyze is True
            if auto_analyze:
                background_tasks.add_task(process_uploaded_file, file_path, db)
        
        logger.info(f"Multiple files uploaded: {len(uploaded_files)} files")
        
        return {
            "message": f"{len(uploaded_files)} files uploaded successfully",
            "files": uploaded_files,
            "auto_analyze": auto_analyze
        }
        
    except Exception as e:
        logger.error(f"Error uploading multiple files: {e}")
        raise HTTPException(status_code=500, detail="Error uploading files")

@router.get("/status")
async def get_upload_status():
    """
    Get upload directory status and statistics
    """
    try:
        upload_dir = "../logs/uploaded"
        if not os.path.exists(upload_dir):
            return {
                "upload_directory": upload_dir,
                "exists": False,
                "file_count": 0,
                "total_size": 0
            }
        
        files = os.listdir(upload_dir)
        total_size = sum(
            os.path.getsize(os.path.join(upload_dir, f)) 
            for f in files 
            if os.path.isfile(os.path.join(upload_dir, f))
        )
        
        return {
            "upload_directory": upload_dir,
            "exists": True,
            "file_count": len(files),
            "total_size": total_size,
            "files": files
        }
        
    except Exception as e:
        logger.error(f"Error getting upload status: {e}")
        raise HTTPException(status_code=500, detail="Error getting upload status")

async def process_uploaded_file(file_path: str, db: Session):
    """
    Background task to process uploaded file
    """
    try:
        import pandas as pd
        from models.log_models import LogEntry
        from utils.log_processor import LogProcessor
        from utils.websocket_manager import ConnectionManager

        logger.info(f"Processing uploaded file: {file_path}")

        # Initialize processor and manager
        processor = LogProcessor()
        manager = ConnectionManager()

        # Process the file
        df = processor.process_file(file_path)

        if df.empty:
            logger.warning(f"No data found in file: {file_path}")
            return

        # Validate data quality
        validation_results = processor.validate_data(df)
        logger.info(f"Data validation: {validation_results}")

        # Convert DataFrame to database records
        records_added = 0
        batch_size = 1000

        for i in range(0, len(df), batch_size):
            batch_df = df.iloc[i:i + batch_size]

            for _, row in batch_df.iterrows():
                try:
                    log_entry = LogEntry(
                        timestamp=row.get('timestamp'),
                        source_ip=row.get('source_ip'),
                        destination_ip=row.get('destination_ip'),
                        source_port=int(row.get('source_port', 0)) if pd.notna(row.get('source_port')) else None,
                        destination_port=int(row.get('destination_port', 0)) if pd.notna(row.get('destination_port')) else None,
                        protocol=row.get('protocol'),
                        packet_size=int(row.get('packet_size', 0)) if pd.notna(row.get('packet_size')) else None,
                        duration=float(row.get('duration', 0)) if pd.notna(row.get('duration')) else None,
                        flags=row.get('flags'),
                        raw_log=row.get('raw_log'),
                        file_source=os.path.basename(file_path),
                        # Add processed features for ML
                        source_ip_numeric=int(row.get('source_ip_numeric', 0)) if pd.notna(row.get('source_ip_numeric')) else None,
                        destination_ip_numeric=int(row.get('destination_ip_numeric', 0)) if pd.notna(row.get('destination_ip_numeric')) else None,
                        protocol_encoded=int(row.get('protocol_encoded', 0)) if pd.notna(row.get('protocol_encoded')) else None
                    )

                    db.add(log_entry)
                    records_added += 1

                except Exception as e:
                    logger.warning(f"Error processing row: {e}")
                    continue

            # Commit batch
            db.commit()

            # Send progress update
            await manager.send_log_update({
                "timestamp": pd.Timestamp.now().isoformat(),
                "count": len(batch_df),
                "anomalies": 0,
                "message": f"Processed {records_added} records from {os.path.basename(file_path)}"
            })

        logger.info(f"File processing completed: {file_path} - {records_added} records added")

        # Send completion notification
        await manager.broadcast_json({
            "type": "file_processed",
            "filename": os.path.basename(file_path),
            "records_processed": records_added,
            "data_quality": validation_results,
            "timestamp": pd.Timestamp.now().isoformat()
        })

    except Exception as e:
        logger.error(f"Error processing uploaded file {file_path}: {e}")

        # Send error notification
        try:
            manager = ConnectionManager()
            await manager.broadcast_json({
                "type": "file_error",
                "filename": os.path.basename(file_path),
                "error": str(e),
                "timestamp": pd.Timestamp.now().isoformat()
            })
        except:
            pass
